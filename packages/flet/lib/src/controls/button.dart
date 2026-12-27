import 'package:material_ui/material_ui.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/buttons.dart';
import '../utils/colors.dart';
import '../utils/client_actions.dart';
import '../utils/expressive.dart';
import '../utils/misc.dart';
import '../utils/numbers.dart';
import '../widgets/flet_store_mixin.dart';
import 'base_controls.dart';

class ButtonControl extends StatefulWidget {
  final Control control;

  ButtonControl({Key? key, required this.control})
      : super(key: key ?? ValueKey("control_${control.id}"));

  @override
  State<ButtonControl> createState() => _ButtonControlState();
}

class _ButtonControlState extends State<ButtonControl> with FletStoreMixin {
  late final FocusNode _focusNode;

  @override
  void initState() {
    super.initState();
    _focusNode = FocusNode();
    _focusNode.addListener(_onFocusChange);
    widget.control.addInvokeMethodListener(_invokeMethod);
  }

  @override
  void dispose() {
    _focusNode.removeListener(_onFocusChange);
    _focusNode.dispose();
    widget.control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }

  void _onFocusChange() {
    widget.control.triggerEvent(_focusNode.hasFocus ? "focus" : "blur");
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "focus":
        _focusNode.requestFocus();
      default:
        throw Exception("Unknown Button method: $name");
    }
  }

  @override
  Widget build(BuildContext context) {
    debugPrint("Button build: ${widget.control.id}");

    bool isFilledButton = widget.control.type == "FilledButton";
    bool isFilledTonalButton = widget.control.type == "FilledTonalButton";
    bool isTextButton = widget.control.type == "TextButton";
    bool isOutlinedButton = widget.control.type == "OutlinedButton";

    var iconColor = widget.control.getColor("icon_color", context);
    var clipBehavior =
        widget.control.getClipBehavior("clip_behavior", Clip.none)!;
    var autofocus = widget.control.getBool("autofocus", false)!;

    var icon = widget.control.buildIconOrWidget("icon", color: iconColor);
    var content = widget.control.buildTextOrWidget("content");

    Function()? onPressed = !widget.control.disabled
        ? () {
            runControlActions(context, widget.control);
            widget.control.triggerEvent("click");
          }
        : null;

    Function()? onLongPressHandler = !widget.control.disabled
        ? () {
            widget.control.triggerEvent("long_press");
          }
        : null;

    Function(bool)? onHoverHandler = !widget.control.disabled
        ? (state) {
            widget.control.triggerEvent("hover", state);
          }
        : null;

    Widget? button;

    var theme = Theme.of(context);

    final styleValue =
        widget.control.internals?["style"] ?? widget.control.get("style");
    final expressive = usesExpressiveStyle(context);
    ButtonStyle? style;
    if (expressive) {
      // The expressive defaults depend on the button's size, state and type,
      // so only what the app sets overrides them.
      style = parseButtonStyle(styleValue, theme);
      style =
          style?.copyWith(iconColor: style.iconColor ?? style.foregroundColor);
    } else {
      style = parseButtonStyle(
        styleValue,
        theme,
        defaultForegroundColor: widget.control
            .getColor("color", context, theme.colorScheme.primary)!,
        defaultBackgroundColor: widget.control
            .getColor("bgcolor", context, theme.colorScheme.surface)!,
        defaultOverlayColor: theme.colorScheme.primary.withValues(alpha: 0.08),
        defaultShadowColor: theme.colorScheme.shadow,
        defaultSurfaceTintColor: theme.colorScheme.surfaceTint,
        defaultElevation: widget.control.getDouble("elevation", 1)!,
        defaultPadding: const EdgeInsets.symmetric(horizontal: 8),
        defaultBorderSide: BorderSide.none,
        defaultShape: theme.useMaterial3
            ? const StadiumBorder()
            : RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
      );
    }
    final themeStyle = isFilledButton || isFilledTonalButton
        ? theme.filledButtonTheme.style
        : isTextButton
            ? theme.textButtonTheme.style
            : isOutlinedButton
                ? theme.outlinedButtonTheme.style
                : theme.elevatedButtonTheme.style;
    style = withInheritedTextStyle(style, themeStyle, theme,
        base: expressive
            ? (style?.sizeVariant ??
                    themeStyle?.sizeVariant ??
                    ButtonSizeVariant.small)
                .labelStyle(theme.textTheme)
            : null);
    final isSelected = widget.control.getBool("selected");

    if (icon != null && content != null) {
      if (isFilledButton) {
        button = FilledButton.icon(
            style: style,
            autofocus: autofocus,
            focusNode: _focusNode,
            isSelected: isSelected,
            onPressed: onPressed,
            onLongPress: onLongPressHandler,
            onHover: onHoverHandler,
            clipBehavior: clipBehavior,
            icon: icon,
            label: content);
      } else if (isFilledTonalButton) {
        button = FilledButton.tonalIcon(
            style: style,
            autofocus: autofocus,
            focusNode: _focusNode,
            isSelected: isSelected,
            onPressed: onPressed,
            onLongPress: onLongPressHandler,
            onHover: onHoverHandler,
            clipBehavior: clipBehavior,
            icon: icon,
            label: content);
      } else if (isTextButton) {
        button = TextButton.icon(
          autofocus: autofocus,
          focusNode: _focusNode,
          onPressed: onPressed,
          onLongPress: onLongPressHandler,
          onHover: onHoverHandler,
          style: style,
          clipBehavior: clipBehavior,
          icon: icon,
          label: content,
        );
      } else if (isOutlinedButton) {
        button = OutlinedButton.icon(
            autofocus: autofocus,
            focusNode: _focusNode,
            isSelected: isSelected,
            onPressed: onPressed,
            onLongPress: onLongPressHandler,
            clipBehavior: clipBehavior,
            style: style,
            icon: icon,
            label: content);
      } else {
        button = ElevatedButton.icon(
            style: style,
            autofocus: autofocus,
            focusNode: _focusNode,
            isSelected: isSelected,
            onPressed: onPressed,
            onLongPress: onLongPressHandler,
            onHover: onHoverHandler,
            clipBehavior: clipBehavior,
            icon: icon,
            label: content);
      }
    } else {
      if (isFilledButton) {
        button = FilledButton(
            style: style,
            autofocus: autofocus,
            focusNode: _focusNode,
            isSelected: isSelected,
            onPressed: onPressed,
            onLongPress: onLongPressHandler,
            onHover: onHoverHandler,
            clipBehavior: clipBehavior,
            child: content ?? icon);
      } else if (isFilledTonalButton) {
        button = FilledButton.tonal(
            style: style,
            autofocus: autofocus,
            focusNode: _focusNode,
            isSelected: isSelected,
            onPressed: onPressed,
            onLongPress: onLongPressHandler,
            onHover: onHoverHandler,
            clipBehavior: clipBehavior,
            child: content ?? icon);
      } else if (isTextButton) {
        button = TextButton(
            autofocus: autofocus,
            focusNode: _focusNode,
            style: style,
            onPressed: onPressed,
            onLongPress: onLongPressHandler,
            onHover: onHoverHandler,
            clipBehavior: clipBehavior,
            child: content ?? icon ?? const Text(""));
      } else if (isOutlinedButton) {
        button = OutlinedButton(
            autofocus: autofocus,
            focusNode: _focusNode,
            isSelected: isSelected,
            onPressed: onPressed,
            onLongPress: onLongPressHandler,
            clipBehavior: clipBehavior,
            onHover: onHoverHandler,
            style: style,
            child: content ?? icon);
      } else {
        button = ElevatedButton(
            style: style,
            autofocus: autofocus,
            focusNode: _focusNode,
            isSelected: isSelected,
            onPressed: onPressed,
            onLongPress: onLongPressHandler,
            onHover: onHoverHandler,
            clipBehavior: clipBehavior,
            child: content ?? icon);
      }
    }

    return LayoutControl(control: widget.control, child: button);
  }
}
