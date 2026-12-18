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

  /// The size each panel last had, by panel ID, whether the app or the user
  /// set it. A size that differs from it was set by the app.
  final Map<int, double> _lastSizes = {};

  /// The sizes the app last set, by panel ID, which a double-tap on a divider
  /// goes back to. They are kept while a panel is hidden.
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
    _panels = widget.control.children("panels");
    final specs = [
      for (final panel in _panels)
        (
          id: panel.id,
          size: panel.getDouble("size") ?? panel.getDouble("default_size", 0)!,
          minSize: panel.getDouble("min_size", 0)!,
          maxSize: panel.getDouble("max_size", 1)!,
        ),
    ];
    if (listEquals(specs, _specs)) return;

    for (final spec in specs) {
      if (_lastSizes[spec.id] != spec.size) _appSizes[spec.id] = spec.size;
      _lastSizes[spec.id] = spec.size;
    }
    // New limits keep the sizes to go back to, unless those break them.
    final breaksLimits = specs.any((spec) {
      final size = _appSizes[spec.id]!;
      return size < spec.minSize || size > spec.maxSize;
    });
    if (breaksLimits) {
      for (final spec in specs) {
        _appSizes[spec.id] = spec.size;
      }
    }
    _specs = specs;
    _revision++;
  }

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

  /// Goes back to the sizes the app last set.
  ///
  /// shadcn would reset only the two panels next to the divider, and the sizes
  /// wouldn't add up to 1 if another divider had moved too.
  void _reset() {
    final sizes = [for (final spec in _specs) _appSizes[spec.id]!];
    final sum = sizes.fold<double>(0, (sum, size) => sum + size);
    final total = sum > 0 && sum < 0.99 ? sum : 1;
    setState(() {
      for (final (i, info) in _controller.panelsInfo.indexed) {
        info.size = (sizes[i] / total).clamp(info.minSize, info.maxSize);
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
