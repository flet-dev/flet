import 'dart:async';
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/widgets.dart';

/// Display widget for matplotlib WebAgg-style image streams.
///
/// Raw RGBA full frames (opcode 0x04, sent on local transports) take the
/// same path in both strategies: one `ui.decodeImageFromPixels` upload,
/// swap the displayed image, dispose the old one — no PNG decode, no
/// compositing, at most one live image, so it is safe on web/WASM too.
///
/// PNG full/diff frames (remote WebSocket) use two rendering strategies,
/// picked at runtime by platform:
///
/// - **GPU + flatten** (native): keeps an `_backdrop` plus a list of pending
///   diff `ui.Image`s, paints all of them per frame, and bakes them into a
///   fresh backdrop via `Picture.toImage` every [_GpuMatplotlibChartCanvasState._flattenInterval]
///   diffs. Fast (no GPU↔CPU readback) and memory-stable on native runtimes
///   where Dart GC is aggressive enough to reclaim layer-held SkImage refs.
///
/// - **CPU composite** (web): decodes each PNG to RGBA bytes, composites
///   onto a single backbuffer in Dart, and uploads ONE fresh `ui.Image` per
///   frame. Slower per frame, but holds at most one `ui.Image` at a time so
///   layer-ref accumulation stays bounded under Flutter web (CanvasKit/WASM)
///   where Dart GC doesn't promptly reclaim native SkImage refs.
class MatplotlibChartCanvasControl extends StatefulWidget {
  final Control control;

  MatplotlibChartCanvasControl({Key? key, required this.control})
      : super(key: key ?? ValueKey("control_${control.id}"));

  @override
  // ignore: no_logic_in_create_state
  State<MatplotlibChartCanvasControl> createState() => kIsWeb
      ? _CpuMatplotlibChartCanvasState()
      : _GpuMatplotlibChartCanvasState();
}

// ---------------------------------------------------------------------------
// Shared base
// ---------------------------------------------------------------------------

