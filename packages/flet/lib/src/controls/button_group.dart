import 'dart:math' as math;

import 'package:flutter/foundation.dart';
import 'package:flutter/physics.dart';
import 'package:material_ui/material_ui.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/expressive.dart';
import '../utils/numbers.dart';
import '../utils/tooltip.dart';
import '../widgets/error.dart';
import 'base_controls.dart';

/// How much of its width a pressed button of a standard group grows by.
const _pressedExpansion = 0.15;

class ButtonGroupControl extends StatefulWidget {
  final Control control;

  const ButtonGroupControl({super.key, required this.control});

  @override
  State<ButtonGroupControl> createState() => _ButtonGroupControlState();
}

class _ButtonGroupControlState extends State<ButtonGroupControl> {
  final _widths = _GroupWidths();

  @override
  void dispose() {
    _widths.dispose();
    super.dispose();
  }

  List<String> get _selected => widget.control
      .get<List>("selected", [])!
      .map((e) => e.toString())
      .toList();

  /// Applies a click on [item] to the selection, then reports the click.
  void _handlePressed(Control item) {
    final control = widget.control;
    if (control.getBool("selectable", false)!) {
      final value = item.getString("value", "")!;
      final selected = _selected;
      final multiple = control.getBool("allow_multiple_selection", false)!;
      final canDeselect = selected.length > 1 ||
          control.getBool("allow_empty_selection", false)!;

      List<String>? changed;
      if (!selected.contains(value)) {
        changed = [if (multiple) ...selected, value];
      } else if (canDeselect) {
        changed = selected.where((v) => v != value).toList();
      }
      if (changed != null) {
        control.updateProperties({"selected": changed}, notify: true);
        control.triggerEvent("change", changed);
      }
    }
    item.triggerEvent("click");
  }

  @override
  Widget build(BuildContext context) {
    debugPrint("ButtonGroup build: ${widget.control.id}");

    final control = widget.control;
    final items = control.children("items");
    if (items.isEmpty) {
      return const ErrorControl(
          "ButtonGroup.items must contain at least one visible item");
    }

    final size = control.getButtonSizeVariant("size");
    final connected = control.getBool("connected", false)!;
    final selected =
        control.getBool("selectable", false)! ? _selected.toSet() : null;
    _widths.order = connected ? const [] : items.map((i) => i.id).toList();

    return LayoutControl(
      control: control,
      child: Theme(
        data: withStyleVariant(
            Theme.of(context), StyleVariant.material3Expressive),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          spacing:
              control.getDouble("spacing", connected ? 2 : size.groupSpacing)!,
          children: [
            for (final (index, item) in items.indexed)
              _ButtonGroupItem(
                key: ValueKey(item.id),
                item: item..notifyParent = true,
                widths: _widths,
                size: size,
                shape: control.getButtonShapeVariant("shape"),
                variant: item.getExpressiveButtonVariant(
                    "variant",
                    control.getExpressiveButtonVariant(
                        "variant", ExpressiveButtonVariant.filled)),
                connected: connected,
                isFirst: index == 0,
                isLast: index == items.length - 1,
                isSelected: selected?.contains(item.getString("value")),
                onPressed: control.disabled || item.disabled
                    ? null
                    : () => _handlePressed(item),
              ),
          ],
        ),
      ),
    );
  }
}

/// The extra widths of a standard group's buttons while some are pressed.
///
/// A pressed button grows by exactly what its neighbors shrink by, so the
/// group keeps its width.
class _GroupWidths extends ChangeNotifier {
  List<int> _order = const [];

  /// The control ids of the group's buttons, or empty if widths don't change.
  List<int> get order => _order;

  set order(List<int> value) {
    if (listEquals(value, _order)) return;
    _order = value;
    // The buttons may have other neighbors now.
    _taken.clear();
  }

  /// The width each button has when none is pressed, and how much of it can be
  /// taken away, by control id.
  final measure = <int, ({double width, double spare}) Function()>{};

  final _progress = <int, double>{};
  final _taken = <int, Map<int, double>>{};

  /// Computes how much the neighbors of [id] give to it.
  void press(int id) {
    final index = order.indexOf(id);
    if (index == -1) return;
    final neighbors = [
      if (index > 0) order[index - 1],
      if (index < order.length - 1) order[index + 1],
    ];
    if (neighbors.isEmpty) return;
    final share = measure[id]!().width * _pressedExpansion / neighbors.length;
    _taken.remove(id);
    _taken[id] = {
      for (final n in neighbors)
        n: math.min(
            share,
            // Another pressed button may have taken from the same neighbor.
            math.max(
                0,
                measure[n]!().spare -
                    _taken.values.fold(0.0, (sum, t) => sum + (t[n] ?? 0))))
    };
  }

  /// Gives back what the neighbors of [id] gave to it.
  void release(int id) => _taken.remove(id);

  /// Sets how far [id] is into its pressed state, from 0 to 1.
  void setProgress(int id, double value) {
    _progress[id] = value;
    notifyListeners();
  }

  /// Forgets a button that left the group.
  void remove(int id) {
    measure.remove(id);
    _progress.remove(id);
    _taken.remove(id);
  }

