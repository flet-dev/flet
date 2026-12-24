import 'dart:async';
import 'dart:convert';
import 'dart:math' as math;

import 'package:flet/flet.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/widgets.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import '../utils/ads.dart';

/// Base of the states of controls that show an ad within the app's layout.
///
/// Requests a new ad when one of [adProperties] or [getWidthKey] changes, and
/// reports the events of the current ad only.
abstract class InlineAdState<T extends StatefulWidget> extends State<T>
    with AutomaticKeepAliveClientMixin<T> {
  /// How long the width must be stable before the ad is replaced, so that
  /// animations and window resizing don't request an ad per frame.
  static const _resizeDelay = Duration(milliseconds: 300);

  AdWithView? _ad;
  Size? _size;
  bool _loaded = false;
  String? _properties;
  String? _widthKey;

  /// The width the parent gives the ad, once it is laid out without a
  /// [LayoutBuilder]: infinite if unbounded. The ad is requested for no more
  /// than this width, even if the control's `width` is larger.
  double? _parentWidth;

  /// The width the ad would take if the parent allowed it, from the last
  /// build.
  double? _width;

  /// Whether a request after this frame's layout is scheduled.
  bool _requestScheduled = false;

  /// Identifies the last call of [_loadAd].
  Object? _request;
  Timer? _resizeTimer;

  /// The control the ad belongs to.
  Control get control;

  /// Names of the properties that can't be changed on an existing ad.
  List<String> get adProperties;

  /// Whether the ad is made for the width available to it. If not, only the
  /// screen's width is known when the ad is created.
  bool get usesWidth => false;

  /// What the ad depends on in [width]: it is replaced when this changes.
  String? getWidthKey(int width) => usesWidth ? "$width" : null;

  /// The control's height limit, which only some ads can follow.
  double? get maxHeight => control.getDouble("max_height");

  /// The width the control asks for, within its limit.
  double? get _controlWidth {
    final width = control.getDouble("width");
    final maxWidth = control.getDouble("max_width");
    if (width == null || maxWidth == null) return width;
    return math.min(width, maxWidth);
  }

  /// The width that the ad would like to have, given [width], so that parents
  /// that measure their children, such as dialogs, leave room for it.
  int? getPreferredWidth(int width) => null;

  /// Whether the ad is exactly as wide as the control's `width`, if it is set.
  bool get fillsWidth => usesWidth;

  /// Creates an ad for [width], without loading it.
  ///
  /// Returns null if there can be no ad for it.
  Future<AdWithView?> createAd(int width);

  /// Returns the size to show the loaded [ad] in, or null if it sizes itself.
  Future<Size?> getAdSize(AdWithView ad);

  /// Builds the widget of the loaded [ad].
  Widget buildAd(AdWithView ad) => AdWidget(ad: ad);

  /// Keeps the ad when it is scrolled out of view in a list: creating it anew
  /// would request another one.
  @override
  bool get wantKeepAlive => _ad != null;

  bool _isCurrent(Ad ad) => mounted && identical(ad, _ad);

  /// Sends an event of [ad], unless it was replaced.
  @protected
  void trigger(Ad ad, String name, [dynamic data]) {
    if (_isCurrent(ad)) control.triggerEvent(name, data);
  }

  /// Handles a loaded ad, or a new creative of an ad that refreshes itself.
  @protected
  Future<void> onLoaded(Ad ad) async {
    if (!_isCurrent(ad)) return;
    final size = await getAdSize(ad as AdWithView);
    if (!_isCurrent(ad)) return;
    setState(() {
      _size = size;
      _loaded = true;
    });
    trigger(ad, "load", loadEventData(ad.responseInfo));
  }

  /// Handles a failed request. If [ad] failed to refresh itself, what it shows
  /// is still valid and is kept.
  @protected
  void onFailed(Ad ad, LoadAdError error) {
    if (!_isCurrent(ad)) return;
    trigger(ad, "error", errorEventData(error));
    if (!_loaded) {
      setState(_disposeAd);
      updateKeepAlive();
    }
  }

  /// Requests an ad for [width], unless the current one is made for it and has
  /// the same properties.
  void _requestAd(int width) {
    final properties = jsonEncode([
      for (final name in adProperties) control.get(name),
    ]);
    final widthKey = getWidthKey(width);
    final sameProperties = properties == _properties;
    if (sameProperties && widthKey == _widthKey) return;
    _properties = properties;
    _widthKey = widthKey;
    _resizeTimer?.cancel();
    if (sameProperties) {
      _resizeTimer = Timer(_resizeDelay, () => _loadAd(width));
    } else {
      _loadAd(width);
    }
  }

  /// Requests an ad, after this frame's layout, for [_width] within the width
  /// the parent gives in that layout.
  ///
  /// A build only knows the parent's width from the layout before it, which
  /// is stale if the parent changes in the same frame.
  void _scheduleRequest() {
    if (_requestScheduled) return;
    _requestScheduled = true;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _requestScheduled = false;
      final parentWidth = _parentWidth;
      if (!mounted || parentWidth == null || _width == null) return;
      _requestAd(math.min(_width!, parentWidth).floor());
    });
  }

  Future<void> _loadAd(int width) async {
    final request = _request = Object();
    final ad = await createAd(width);
    if (!mounted || !identical(request, _request)) return;
    setState(_disposeAd);
    if (ad == null) {
      updateKeepAlive();
      control.triggerEvent("error", {
        "message": maxHeight == null
            ? "No ad size fits a width of $width."
            : "No ad size fits a width of $width and a height of ${maxHeight!.floor()}.",
      });
      return;
    }
    _ad = ad;
    updateKeepAlive();
    await ad.load();
  }

  void _disposeAd() {
    _ad?.dispose();
    _ad = null;
    _size = null;
    _loaded = false;
  }

  @override
  void dispose() {
    _resizeTimer?.cancel();
    _disposeAd();
    super.dispose();
  }

  Widget _buildContent() {
    final ad = _ad;
    if (ad == null || !_loaded) return const SizedBox.shrink();
    // A platform view can't switch to another ad, so each one has its own.
    final child = KeyedSubtree(key: ObjectKey(ad), child: buildAd(ad));
    if (_size == null) return child;
    return Center(
      widthFactor: 1,
      heightFactor: 1,
      child: SizedBox.fromSize(size: _size, child: child),
    );
  }

  /// Reserves the control's `width` and `height` for [child], which can take
  /// more: an ad must not be cut off.
  Widget _reserveSpace(Widget child) {
    final width = _controlWidth;
    return ConstrainedBox(
      constraints: BoxConstraints(
        minWidth: width ?? 0,
        maxWidth: fillsWidth
            ? width ?? control.getDouble("max_width", double.infinity)!
            : double.infinity,
        minHeight: math.min(
          control.getDouble("height", 0)!,
          maxHeight ?? double.infinity,
        ),
      ),
      child: child,
    );
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    final screenWidth = MediaQuery.sizeOf(context).width;
    if (usesWidth && _controlWidth == null) {
      // A width reported by an earlier layout would be stale by the next one.
      _parentWidth = null;
      return LayoutControl(
        control: control,
        child: _reserveSpace(
          LayoutBuilder(
            builder: (context, constraints) {
              final width = constraints.hasBoundedWidth
                  ? constraints.maxWidth
                  : screenWidth;
              if (width >= 1) _requestAd(width.floor());
              return _buildContent();
            },
          ),
        ),
      );
    }
    // A `LayoutBuilder` can't be used in dialogs: they measure their content.
    final width = math.min(
      usesWidth ? _controlWidth! : control.getDouble("max_width", screenWidth)!,
      screenWidth,
    );
    // Waits for the parent's width, so as not to request an ad that can't be
    // shown in it, and requests another one when that width changes.
    _width = width;
    _scheduleRequest();
    return LayoutControl(
      control: control,
      child: _reserveSpace(
        _ParentWidthReporter(
          preferredWidth: getPreferredWidth(width.floor())?.toDouble(),
          onWidth: (parentWidth) {
            // What is drawn doesn't depend on it, so it needs no rebuild.
            _parentWidth = parentWidth;
            _scheduleRequest();
          },
          child: _buildContent(),
        ),
      ),
    );
  }
}