abstract class _MatplotlibChartCanvasStateBase
    extends State<MatplotlibChartCanvasControl>
    with FrameStreamVisibility<MatplotlibChartCanvasControl> {
  // Serialize concurrent apply_full / apply_diff calls so backdrop mutations
  // happen in arrival order.
  Future<void>? _applyChain;

  Size _lastSize = Size.zero;
  int _lastResize = DateTime.now().millisecondsSinceEpoch;

  DataChannel? _channel;
  StreamSubscription<Uint8List>? _channelSub;

  // See [FrameStreamVisibility]: while hidden the compositor is suspended but
  // the Python producer keeps streaming, so we keep updating offscreen state
  // (the backbuffer / backdrop, so incremental diffs stay correct) but skip
  // display uploads and `setState`, and dispose replaced images immediately.
  // The latest frame is presented once when visibility returns.
  @override
  void onVisibilityRestored() {
    // Present the frame accumulated while hidden. Runs on the apply chain so
    // it can't race a frame that is still being applied. No ack: the frames
    // it displays were already acked as they arrived.
    _enqueue(refreshOnResume);
  }

  /// Present the latest offscreen state after the tab/window becomes visible
  /// again. The default just repaints; the CPU strategy overrides this to
  /// also upload the display image whose GPU upload it skipped while hidden.
  Future<void> refreshOnResume() async {
    if (mounted) setState(() {});
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    // Open the data channel lazily on first dependency lookup — we need
    // BuildContext to reach FletBackend, which isn't available in initState.
    if (_channel != null) return;
    _channel = FletBackend.of(context).openDataChannel();
    _channelSub = _channel!.messages.listen(_onChannelFrame);
    // Announce the channel to Python via the standard convention event.
    widget.control.triggerEvent("data_channel_open", {
      "channel_name": "frames",
      "channel_id": _channel!.id,
    });
  }

  @override
  void dispose() {
    _channelSub?.cancel();
    _channelSub = null;
    _channel?.close();
    _channel = null;
    disposeResources();
    super.dispose();
  }

  /// Subclass hook — release any held `ui.Image`s / backbuffers.
  void disposeResources();

  Future<void> applyFull(Uint8List bytes);
  Future<void> applyDiff(Uint8List bytes);
  Future<void> applyRaw(Uint8List payload);
  Future<void> clearAll();
  CustomPainter buildPainter();

  // 1-byte ack sent back to Python after each apply completes. Restores
  // round-trip backpressure: matplotlib's producer side keeps `_waiting`
  // set until this ack arrives, so frames don't pile up in the Dart-side
  // queue during interactive drags.
  static final Uint8List _frameAppliedAck = Uint8List.fromList([0xFF]);

  /// Inbound DataChannel frame. Wire format:
  ///   [0x01][PNG bytes]                    → apply_full
  ///   [0x02][PNG bytes]                    → apply_diff
  ///   [0x03]                               → clear
  ///   [0x04][w u32 LE][h u32 LE][RGBA8888] → apply_raw (premultiplied)
  void _onChannelFrame(Uint8List bytes) {
    if (bytes.isEmpty) return;
    // Zero-copy slice of the same underlying buffer.
    final payload = Uint8List.sublistView(bytes, 1);
    switch (bytes[0]) {
      case 0x01:
        _enqueueAndAck(() => applyFull(payload));
        break;
      case 0x02:
        _enqueueAndAck(() => applyDiff(payload));
        break;
      case 0x03:
        _enqueueAndAck(clearAll);
        break;
      case 0x04:
        _enqueueAndAck(() => applyRaw(payload));
        break;
      default:
        debugPrint(
            "MatplotlibChartCanvas: unknown data-channel opcode 0x${bytes[0].toRadixString(16)}");
        // Ack anyway so a newer Python side never hangs its receive loop
        // waiting on a frame this (older) client can't apply.
        _channel?.send(_frameAppliedAck);
    }
  }

  void _enqueueAndAck(Future<void> Function() task) {
    _enqueue(task).whenComplete(() {
      _channel?.send(_frameAppliedAck);
    });
  }

  Future<void> _enqueue(Future<void> Function() task) {
    final prev = _applyChain ?? Future.value();
    final next = prev.then((_) => task());
    _applyChain = next.catchError((_) {});
    return next;
  }

  void _maybeReportResize(Size size) {
    final resizeInterval = widget.control.getInt("resize_interval", 10)!;
    final now = DateTime.now().millisecondsSinceEpoch;
    if ((now - _lastResize > resizeInterval && _lastSize != size) ||
        _lastSize.isEmpty) {
      _lastSize = size;
      _lastResize = now;
      widget.control
          .triggerEvent("resize", {"w": size.width, "h": size.height});
    }
  }

  /// Figure size used when the control has no `figure_size`: Matplotlib's
  /// default 6.4 x 4.8 in figure at 100 dpi, in logical pixels.
  static const Size _defaultFigureSize = Size(640, 480);

  /// Size to lay out, paint and report the chart at within [constraints].
  ///
  /// A bounded dimension takes all the available space. An unbounded one,
  /// such as the height in a `Column` or a scrolling view, or the width in a
  /// `Row`, is derived from the bounded one and the figure's aspect ratio,
  /// and the figure's own size is used when both are unbounded. This keeps
  /// the size finite, so it can be painted and handed to Matplotlib, which
  /// cannot render a figure at an infinite size. The figure size (logical
  /// pixels) comes from the `figure_size` internal set by `MatplotlibChart`.
  Size _chartSize(BoxConstraints constraints) {
    if (constraints.hasBoundedWidth && constraints.hasBoundedHeight) {
      return constraints.biggest;
    }
    var figure = parseSize(widget.control.internals?["figure_size"]);
    if (figure == null || figure.isEmpty || !figure.isFinite) {
      figure = _defaultFigureSize;
    }
    final Size size;
    if (constraints.hasBoundedWidth) {
      size =
          Size(constraints.maxWidth, constraints.maxWidth / figure.aspectRatio);
    } else if (constraints.hasBoundedHeight) {
      size = Size(
          constraints.maxHeight * figure.aspectRatio, constraints.maxHeight);
    } else {
      size = figure;
    }
    return constraints.constrain(size);
  }

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final size = _chartSize(constraints);
        WidgetsBinding.instance.addPostFrameCallback((_) {
          if (!mounted) return;
          _maybeReportResize(size);
        });
        return CustomPaint(
          size: size,
          painter: buildPainter(),
        );
      },
    );
  }
}

