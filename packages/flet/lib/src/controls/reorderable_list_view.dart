import 'package:material_ui/material_ui.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/edge_insets.dart';
import '../utils/keys.dart';
import '../utils/misc.dart';
import '../utils/mouse.dart';
import '../utils/numbers.dart';
import '../widgets/reorderable_item_scope.dart';
import 'base_controls.dart';
import 'control_widget.dart';
import 'scroll_notification_control.dart';
import 'scrollable_control.dart';

class ReorderableListViewControl extends StatefulWidget {
  final Control control;

  ReorderableListViewControl({Key? key, required this.control})
      : super(key: key ?? ValueKey("control_${control.id}"));

  @override
  State<ReorderableListViewControl> createState() => _ListViewControlState();
}

class _ListViewControlState extends State<ReorderableListViewControl> {
  late final ScrollController _controller;
  List<Control> _controls = [];

  /// Whether a drag has started and not ended yet, for the drag handles'
  /// mouse cursor.
  final ValueNotifier<bool> _dragging = ValueNotifier(false);

  /// Builds the item at [index], keyed by its control's `key` (or id).
  ///
  /// When [spacing] is greater than `0`, every item is a [Flex] that holds the
  /// control and, for every item but the last, a gap (or a divider of
  /// [dividerThickness]) on the side that faces the next item. The gap moves
  /// with the item while it is dragged, the reorder indexes stay the indexes
  /// of the controls, and the last item keeps its state when another one is
  /// added after it. With [dragHandles], the item builds the default drag
  /// handles itself, so that a desktop handle is centered on the control and
  /// not on the control and its gap.
  Widget _buildItem(BuildContext context, int index,
      {required double spacing,
      required double dividerThickness,
      required bool horizontal,
      required bool reverse,
      required bool dragHandles,
      required MouseCursor? mouseCursor}) {
    final control = _controls[index];
    final keyValue = control.getKey("key")?.value ?? control.id;
    Widget child = ControlWidget(
      key: ValueKey(keyValue),
      control: control,
    );
    if (spacing > 0) {
      final platform = Theme.of(context).platform;
      final desktop = platform == TargetPlatform.linux ||
          platform == TargetPlatform.windows ||
          platform == TargetPlatform.macOS;
      if (dragHandles && desktop) {
        child = _withDesktopDragHandle(context, child, index,
            horizontal: horizontal, mouseCursor: mouseCursor);
      }
      final separator = index == _controls.length - 1
          ? null
          : horizontal
              ? dividerThickness == 0
                  ? SizedBox(width: spacing)
                  : VerticalDivider(width: spacing, thickness: dividerThickness)
              : dividerThickness == 0
                  ? SizedBox(height: spacing)
                  : Divider(height: spacing, thickness: dividerThickness);
      child = Flex(
        direction: horizontal ? Axis.horizontal : Axis.vertical,
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (reverse && separator != null) separator,
          child,
          if (!reverse && separator != null) separator,
        ],
      );
      if (dragHandles && !desktop) {
        child = ReorderableDelayedDragStartListener(index: index, child: child);
      }
    }
    return ReorderableItemScope(
      key: ValueKey(keyValue),
      index: index,
      child: child,
    );
  }

  /// Puts the default desktop drag handle of the item at [index] over
  /// [child]: centered at its end in a vertical list, or at its bottom in a
  /// horizontal one, as [ReorderableListView] places it.
  Widget _withDesktopDragHandle(BuildContext context, Widget child, int index,
      {required bool horizontal, required MouseCursor? mouseCursor}) {
    final handle = ReorderableDragStartListener(
      index: index,
      child: ValueListenableBuilder<bool>(
        valueListenable: _dragging,
        builder: (context, dragging, icon) => MouseRegion(
          cursor: WidgetStateProperty.resolveAs<MouseCursor>(
            mouseCursor ??
                const WidgetStateMouseCursor.fromMap({
                  WidgetState.dragged: SystemMouseCursors.grabbing,
                  WidgetState.any: SystemMouseCursors.grab,
                }),
            {if (dragging) WidgetState.dragged},
          ),
          child: icon,
        ),
        child: const Icon(Icons.drag_handle),
      ),
    );
    return Stack(
      children: [
        child,
        horizontal
            ? Positioned.directional(
                textDirection: Directionality.of(context),
                start: 0,
                end: 0,
                bottom: 8,
                child: Align(
                    alignment: AlignmentDirectional.bottomCenter,
                    child: handle),
              )
            : Positioned.directional(
                textDirection: Directionality.of(context),
                top: 0,
                bottom: 0,
                end: 8,
                child: Align(
                    alignment: AlignmentDirectional.centerEnd, child: handle),
              ),
      ],
    );
  }

  @override
  void initState() {
    super.initState();
    _controller = ScrollController();
    _controls = [...widget.control.children("controls")];
  }

  @override
  void didUpdateWidget(covariant ReorderableListViewControl oldWidget) {
    _controls = [...widget.control.children("controls")];
    super.didUpdateWidget(oldWidget);
  }

  @override
  void dispose() {
    _controller.dispose();
    _dragging.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    debugPrint("ReorderableListViewControl build: ${widget.control.id}");

    var horizontal = widget.control.getBool("horizontal", false)!;
    var buildControlsOnDemand =
        widget.control.getBool("build_controls_on_demand", true)!;
    var spacing = widget.control.getDouble("spacing", 0)!;
    var dividerThickness = widget.control.getDouble("divider_thickness", 0)!;
    var itemExtent = widget.control.getDouble("item_extent");
    var cacheExtent = widget.control.getDouble("cache_extent");
    var firstItemPrototype =
        widget.control.getBool("first_item_prototype", false)!;
    var padding = widget.control.getPadding("padding");
    var reverse = widget.control.getBool("reverse", false)!;
    var showDefaultDragHandles =
        widget.control.getBool("show_default_drag_handles", true)!;
    var anchor = widget.control.getDouble("anchor", 0.0)!;
    var clipBehavior =
        widget.control.getClipBehavior("clip_behavior", Clip.hardEdge)!;
    var scrollDirection = horizontal ? Axis.horizontal : Axis.vertical;
    var header = widget.control.buildWidget("header");
    var footer = widget.control.buildWidget("footer");
    Widget? prototypeItem = widget.control.buildWidget("prototype_item") ??
        (firstItemPrototype && _controls.isNotEmpty
            ? ControlWidget(
                key: ValueKey(_controls[0].id), control: _controls[0])
            : null);
    if (prototypeItem != null) {
      prototypeItem = ReorderableItemScope(index: 0, child: prototypeItem);
    }
    var autoScrollerVelocityScalar =
        widget.control.getDouble("auto_scroller_velocity_scalar");
    var mouseCursor = widget.control.getMouseCursor("mouse_cursor");

    // Items with a trailing gap are taller (or wider) than the last one, so a
    // fixed extent can't describe them. Flutter accepts only one of
    // `itemExtent` and `prototypeItem`; former takes precedence.
    if (spacing > 0) {
      itemExtent = null;
      prototypeItem = null;
    } else if (itemExtent != null) {
      prototypeItem = null;
    }

    void onReorderItem(int oldIndex, int newIndex) {
      setState(() {
        final item = _controls.removeAt(oldIndex);
        _controls.insert(newIndex, item);
      });
      widget.control.triggerEvent(
          "reorder", {"old_index": oldIndex, "new_index": newIndex});
    }

    void onReorderEnd(int newIndex) {
      _dragging.value = false;
      widget.control.triggerEvent("reorder_end", {"new_index": newIndex});
    }

    void onReorderStart(int oldIndex) {
      _dragging.value = true;
      widget.control.triggerEvent("reorder_start", {"old_index": oldIndex});
    }

    var ownDragHandles = showDefaultDragHandles && spacing > 0;

    Widget buildItem(int index) => _buildItem(context, index,
        spacing: spacing,
        dividerThickness: dividerThickness,
        horizontal: horizontal,
        reverse: reverse,
        dragHandles: ownDragHandles,
        mouseCursor: mouseCursor);

    Widget result = LayoutBuilder(
      builder: (BuildContext context, BoxConstraints constraints) {
        var shrinkWrap =
            (!horizontal && constraints.maxHeight == double.infinity) ||
                (horizontal && constraints.maxWidth == double.infinity);

        Widget child = buildControlsOnDemand
            ? ReorderableListView.builder(
                scrollController: _controller,
                clipBehavior: clipBehavior,
                reverse: reverse,
                cacheExtent: cacheExtent,
                buildDefaultDragHandles:
                    showDefaultDragHandles && !ownDragHandles,
                scrollDirection: scrollDirection,
                shrinkWrap: shrinkWrap,
                padding: padding,
                itemCount: _controls.length,
                itemExtent: itemExtent,
                mouseCursor: mouseCursor,
                anchor: anchor,
                header: header,
                footer: footer,
                prototypeItem: prototypeItem,
                autoScrollerVelocityScalar: autoScrollerVelocityScalar,
                onReorderItem: onReorderItem,
                onReorderEnd: onReorderEnd,
                onReorderStart: onReorderStart,
                itemBuilder: (context, index) => buildItem(index),
              )
            : ReorderableListView(
                scrollController: _controller,
                cacheExtent: cacheExtent,
                reverse: reverse,
                clipBehavior: clipBehavior,
                buildDefaultDragHandles:
                    showDefaultDragHandles && !ownDragHandles,
                scrollDirection: scrollDirection,
                shrinkWrap: shrinkWrap,
                padding: padding,
                anchor: anchor,
                header: header,
                footer: footer,
                itemExtent: itemExtent,
                mouseCursor: mouseCursor,
                prototypeItem: prototypeItem,
                autoScrollerVelocityScalar: autoScrollerVelocityScalar,
                onReorderItem: onReorderItem,
                onReorderEnd: onReorderEnd,
                onReorderStart: onReorderStart,
                children: List.generate(_controls.length, buildItem),
              );

        child = ScrollableControl(
            control: widget.control,
            scrollDirection: scrollDirection,
            scrollController: _controller,
            child: child);

        if (widget.control.hasEventHandler("scroll")) {
          child =
              ScrollNotificationControl(control: widget.control, child: child);
        }

        return child;
      },
    );

    return LayoutControl(control: widget.control, child: result);
  }
}