/// Reports the width its parent allows, during each layout that changes it,
/// and asks intrinsic-sizing parents for at least [preferredWidth].
///
/// Unlike a [LayoutBuilder], it can be measured, so it works in dialogs.
class _ParentWidthReporter extends SingleChildRenderObjectWidget {
  const _ParentWidthReporter({
    required this.preferredWidth,
    required this.onWidth,
    super.child,
  });

  /// The width to ask intrinsic-sizing parents for.
  final double? preferredWidth;

  /// Called with the parent's maximum width, infinite if unbounded, during
  /// layout: it must not rebuild anything.
  final ValueChanged<double> onWidth;

  @override
  RenderObject createRenderObject(BuildContext context) =>
      _RenderParentWidthReporter(preferredWidth, onWidth);

  @override
  void updateRenderObject(
    BuildContext context,
    _RenderParentWidthReporter renderObject,
  ) {
    renderObject
      ..preferredWidth = preferredWidth
      ..onWidth = onWidth;
  }
}

/// The render object of [_ParentWidthReporter].
class _RenderParentWidthReporter extends RenderProxyBox {
  _RenderParentWidthReporter(this._preferredWidth, this.onWidth);

  /// Called with the parent's maximum width in a layout that changes it.
  ValueChanged<double> onWidth;

  double? _reportedWidth;

  /// The width to ask intrinsic-sizing parents for.
  double? get preferredWidth => _preferredWidth;
  double? _preferredWidth;
  set preferredWidth(double? value) {
    if (value == _preferredWidth) return;
    _preferredWidth = value;
    markNeedsLayout();
  }

  @override
  double computeMaxIntrinsicWidth(double height) =>
      math.max(super.computeMaxIntrinsicWidth(height), _preferredWidth ?? 0);

  @override
  void performLayout() {
    super.performLayout();
    final width = constraints.maxWidth;
    if (width == _reportedWidth) return;
    _reportedWidth = width;
    onWidth(width);
  }
}