/// A parsed raw-frame payload: `[w u32 LE][h u32 LE][RGBA8888]`.
class _RawFrame {
  final int width;
  final int height;
  final Uint8List pixels; // owned copy
  _RawFrame({required this.width, required this.height, required this.pixels});
}

/// Parses and validates a 0x04 raw-frame payload. Returns null (and logs)
/// on malformed input — the caller skips the frame; the ack still goes out
/// via `_enqueueAndAck`, so Python never stalls on a bad frame.
_RawFrame? _parseRawFrame(Uint8List payload) {
  if (payload.length < 8) return null;
  final bd = ByteData.sublistView(payload, 0, 8);
  final w = bd.getUint32(0, Endian.little);
  final h = bd.getUint32(4, Endian.little);
  if (w == 0 || h == 0 || payload.length - 8 != w * h * 4) {
    debugPrint(
        "MatplotlibChartCanvas: bad raw frame ${payload.length - 8} != $w*$h*4");
    return null;
  }
  // Owned copy: the transport may reuse the inbound buffer, Safari's WASM
  // runtime can free views across async gaps (same reason _decodeImage
  // copies), and decodeImageFromPixels implementations may read from the
  // underlying buffer after this call returns.
  final pixels = Uint8List.fromList(Uint8List.sublistView(payload, 8));
  return _RawFrame(width: w, height: h, pixels: pixels);
}

/// Uploads premultiplied RGBA8888 pixels as a [ui.Image].
Future<ui.Image> _imageFromRgba(Uint8List rgba, int width, int height) {
  final completer = Completer<ui.Image>();
  ui.decodeImageFromPixels(
    rgba,
    width,
    height,
    ui.PixelFormat.rgba8888,
    completer.complete,
  );
  return completer.future;
}

/// Decodes PNG bytes to a [ui.Image], staying GPU-resident.
Future<ui.Image?> _decodeImage(Uint8List bytes) async {
  if (bytes.isEmpty) {
    debugPrint("MatplotlibChartCanvas: skipping empty image bytes");
    return null;
  }
  // Defensive copy; Safari's WASM runtime can free underlying buffers across
  // async boundaries and trigger "EncodingError: Loading error.".
  final owned = Uint8List.fromList(bytes);
  ui.Codec? codec;
  try {
    codec = await ui.instantiateImageCodec(owned, allowUpscaling: false);
    final frame = await codec.getNextFrame();
    return frame.image;
  } catch (e) {
    debugPrint(
        "MatplotlibChartCanvas: decode failed (${owned.length} bytes): $e");
    rethrow;
  } finally {
    codec?.dispose();
  }
}

// ---------------------------------------------------------------------------
// GPU + flatten strategy (native runtimes)
// ---------------------------------------------------------------------------

