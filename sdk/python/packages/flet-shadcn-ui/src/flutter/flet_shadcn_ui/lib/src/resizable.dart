import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:shadcn_ui/shadcn_ui.dart';

import 'utils/intrinsics.dart';
import 'utils/theme.dart';

/// Builds a Flet `ResizablePanelGroup` as a [ShadResizablePanelGroup] and keeps
/// its panel sizes in step with the panels' `size` properties.
class ShadResizablePanelGroupControl extends StatefulWidget {
  /// The `ResizablePanelGroup` control this widget builds.
  final Control control;

  const ShadResizablePanelGroupControl({super.key, required this.control});

  @override
  State<ShadResizablePanelGroupControl> createState() =>
      _ShadResizablePanelGroupControlState();
}

/// The size and limits a `ResizablePanel` control declares.
typedef _PanelSpec = ({int id, double size, double minSize, double maxSize});

class _ShadResizablePanelGroupControlState
    extends State<ShadResizablePanelGroupControl> {
  /// The sizes on screen, which change on every frame of a drag.
  final _controller = ShadResizableController();

  /// The visible panels.
  List<Control> _panels = const [];

  /// What [_panels] declare, including the sizes the user last left them at.
  List<_PanelSpec> _specs = const [];

  /// The size each panel, hidden ones included, last had, by panel ID, whether
  /// the app or the user set it. A size that differs from it was set by the
  /// app.
  final Map<int, double> _lastSizes = {};

  /// The split the app last set, by panel ID, which a double-tap on a divider
  /// goes back to.
  ///
  /// It holds the size of every panel, hidden ones included, when the app
  /// changed any of them, so it adds up to 1. Hiding or showing a panel
  /// keeps it.
  final Map<int, double> _appSizes = {};

  /// Counts the app's changes to [_specs], each of which the group must show.
  int _revision = 0;

  /// The total that the sizes of the visible panels are shares of.
  ///
  /// It is 1, as the sizes of all panels add up to 1, unless some are hidden.
  /// The visible ones then share the whole group, as shadcn can only resize
  /// panels that fill it.
  double get _total {
    final sum = _specs.fold<double>(0, (sum, spec) => sum + spec.size);
    return sum > 0 && sum < 0.99 ? sum : 1;
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  /// Reads the panels, and tells the app's changes from the user's: [_specs]
  /// already has the sizes the user set.
  void _readPanels() {
    final all = widget.control.children("panels", visibleOnly: false);
    _panels = [
      for (final panel in all)
        if (panel.visible) panel,
    ];

    final sizes = {for (final panel in all) panel.id: _sizeOf(panel)};
    if (sizes.entries.any((e) => _lastSizes[e.key] != e.value)) {
      _appSizes
        ..clear()
        ..addAll(sizes);
    }
    _lastSizes
      ..clear()
      ..addAll(sizes);

    final specs = [
      for (final panel in _panels)
        (
          id: panel.id,
          size: sizes[panel.id]!,
          minSize: panel.getDouble("min_size", 0)!,
          maxSize: panel.getDouble("max_size", 1)!,
        ),
    ];
    if (listEquals(specs, _specs)) return;

    // New limits keep the split to go back to, unless it breaks them.
    final breaksLimits = specs.any((spec) {
      final size = _appSizes[spec.id]!;
      return size < spec.minSize || size > spec.maxSize;
    });
    if (breaksLimits) {
      _appSizes
        ..clear()
        ..addAll(sizes);
    }
    _specs = specs;
    _revision++;
  }

  /// The size [panel] declares.
  static double _sizeOf(Control panel) =>
      panel.getDouble("size") ?? panel.getDouble("default_size", 0)!;

  /// Writes the sizes on screen to the panels after the user changed them.
  void _writeSizes() {
    final total = _total;
    final sizes = [
      for (final (i, spec) in _specs.indexed)
        // shadcn rounds sizes, which can put one just outside its limits.
        (_controller.panelsInfo[i].size * total)
            .clamp(spec.minSize, spec.maxSize)
            .toDouble(),
    ];
    if (_specs.indexed.every((e) => (e.$2.size - sizes[e.$1]).abs() < 1e-6)) {
      return;
    }
    _specs = [
      for (final (i, spec) in _specs.indexed)
        (
          id: spec.id,
          size: sizes[i],
          minSize: spec.minSize,
          maxSize: spec.maxSize,
        ),
    ];
    for (final (i, panel) in _panels.indexed) {
      _lastSizes[panel.id] = sizes[i];
      panel.updateProperties({"size": sizes[i]});
    }
    widget.control.triggerEvent("resize", {"sizes": sizes});
  }

  /// Goes back to the split the app last set.
  ///
  /// shadcn would reset only the two panels next to the divider, and the sizes
  /// wouldn't add up to 1 if another divider had moved too. Hidden panels keep
  /// their sizes, so the visible ones share what those leave in the ratio the
  /// app set, within their limits.
  void _reset() {
    final total = _total;
    final sizes = fitSizes(
      [for (final spec in _specs) _appSizes[spec.id] ?? spec.size],
      total,
      minSizes: [for (final spec in _specs) spec.minSize],
      maxSizes: [for (final spec in _specs) spec.maxSize],
    );
    // The limits leave no split that fills the group.
    if (sizes == null) return;
    setState(() {
      for (final (i, info) in _controller.panelsInfo.indexed) {
        info.size = sizes[i] / total;
      }
    });
    _writeSizes();
  }

  @override
  Widget build(BuildContext context) {
    final control = widget.control;
    debugPrint("ShadResizablePanelGroup build: ${control.id}");

    _readPanels();
    final total = _total;
    final group = _PanelGroup(
      controller: _controller,
      revision: _revision,
      onDragEnd: _writeSizes,
      onDividerDoubleTap: _reset,
      axis: control.getBool("vertical", false)!
          ? Axis.vertical
          : Axis.horizontal,
      showHandle: control.getBool("show_handle", false)!,
      dividerColor: control.getColor("divider_color", context),
      children: [
        for (final (i, spec) in _specs.indexed)
          ShadResizablePanel(
            id: spec.id,
            defaultSize: spec.size / total,
            minSize: spec.minSize / total,
            maxSize: (spec.maxSize / total).clamp(0, 1),
            child: _buildContent(_panels[i]),
          ),
      ],
    );

    // The group fills the space it is given and has no natural size. While a
    // divider is dragged it sets the mouse cursor through a
    // ShadMouseCursorController, which ShadApp normally provides at the root;
    // Flet apps have none, so the group gets its own.
    return LayoutControl(
      control: control,
      child: withShadTheme(
        context,
        FixedIntrinsics(
          minWidth: 0,
          maxWidth: 0,
          height: 0,
          child: ShadMouseCursorProvider(child: group),
        ),
      ),
    );
  }

  /// Builds the content of [panel], which has no widget of its own, so the
  /// group rebuilds when the panel changes.
  Widget _buildContent(Control panel) {
    panel.notifyParent = true;
    return panel.buildWidget("content") ?? const SizedBox.shrink();
  }
}

/// Scales [weights] so they add up to [total], keeping each size between its
/// [minSizes] and [maxSizes] entries.
///
/// A size held at a limit gives the space it can't take, or takes the space it
/// needs, from the sizes that can still change, which share it in the ratio of
/// their weights. Returns `null` when the limits leave no sizes that add up to
/// [total].
@visibleForTesting
List<double>? fitSizes(
  List<double> weights,
  double total, {
  required List<double> minSizes,
  required List<double> maxSizes,
}) {
  final sizes = List<double?>.filled(weights.length, null);
  while (true) {
    final free = [
      for (final (i, size) in sizes.indexed)
        if (size == null) i,
    ];
    if (free.isEmpty) break;
    final fixed = sizes.fold<double>(0, (sum, size) => sum + (size ?? 0));
    final remaining = total - fixed;
    final weight = free.fold<double>(0, (sum, i) => sum + weights[i]);
    final scaled = {
      for (final i in free)
        i: weight > 0
            ? weights[i] / weight * remaining
            : remaining / free.length,
    };
    final clamped = {
      for (final i in free)
        i: scaled[i]!.clamp(minSizes[i], maxSizes[i]).toDouble(),
    };
    final excess =
        clamped.values.fold<double>(0, (sum, size) => sum + size) - remaining;
    if (excess.abs() < 1e-9) {
      for (final i in free) {
        sizes[i] = clamped[i];
      }
      break;
    }
    // Holds the sizes whose limits push the sum away from the remaining
    // space; the others share what is left in the next round.
    for (final i in free) {
      if (excess > 0 ? clamped[i]! > scaled[i]! : clamped[i]! < scaled[i]!) {
        sizes[i] = clamped[i];
      }
    }
  }
  final result = sizes.cast<double>();
  final sum = result.fold<double>(0, (sum, size) => sum + size);
  final withinLimits = result.indexed.every(
    (e) => e.$2 >= minSizes[e.$1] - 1e-9 && e.$2 <= maxSizes[e.$1] + 1e-9,
  );
  return (sum - total).abs() < 1e-6 && withinLimits ? result : null;
}

/// A [ShadResizablePanelGroup] whose panels can be given new sizes and limits,
/// and that tells when a drag ends.
class _PanelGroup extends ShadResizablePanelGroup {
  const _PanelGroup({
    required ShadResizableController super.controller,
    required this.revision,
    required this.onDragEnd,
    super.onDividerDoubleTap,
    super.axis,
    super.showHandle,
    super.dividerColor,
    required super.children,
  });

  /// The group shows the sizes and limits of [children] when this changes.
  /// Otherwise it keeps the ones it has.
  final int revision;

  /// Called when the user finishes dragging a divider.
  final VoidCallback onDragEnd;

  @override
  ShadResizablePanelGroupState createState() => _PanelGroupState();
}

class _PanelGroupState extends ShadResizablePanelGroupState {
  /// Replaces the panels when a layout wrapper remounts the group: shadcn adds
  /// them to the controller, which outlives this state.
  @override
  void registerPanels() {
    controller.clear();
    super.registerPanels();
  }

  @override
  void didUpdateWidget(covariant _PanelGroup oldWidget) {
    final changed = (widget as _PanelGroup).revision != oldWidget.revision;
    if (changed) {
      // shadcn gives added panels an equal share of the free space, which it
      // asserts isn't negative. Rounding can make it so, so free all of it: the
      // sizes are set right after.
      controller.update([
        for (final panel in oldWidget.children)
          ShadPanelInfo(id: panel.id, defaultSize: 0, maxSize: 1),
      ]);
    }
    super.didUpdateWidget(oldWidget);
    if (!changed) return;

    controller.update([
      for (final panel in widget.children)
        ShadPanelInfo(
          id: panel.id,
          defaultSize: panel.defaultSize,
          minSize: panel.minSize,
          maxSize: panel.maxSize,
        ),
    ]);
    if (dragging.value) {
      // A drag works from the sizes it started with, so it can't go on. Ending
      // it resets the mouse cursor, which can't be done during a build.
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) super.onHandleDragEnd();
      });
    }
  }

  @override
  void onHandleDragEnd() {
    final wasDragging = dragging.value;
    super.onHandleDragEnd();
    if (wasDragging) (widget as _PanelGroup).onDragEnd();
  }
}
