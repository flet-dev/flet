import 'package:material_ui/material_ui.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/animations.dart';
import '../utils/borders.dart';
import '../utils/box.dart';
import '../utils/colors.dart';
import '../utils/edge_insets.dart';
import '../utils/misc.dart';
import '../utils/mouse.dart';
import '../utils/numbers.dart';
import '../utils/text.dart';
import '../utils/theme.dart';
import '../widgets/error.dart';
import 'base_controls.dart';

class ChipControl extends StatefulWidget {
  final Control control;

  ChipControl({Key? key, required this.control})
      : super(key: key ?? ValueKey("control_${control.id}"));

  @override
  State<ChipControl> createState() => _ChipControlState();
}

class _ChipControlState extends State<ChipControl> {
  bool _selected = false;
  late final FocusNode _focusNode;

  @override
  void initState() {
    super.initState();
    _focusNode = FocusNode();
    _focusNode.addListener(_onFocusChange);
  }

  @override
  void dispose() {
    _focusNode.removeListener(_onFocusChange);
    _focusNode.dispose();
    super.dispose();
  }

  void _onFocusChange() {
    widget.control.triggerEvent(_focusNode.hasFocus ? "focus" : "blur");
  }

  @override
  Widget build(BuildContext context) {
    debugPrint("Chip build: ${widget.control.id}");
    bool disabled = widget.control.disabled;

    var label = widget.control.buildTextOrWidget("label");
    if (label == null) {
      return const ErrorControl("Chip.label must be provided and visible");
    }

    var onClick = widget.control.hasEventHandler("click");
    var onDelete = widget.control.hasEventHandler("delete");
    var onSelect = widget.control.hasEventHandler("select");
    if (onSelect && onClick) {
      return const ErrorControl(
          "Chip cannot have both on_select and on_click events specified");
    }

    bool selected = widget.control.getBool("selected", false)!;
    if (_selected != selected) {
      _selected = selected;
    }

    var theme = Theme.of(context);
    var autofocus = widget.control.getBool("autofocus", false)!;
    var mouseCursor = widget.control.getMouseCursor("mouse_cursor");
    var avatar = widget.control.buildWidget("leading");
    var backgroundColor = widget.control.getColor("bgcolor", context);
    var deleteButtonTooltipMessage =
        widget.control.getString("delete_icon_tooltip");
    var deleteIcon = widget.control.buildWidget("delete_icon");
    var deleteIconColor = widget.control.getColor("delete_icon_color", context);
    var elevation = widget.control.getDouble("elevation");
    var padding = widget.control.getPadding("padding");
    var labelPadding = widget.control.getPadding("label_padding");
    var labelStyle = widget.control.getTextStyle("label_text_style", theme);
    var shadowColor = widget.control.getColor("shadow_color", context);
    var shape = widget.control.getShape("shape", theme);
    var color = widget.control.getWidgetStateColor("color", theme);
    var side = widget.control.getBorderSide("border_side", theme);
    var clipBehavior =
        widget.control.getClipBehavior("clip_behavior", Clip.none)!;
    var visualDensity = widget.control.getVisualDensity("visual_density");
    var avatarBoxConstraints =
        widget.control.getBoxConstraints("leading_size_constraints");
    var deleteIconBoxConstraints =
        parseBoxConstraints(widget.control.get("delete_icon_size_constraints"));
    var chipAnimationStyle = ChipAnimationStyle(
      enableAnimation:
          widget.control.getAnimationStyle("enable_animation_style"),
      selectAnimation:
          widget.control.getAnimationStyle("select_animation_style"),
      avatarDrawerAnimation: parseAnimationStyle(
          widget.control.get("leading_drawer_animation_style")),
      deleteDrawerAnimation: parseAnimationStyle(
          widget.control.get("delete_drawer_animation_style")),
    );

    // A RawChip rather than an InputChip, which turns itself off without
    // handlers, so that a chip without handlers looks enabled, and the chip
    // stays one widget, with its animations, as its handlers change.
    // InputChip's defaults are private: they're taken from the RawChip an
    // InputChip builds.
    final inputChip = InputChip(
      label: label,
      isEnabled: !disabled,
      selected: _selected,
    ).build(context);
    final inputChipDefaults = inputChip is RawChip ? inputChip : null;
    final chip = RawChip(
      defaultProperties: inputChipDefaults?.defaultProperties,
      autofocus: autofocus,
      focusNode: _focusNode,
      label: label,
      mouseCursor: mouseCursor,
      avatar: avatar,
      backgroundColor: backgroundColor,
      checkmarkColor: widget.control.getColor("check_color", context),
      selected: _selected,
      showCheckmark: widget.control.getBool("show_checkmark", true)!,
      deleteButtonTooltipMessage: deleteButtonTooltipMessage,
      deleteIcon: deleteIcon ?? inputChipDefaults?.deleteIcon,
      deleteIconColor: deleteIconColor,
      disabledColor: widget.control.getColor("disabled_color", context),
      elevation: elevation,
      isEnabled: !disabled,
      tapEnabled: onClick || onSelect,
      padding: padding,
      labelPadding: labelPadding,
      labelStyle: labelStyle,
      selectedColor: widget.control.getColor("selected_color", context),
      selectedShadowColor:
          widget.control.getColor("selected_shadow_color", context),
      shadowColor: shadowColor,
      shape: shape,
      color: color,
      pressElevation: widget.control.getDouble("elevation_on_click"),
      side: side,
      clipBehavior: clipBehavior,
      visualDensity: visualDensity,
      avatarBoxConstraints: avatarBoxConstraints,
      deleteIconBoxConstraints: deleteIconBoxConstraints,
      chipAnimationStyle: chipAnimationStyle,
      onPressed: onClick && !disabled
          ? () {
              widget.control.triggerEvent("click");
            }
          : null,
      onDeleted: onDelete && !disabled
          ? () {
              widget.control.triggerEvent("delete");
            }
          : null,
      onSelected: onSelect && !disabled
          ? (bool selected) {
              _selected = selected;
              widget.control
                  .updateProperties({"selected": selected}, notify: true);
              widget.control.triggerEvent("select", selected);
            }
          : null,
    );

    return LayoutControl(control: widget.control, child: chip);
  }
}