class _GpuMatplotlibChartCanvasState
    extends _MatplotlibChartCanvasStateBase {
  // Number of diffs to accumulate before flattening into a fresh backdrop.
  // Larger = fewer Picture.toImage calls; smaller = lower transient memory.
  static const int _flattenInterval = 10;

  ui.Image? _backdrop;
  final List<ui.Image> _diffs = [];

  @override
  void disposeResources() {
    _backdrop?.dispose();
    _backdrop = null;
    for (final img in _diffs) {
      img.dispose();
    }
    _diffs.clear();
  }

  @override
  Future<void> applyFull(Uint8List bytes) async {
    final image = await _decodeImage(bytes);
    if (image == null) return;
    _replaceBackdrop(image);
    _disposeDiffs();
    if (mounted) setState(() {});
  }

  @override
  Future<void> applyDiff(Uint8List bytes) async {
    if (_backdrop == null) {
      // No baseline yet — first frame must be a full.
      await applyFull(bytes);
      return;
    }
    final image = await _decodeImage(bytes);
    if (image == null) return;
    _diffs.add(image);
    if (_diffs.length >= _flattenInterval) {
      await _flatten();
    }
    if (mounted) setState(() {});
  }

  @override
  Future<void> applyRaw(Uint8List payload) async {
    final f = _parseRawFrame(payload);
    if (f == null) return;
    final image = await _imageFromRgba(f.pixels, f.width, f.height);
    // Raw frames are always full frames — replace and drop pending diffs.
    _replaceBackdrop(image);
    _disposeDiffs();
    if (mounted) setState(() {});
  }

  @override
  Future<void> clearAll() async {
    _replaceBackdrop(null);
    _disposeDiffs();
    if (mounted) setState(() {});
  }

  /// Bakes [_backdrop] + pending [_diffs] into a single new backdrop via
  /// `Picture.toImage`, replaces [_backdrop], and drops the diffs.
  Future<void> _flatten() async {
    final backdrop = _backdrop;
    if (backdrop == null || _diffs.isEmpty) return;

    final w = backdrop.width;
    final h = backdrop.height;

    final recorder = ui.PictureRecorder();
    final canvas = Canvas(recorder);
    final paint = Paint();
    canvas.drawImage(backdrop, Offset.zero, paint);
    for (final diff in _diffs) {
      canvas.drawImage(diff, Offset.zero, paint);
    }

    final picture = recorder.endRecording();
    final ui.Image newBackdrop;
    try {
      newBackdrop = await picture.toImage(w, h);
    } finally {
      picture.dispose();
    }

    _replaceBackdrop(newBackdrop);
    _disposeDiffs();
  }

  void _replaceBackdrop(ui.Image? image) {
    final old = _backdrop;
    _backdrop = image;
    if (old != null) disposeReplaced(old);
  }

  void _disposeDiffs() {
    if (_diffs.isEmpty) return;
    final old = List<ui.Image>.of(_diffs);
    _diffs.clear();
    disposeReplacedAll(old);
  }

  @override
  CustomPainter buildPainter() => _GpuMatplotlibImagePainter(
        backdrop: _backdrop,
        diffs: List<ui.Image>.unmodifiable(_diffs),
      );
}

class _GpuMatplotlibImagePainter extends CustomPainter {
  final ui.Image? backdrop;
  final List<ui.Image> diffs;

