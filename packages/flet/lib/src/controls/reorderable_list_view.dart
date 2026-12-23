import 'package:material_ui/material_ui.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/edge_insets.dart';
import '../utils/keys.dart';
import '../utils/misc.dart';
import '../utils/mouse.dart';
import '../utils/numbers.dart';
import '../utils/scroll_behavior.dart';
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
  /// Every item has the same widgets above its control, whatever [spacing]
  /// and [dragHandles], so the control keeps its state, such as a text
  /// field's focus, when they change:
  ///
  /// * a [ReorderableDelayedDragStartListener], enabled with [dragHandles] on
  ///   mobile platforms, where a long press drags the item;
  /// * a [Stack] that passes its constraints to the control, so that an
  ///   `item_extent` still sizes it;
  /// * a [Padding] that leaves a gap of [spacing] on the side that faces the
  ///   next item, for every item but the last. The gap moves with the item
  ///   while it is dragged, and the reorder indexes stay the indexes of the
  ///   controls.
  ///
  /// The [Stack] also holds a divider of [dividerThickness] in the gap and,
  /// with [dragHandles] on desktop platforms, the drag handle, centered on
  /// the control and not on the control and its gap. The list builds no drag
  /// handles of its own, as they would wrap the item in other widgets.
  ///
  /// `before` and `after` are the gaps before and after the control along the
  /// list.
  Widget _buildItem(BuildContext context, int index,
      {required double spacing,
      required double dividerThickness,
      required bool horizontal,
      required bool reverse,
      required bool dragHandles,
      required MouseCursor? mouseCursor}) {
    final control = _controls[index];
    final keyValue = control.getKey("key")?.value ?? control.id;
    final platform = Theme.of(context).platform;
    final desktop = platform == TargetPlatform.linux ||
        platform == TargetPlatform.windows ||
        platform == TargetPlatform.macOS;
    final gap = spacing > 0 && index < _controls.length - 1 ? spacing : 0.0;
    final textDirection = Directionality.of(context);
    final before = reverse ? gap : 0.0;
    final after = reverse ? 0.0 : gap;

    Widget? divider;
    if (gap > 0 && dividerThickness > 0) {
      divider = horizontal
          ? Positioned.directional(
              key: const ValueKey("divider"),
              textDirection: textDirection,
              top: 0,
              bottom: 0,
              start: reverse ? 0 : null,
              end: reverse ? null : 0,
              width: gap,
              child: VerticalDivider(width: gap, thickness: dividerThickness))
          : Positioned(
              key: const ValueKey("divider"),
              left: 0,
              right: 0,
              top: reverse ? 0 : null,
              bottom: reverse ? null : 0,
              height: gap,
              child: Divider(height: gap, thickness: dividerThickness));
    }

    return ReorderableItemScope(
      key: ValueKey(keyValue),
      index: index,
      child: ReorderableDelayedDragStartListener(
        index: index,
        enabled: dragHandles && !desktop,
        child: Stack(
          fit: StackFit.passthrough,
          children: [
            Padding(
              padding: horizontal
                  ? EdgeInsetsDirectional.only(start: before, end: after)
                  : EdgeInsets.only(top: before, bottom: after),
              child: ControlWidget(key: ValueKey(keyValue), control: control),
            ),
            if (divider != null) divider,
            if (dragHandles && desktop)
              _desktopDragHandle(context, index,
                  horizontal: horizontal,
                  before: before,
                  after: after,
                  mouseCursor: mouseCursor),
          ],
        ),
      ),
    );
  }

  /// The default desktop drag handle of the item at [index], placed in the
  /// item's [Stack] as [ReorderableListView] places it on a control: centered
  /// at its end in a vertical list, or at its bottom in a horizontal one.
  /// [before] and [after] are the gaps on each side of the control.
  Widget _desktopDragHandle(BuildContext context, int index,
      {required bool horizontal,
      required double before,
      required double after,
      required MouseCursor? mouseCursor}) {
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
    return horizontal
        ? Positioned.directional(
            key: const ValueKey("drag_handle"),
            textDirection: Directionality.of(context),
            start: before,
            end: after,
            bottom: 8,
            child: Align(
                alignment: AlignmentDirectional.bottomCenter, child: handle),
          )
        : Positioned.directional(
            key: const ValueKey("drag_handle"),
            textDirection: Directionality.of(context),
            top: before,
            bottom: after,
            end: 8,
            child:
                Align(alignment: AlignmentDirectional.centerEnd, child: handle),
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

    Widget buildItem(int index) => _buildItem(context, index,
        spacing: spacing,
        dividerThickness: dividerThickness,
        horizontal: horizontal,
        reverse: reverse,
        dragHandles: showDefaultDragHandles,
        mouseCursor: mouseCursor);

    Widget result = LayoutBuilder(
      builder: (BuildContext context, BoxConstraints constraints) {
        var shrinkWrap =
            (!horizontal && constraints.maxHeight == double.infinity) ||
                (horizontal && constraints.maxWidth == double.infinity);

        Widget child = buildControlsOnDemand
            ? ReorderableListView.builder(
                scrollController: _controller,
                physics: widget.control.scrollPhysics,
                dragStartBehavior: widget.control.dragStartBehavior,
                clipBehavior: clipBehavior,
                reverse: reverse,
                cacheExtent: cacheExtent,
                buildDefaultDragHandles: false,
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
                physics: widget.control.scrollPhysics,
                dragStartBehavior: widget.control.dragStartBehavior,
                cacheExtent: cacheExtent,
                reverse: reverse,
                clipBehavior: clipBehavior,
                buildDefaultDragHandles: false,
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
