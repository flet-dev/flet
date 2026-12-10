import 'package:flet/flet.dart';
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

  /// Creates the state that owns the live panel sizes.
  @override
  State<ShadResizablePanelGroupControl> createState() =>
      _ShadResizablePanelGroupControlState();
}

/// Owns the [ShadResizableController] that holds the live panel sizes.
class _ShadResizablePanelGroupControlState
    extends State<ShadResizablePanelGroupControl> {
  /// The live panel sizes, shared with the shadcn group.
  final _controller = ShadResizableController();

  /// How many pointers are down on the group.
  int _pointersDown = 0;

  /// The sizes that the app, the panel controls and the shown panels last
  /// agreed on, or `null` before the first frame.
  List<double>? _synced;

  /// Releases [_controller].
  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  /// The size the app declares for [panel]: `size`, or the deprecated
  /// `default_size` when `size` is not set.
  double _declaredSize(Control panel) =>
      panel.getDouble("size") ?? panel.getDouble("default_size", 0)!;

  /// The sizes the group shows right now.
  List<double> _currentSizes() =>
      _controller.panelsInfo.map((info) => info.size).toList();

  /// Whether [a] and [b] hold the same sizes, within rounding.
  bool _sameSizes(List<double> a, List<double> b) {
    if (a.length != b.length) return false;
    for (var i = 0; i < a.length; i++) {
      if ((a[i] - b[i]).abs() > 1e-6) return false;
    }
    return true;
  }

  /// Brings the shown sizes and the app's sizes into agreement.
  ///
  /// A difference from [_synced] tells who changed the sizes. Shown sizes that
  /// moved mean the user dragged or reset a divider, so they are written back
  /// once the gesture ends. Declared sizes that moved mean the app set them, so
  /// they are applied. When both moved, the user's gesture wins.
  void _sync() {
    if (!mounted) return;
    final panels = widget.control.children("panels");
    final declared = panels.map(_declaredSize).toList();
    final current = _currentSizes();
    final synced = _synced;
    if (synced == null || declared.length != synced.length) {
      // The first frame, or the app changed the list of panels.
      _apply(panels, declared, current);
      return;
    }
    if (!_sameSizes(current, synced)) {
      // A drag in progress is written back when it ends.
      if (_pointersDown > 0 || current.length != panels.length) return;
      for (var i = 0; i < panels.length; i++) {
        panels[i].updateProperties({"size": current[i]});
      }
      _synced = current;
      widget.control.triggerEvent("resize", {"sizes": current});
    } else if (!_sameSizes(declared, synced)) {
      _apply(panels, declared, current);
    }
  }

  /// Shows the [declared] sizes of [panels] and records them as agreed.
  void _apply(
    List<Control> panels,
    List<double> declared,
    List<double> current,
  ) {
    _synced = declared;
    if (_sameSizes(declared, current)) return;
    _controller.update([
      for (var i = 0; i < panels.length; i++)
        ShadPanelInfo(
          id: panels[i].id,
          defaultSize: declared[i],
          minSize: panels[i].getDouble("min_size", 0)!,
          // ShadPanelInfo's maxSize defaults to 0, so it is always passed.
          maxSize: panels[i].getDouble("max_size", 1)!,
        ),
    ]);
  }

  /// Called when a pointer on the group goes up or is cancelled.
  void _onPointerEnd(PointerEvent event) {
    if (_pointersDown > 0) _pointersDown--;
    if (_pointersDown > 0) return;
    // A double-tap resets the panels only after this callback, so the sizes
    // are checked after the next frame, which also writes back a drag.
    WidgetsBinding.instance.addPostFrameCallback((_) => _sync());
    WidgetsBinding.instance.scheduleFrame();
  }

  /// Builds the shadcn group, rebuilding it when any panel changes.
  @override
  Widget build(BuildContext context) {
    final control = widget.control;
    debugPrint("ShadResizablePanelGroup build: ${control.id}");

    final panels = control.children("panels");

    // Panels have no widget of their own, so the group listens to them and
    // rebuilds when a panel's properties change.
    return ListenableBuilder(
      listenable: Listenable.merge(panels),
      builder: (context, _) {
        // Updating the controller during a build would rebuild the shadcn
        // group mid-build, so the sizes are compared after this frame.
        WidgetsBinding.instance.addPostFrameCallback((_) => _sync());

        // ShadResizablePanelGroup needs typed ShadResizablePanel children, so
        // each panel is built from its control's properties.
        final group = ShadResizablePanelGroup(
          controller: _controller,
          axis: control.getBool("vertical", false)!
              ? Axis.vertical
              : Axis.horizontal,
          showHandle: control.getBool("show_handle", false)!,
          dividerColor: control.getColor("divider_color", context),
          children: [
            for (final panel in panels)
              ShadResizablePanel(
                id: panel.id,
                defaultSize: _declaredSize(panel),
                minSize: panel.getDouble("min_size", 0)!,
                maxSize: panel.getDouble("max_size", 1)!,
                child: panel.buildWidget("content") ?? const SizedBox.shrink(),
              ),
          ],
        );

        // The group fills the space it is given and has no natural size. While
        // a divider is dragged it sets the mouse cursor through a
        // ShadMouseCursorController, which ShadApp normally provides at the
        // root; Flet apps have none, so the group gets its own.
        return LayoutControl(
          control: control,
          child: withShadTheme(
            context,
            FixedIntrinsics(
              minWidth: 0,
              maxWidth: 0,
              height: 0,
              child: Listener(
                onPointerDown: (_) => _pointersDown++,
                onPointerUp: _onPointerEnd,
                onPointerCancel: _onPointerEnd,
                child: ShadMouseCursorProvider(child: group),
              ),
            ),
          ),
        );
      },
    );
  }
}