  /// The width added to the button [id], negative when it shrinks.
  double extraOf(int id) {
    var extra = 0.0;
    for (final MapEntry(key: pressed, value: taken) in _taken.entries) {
      final progress = _progress[pressed] ?? 0;
      extra += pressed == id
          ? progress * taken.values.fold(0.0, (sum, v) => sum + v)
          : -progress * (taken[id] ?? 0);
    }
    return extra;
  }
}

class _ButtonGroupItem extends StatefulWidget {
  final Control item;
  final _GroupWidths widths;
  final ButtonSizeVariant size;
  final ButtonShapeVariant shape;
  final ExpressiveButtonVariant variant;
  final bool connected;
  final bool isFirst;
  final bool isLast;
  final bool? isSelected;
  final VoidCallback? onPressed;

  const _ButtonGroupItem({
    required super.key,
    required this.item,
    required this.widths,
    required this.size,
    required this.shape,
    required this.variant,
    required this.connected,
    required this.isFirst,
    required this.isLast,
    required this.isSelected,
    required this.onPressed,
  });

  @override
  State<_ButtonGroupItem> createState() => _ButtonGroupItemState();
}

class _ButtonGroupItemState extends State<_ButtonGroupItem>
    with SingleTickerProviderStateMixin {
  final _states = WidgetStatesController();
  late final AnimationController _press =
      AnimationController.unbounded(vsync: this)
        ..addListener(() => widget.widths.setProgress(_id, _press.value));
  late final int _id = widget.item.id;
  bool _pressed = false;

  @override
  void initState() {
    super.initState();
    _states.addListener(_handleStates);
    widget.widths.measure[_id] = _measure;
  }

  @override
  void activate() {
    super.activate();
    _states.addListener(_handleStates);
  }

  @override
  void deactivate() {
    // A pressed button that leaves the tree reports that it isn't pressed any
    // more, when its context can't be used.
    _states.removeListener(_handleStates);
    super.deactivate();
  }

  @override
  void dispose() {
    widget.widths.remove(_id);
    _press.dispose();
    _states.dispose();
    super.dispose();
  }

  /// The button's horizontal padding when no button is pressed.
  double get _padding => widget.item.get("content") == null
      // An icon alone keeps the minimum touch target of 48.
      ? math.max(widget.size.horizontalPadding, (48 - widget.size.iconSize) / 2)
      : widget.size.horizontalPadding;

  ({double width, double spare}) _measure() {
    final width = context.size!.width - widget.widths.extraOf(_id);
    return (
      width: width,
      spare: math.max(0, math.min(width - 48, 2 * (_padding - 4))),
    );
  }

  void _handleStates() {
    final pressed = _states.value.contains(WidgetState.pressed);
    if (pressed == _pressed) return;
    _pressed = pressed;
    if ((widget.connected || MediaQuery.disableAnimationsOf(context)) &&
        (pressed || _press.value == 0)) {
      return;
    }
    if (pressed) widget.widths.press(_id);
    _press
        .animateWith(SpringSimulation(Springs.expressiveFastSpatial,
            _press.value, pressed ? 1 : 0, _press.velocity,
            snapToEnd: true))
        .whenComplete(() {
      if (!_pressed) widget.widths.release(_id);
    });
  }

  /// The corners of a button in a connected group.
  OutlinedBorder _connectedShape(Set<WidgetState> states) {
    final size = widget.size;
    final pressed = states.contains(WidgetState.pressed);
    if (states.contains(WidgetState.selected) && !pressed) {
      return RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(size.height / 2));
    }
    final inner = Radius.circular(
        pressed ? size.connectedPressedRadius : size.connectedInnerRadius);
    final outer = Radius.circular(widget.shape == ButtonShapeVariant.round
        ? size.height / 2
        : size.squareRadius);
    return RoundedRectangleBorder(
        borderRadius: BorderRadiusDirectional.horizontal(
            start: widget.isFirst ? outer : inner,
            end: widget.isLast ? outer : inner));
  }

  @override
  Widget build(BuildContext context) {
    final item = widget.item;
    final icon = item.buildIconOrWidget("icon");
    final selectedIcon = widget.isSelected == true
        ? item.buildIconOrWidget("selected_icon")
        : null;
    final label = item.buildTextOrWidget("content");

    final button = ListenableBuilder(
      listenable: widget.widths,
      builder: (context, _) => buildExpressiveButton(
        variant: widget.variant,
        onPressed: widget.onPressed,
        isSelected: widget.isSelected,
        statesController: _states,
        icon: selectedIcon ?? icon,
        label: label,
        style: ButtonStyle(
          sizeVariant: widget.size,
          shapeVariant: widget.shape,
          minimumSize: WidgetStatePropertyAll(Size(0, widget.size.height)),
          padding: WidgetStatePropertyAll(EdgeInsets.symmetric(
              horizontal:
                  math.max(0, _padding + widget.widths.extraOf(_id) / 2))),
          shape: widget.connected
              ? WidgetStateProperty.resolveWith(_connectedShape)
              : null,
        ),
      ),
    );
    return parseTooltip(item.get("tooltip"), context, button) ?? button;
  }
}