  const _GpuMatplotlibImagePainter({
    required this.backdrop,
    required this.diffs,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final bg = backdrop;
    if (bg == null) return;
    final dst = Rect.fromLTWH(0, 0, size.width, size.height);
    final paint = Paint();
    final bgSrc =
        Rect.fromLTWH(0, 0, bg.width.toDouble(), bg.height.toDouble());
    canvas.drawImageRect(bg, bgSrc, dst, paint);
    for (final diff in diffs) {
      final src =
          Rect.fromLTWH(0, 0, diff.width.toDouble(), diff.height.toDouble());
      canvas.drawImageRect(diff, src, dst, paint);
    }
  }

  @override
  bool shouldRepaint(_GpuMatplotlibImagePainter old) {
    return backdrop != old.backdrop || diffs.length != old.diffs.length;
  }
}

// ---------------------------------------------------------------------------
// CPU composite strategy (web — CanvasKit/WASM)
// ---------------------------------------------------------------------------

class _CpuMatplotlibChartCanvasState
    extends _MatplotlibChartCanvasStateBase {
  ui.Image? _displayImage;
  Uint8List? _backbuffer;
  int _bbWidth = 0;
  int _bbHeight = 0;
  // Set when the backbuffer changed while hidden without a display upload;
  // `refreshOnResume` uploads the latest backbuffer once when visible again.
  bool _displayStale = false;

  @override
  void disposeResources() {
    _displayImage?.dispose();
    _displayImage = null;
    _backbuffer = null;
  }

  @override
  Future<void> applyFull(Uint8List bytes) async {
    final decoded = await _decodeRgba(bytes);
    if (decoded == null) return;

    _backbuffer = decoded.bytes;
    _bbWidth = decoded.width;
    _bbHeight = decoded.height;
    await _present();
  }

  @override
  Future<void> applyRaw(Uint8List payload) async {
    final f = _parseRawFrame(payload);
    if (f == null) return;
    // Keep the backbuffer coherent so a later PNG diff (mixed-mode safety
    // net) still composites correctly. Raw pixels are already premultiplied,
    // matching rawRgba readbacks.
    _backbuffer = f.pixels;
    _bbWidth = f.width;
    _bbHeight = f.height;
    await _present();
  }

  @override
  Future<void> applyDiff(Uint8List bytes) async {
    if (_backbuffer == null) {
      // No baseline yet — treat as full.
      await applyFull(bytes);
      return;
    }

    final decoded = await _decodeRgba(bytes);
    if (decoded == null) return;

    // Promote to a full replace if the frame size changed.
    if (decoded.width != _bbWidth ||
        decoded.height != _bbHeight ||
        decoded.bytes.length != _backbuffer!.length) {
      _backbuffer = decoded.bytes;
      _bbWidth = decoded.width;
      _bbHeight = decoded.height;
      await _present();
      return;
    }

    // Composite: matplotlib's diff PNG has alpha=0 for unchanged pixels.
    // Where alpha != 0, copy the new pixel into the backbuffer. This runs
    // even while hidden so the backbuffer stays correct across the diffs
    // that arrive in the background; only the GPU upload is deferred.
    final bb = _backbuffer!.buffer.asUint32List();
    final df = decoded.bytes.buffer.asUint32List();
    for (int i = 0; i < df.length; i++) {
      // RGBA8888 on little-endian: alpha is the highest byte (0xFF000000).
      if ((df[i] & 0xFF000000) != 0) {
        bb[i] = df[i];
      }
    }

    await _present();
  }

  /// Upload the current backbuffer as the display image — but only when
  /// visible. While hidden, skip the GPU upload (it would just pile up work
  /// to flush into the engine on resume) and mark the display stale so
  /// [refreshOnResume] uploads the latest backbuffer once.
  Future<void> _present() async {
    if (!visible) {
      _displayStale = true;
      return;
    }
    if (_backbuffer == null) return;
    final image = await _imageFromRgba(_backbuffer!, _bbWidth, _bbHeight);
    _swapDisplay(image);
  }

  @override
  Future<void> refreshOnResume() async {
    if (_displayStale && _backbuffer != null) {
      _displayStale = false;
      final image = await _imageFromRgba(_backbuffer!, _bbWidth, _bbHeight);
      _swapDisplay(image);
    } else if (mounted) {
      setState(() {});
    }
  }

  @override
  Future<void> clearAll() async {
    final old = _displayImage;
    _displayImage = null;
    _backbuffer = null;
    _bbWidth = 0;
    _bbHeight = 0;
    _displayStale = false;
    if (old != null) disposeReplaced(old);
    if (visible && mounted) setState(() {});
  }

  Future<_DecodedRgba?> _decodeRgba(Uint8List bytes) async {
    final img = await _decodeImage(bytes);
    if (img == null) return null;
    try {
      final byteData =
          await img.toByteData(format: ui.ImageByteFormat.rawRgba);
      if (byteData == null) return null;
      return _DecodedRgba(
        bytes: byteData.buffer.asUint8List(),
        width: img.width,
        height: img.height,
      );
    } finally {
      img.dispose();
    }
  }

  void _swapDisplay(ui.Image newImage) {
    final old = _displayImage;
    _displayImage = newImage;
    if (mounted) setState(() {});
    if (old != null) disposeReplaced(old);
  }

  @override
  CustomPainter buildPainter() =>
      _CpuMatplotlibImagePainter(image: _displayImage);
}

class _DecodedRgba {
  final Uint8List bytes;
  final int width;
  final int height;
  _DecodedRgba(
      {required this.bytes, required this.width, required this.height});
}

class _CpuMatplotlibImagePainter extends CustomPainter {
  final ui.Image? image;

  const _CpuMatplotlibImagePainter({required this.image});

  @override
  void paint(Canvas canvas, Size size) {
    final img = image;
    if (img == null) return;
    final src =
        Rect.fromLTWH(0, 0, img.width.toDouble(), img.height.toDouble());
    final dst = Rect.fromLTWH(0, 0, size.width, size.height);
    canvas.drawImageRect(img, src, dst, Paint());
  }

  @override
  bool shouldRepaint(_CpuMatplotlibImagePainter old) => old.image != image;
}
