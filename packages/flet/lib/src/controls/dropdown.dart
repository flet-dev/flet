import 'package:collection/collection.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter/services.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/buttons.dart';
import '../utils/colors.dart';
import '../utils/edge_insets.dart';
import '../utils/form_field.dart';
import '../utils/layout.dart';
import '../utils/menu.dart';
import '../utils/numbers.dart';
import '../utils/text.dart';
import '../utils/textfield.dart';
import 'base_controls.dart';

class DropdownControl extends StatefulWidget {
  final Control control;

  DropdownControl({Key? key, required this.control})
      : super(key: key ?? ValueKey("control_${control.id}"));

  @override
  State<DropdownControl> createState() => _DropdownControlState();
}

class _DropdownControlState extends State<DropdownControl> {
  late final FocusNode _focusNode;
  late final TextEditingController _controller;
  String? _value;
  bool _suppressTextChange = false;

  /// Whether `autofocus` has already been applied, so the dropdown takes focus
  /// only when it is first shown and not again when it rebuilds after losing
  /// focus.
  ///
  /// The focus scope is looked up without depending on it, so the dropdown
  /// does not rebuild each time focus moves elsewhere.
  bool _didAutoFocus = false;

  @override
  void initState() {
    super.initState();

    // initialize controller
    _value = widget.control.getString("value");
    final text = widget.control.getString("text") ?? _value ?? "";
    _controller = TextEditingController(text: text);
    _controller.addListener(_onTextChange);

    _focusNode = FocusNode();
    _focusNode.addListener(_onFocusChange);
    widget.control.addInvokeMethodListener(_invokeMethod);
  }

  void _onTextChange() {
    if (_suppressTextChange) return;

    if (_controller.text != widget.control.getString("text")) {
      widget.control.updateProperties({"text": _controller.text});
      widget.control.triggerEvent("text_change", _controller.text);
    }
  }

  void _onFocusChange() {
    widget.control.triggerEvent(_focusNode.hasFocus ? "focus" : "blur");
  }

  /// Updates text without triggering a text change event.
  void _updateControllerText(String text) {
    _suppressTextChange = true;
    _controller.value = TextEditingValue(
      text: text,
      selection: TextSelection.collapsed(offset: text.length),
    );
    _suppressTextChange = false;
    widget.control.updateProperties({"text": text}, python: false);
  }

  @override
  void dispose() {
    _focusNode.removeListener(_onFocusChange);
    _focusNode.dispose();
    widget.control.removeInvokeMethodListener(_invokeMethod);
    _controller.dispose();
    super.dispose();
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    debugPrint("Dropdown.$name($args)");
    switch (name) {
      case "focus":
        _focusNode.requestFocus();
      case "blur":
        _focusNode.unfocus();
      default:
        throw Exception("Unknown Dropdown method: $name");
    }
  }

  @override
  Widget build(BuildContext context) {
    debugPrint("DropdownMenu build: ${widget.control.id}");

    var theme = Theme.of(context);
    var editable = widget.control.getBool("editable", false)!;
    var autofocus = widget.control.getBool("autofocus", false)!;
    var textSize = widget.control.getDouble("text_size");
    var color = widget.control.getColor("color", context);

    var textAlign = widget.control.getTextAlign("text_align", TextAlign.start)!;

    var fillColor = widget.control.getColor("fill_color", context);
    var menuWidth = widget.control.getDouble("menu_width");
    var bgColor = widget.control.getWidgetStateColor("bgcolor", theme);
    var elevation = widget.control.getWidgetStateDouble("elevation");

    var borders = parseFormFieldBorders(widget.control, theme);

    // `height` sizes the field itself. Wrapping it in a SizedBox (what
    // `height` does for other controls) can't make it shorter than ~48px:
    // the leading icon sits in an InputDecoration prefix slot with a 48x48
    // minimum, and the trailing arrow is an IconButton with the same
    // minimum. Constrain the decoration and both icon slots to the height.
    var fieldHeight = widget.control.getDouble("height");
    BoxConstraints? iconConstraints = fieldHeight == null
        ? null
        : BoxConstraints(
            minWidth: fieldHeight,
            maxWidth: fieldHeight,
            minHeight: 0,
            maxHeight: fieldHeight,
          );

    // Start from the app's input decoration theme: DropdownMenu uses the
    // theme it is given in place of the app's, so unset values must keep the
    // app's (`Theme.input_decoration_theme`) rather than Material's.
    InputDecorationThemeData inputDecorationTheme =
        theme.inputDecorationTheme.copyWith(
      constraints: fieldHeight == null
          ? null
          : BoxConstraints.tightFor(height: fieldHeight),
      prefixIconConstraints: iconConstraints,
      // The trailing IconButton sits inside 4px of padding on each side.
      suffixIconConstraints: fieldHeight == null
          ? null
          : BoxConstraints.tightFor(
              width: fieldHeight - 8 > 0 ? fieldHeight - 8 : fieldHeight,
              height: fieldHeight - 8 > 0 ? fieldHeight - 8 : fieldHeight,
            ),
      filled: widget.control.getBool("filled"),
      fillColor: fillColor,
      hintStyle: widget.control.getTextStyle("hint_style", theme),
      errorStyle: widget.control.getTextStyle("error_style", theme),
      helperStyle: widget.control.getTextStyle("helper_style", theme),
      border: borders.border,
      enabledBorder: borders.enabledBorder,
      focusedBorder: borders.focusedBorder,
      errorBorder: borders.errorBorder,
      focusedErrorBorder: borders.focusedErrorBorder,
      disabledBorder: borders.disabledBorder,
      isDense: widget.control.getBool("dense"),
      contentPadding: widget.control.getPadding("content_padding"),
    );

    TextStyle? textStyle = widget.control.getTextStyle("text_style", theme);
    if (textSize != null || color != null) {
      textStyle =
          (textStyle ?? theme.dropdownMenuTheme.textStyle ?? const TextStyle())
              .copyWith(
                  fontSize: textSize,
                  color: color ?? theme.colorScheme.onSurface);
    }

    MenuStyle? menuStyle = widget.control.getMenuStyle("menu_style", theme);
    if (bgColor != null || elevation != null || menuWidth != null) {
      menuStyle =
          (menuStyle ?? theme.dropdownMenuTheme.menuStyle ?? const MenuStyle())
              .copyWith(
                  backgroundColor: bgColor,
                  elevation: elevation,
                  fixedSize: WidgetStateProperty.all(
                      Size.fromWidth(menuWidth ?? double.infinity)));
    }

    if (textSize != null || color != null) {
      textStyle =
          (textStyle ?? theme.dropdownMenuTheme.textStyle ?? const TextStyle())
              .copyWith(
                  fontSize: textSize,
                  color: color ?? theme.colorScheme.onSurface);
    }

    // build dropdown items
    var options = widget.control
        .children("options")
        .map<DropdownMenuEntry<String>?>((Control itemCtrl) {
          itemCtrl.notifyParent = true;
          bool itemDisabled = widget.control.disabled || itemCtrl.disabled;
          ButtonStyle? style = withInheritedTextStyle(
              itemCtrl.getButtonStyle("style", theme),
              theme.menuButtonTheme.style,
              theme);

          var optionKey = itemCtrl.getString("key");
          var optionText = itemCtrl.getString("text");

          var optionValue = optionKey ?? optionText;
          var optionLabel = optionText ?? optionKey;
          if (optionValue == null || optionLabel == null) {
            return null;
          }

          return DropdownMenuEntry<String>(
            enabled: !itemDisabled,
            value: optionValue,
            label: optionLabel,
            labelWidget: itemCtrl.buildWidget("content"),
            leadingIcon: itemCtrl.buildIconOrWidget("leading_icon"),
            trailingIcon: itemCtrl.buildIconOrWidget("trailing_icon"),
            style: style,
          );
        })
        .nonNulls
        .toList();

    var value = widget.control.getString("value");
    var selectedOption = options.firstWhereOrNull((o) => o.value == value);
    value = selectedOption?.value;

    // Force DropdownMenu to rebuild when option set changes so it recalculates
    // its intrinsic width (otherwise a long option added later can keep the
    // old, narrower menu size).
    final dropdownMenuKey = ValueKey<int>(
        Object.hashAll(options.map((o) => Object.hash(o.value, o.label))));

    // keep controller text in sync with backend-driven value changes
    if (_value != value) {
      if (value == null) {
        if (_value != null && _controller.text.isNotEmpty) {
          // clears dropdown field
          _updateControllerText("");
        }
      } else {
        final String entryLabel =
            selectedOption?.label ?? widget.control.getString("text") ?? value;
        if (_controller.text != entryLabel) {
          _updateControllerText(entryLabel);
        }
      }
      _value = value;
    }

    TextCapitalization textCapitalization = widget.control
        .getTextCapitalization("capitalization", TextCapitalization.none)!;
    FilteringTextInputFormatter? inputFilter =
        widget.control.getTextInputFormatter("input_filter");

    List<TextInputFormatter>? inputFormatters = [];
    if (inputFilter != null) {
      inputFormatters.add(inputFilter);
    }
    if (textCapitalization != TextCapitalization.none) {
      inputFormatters.add(TextCapitalizationFormatter(textCapitalization));
    }

    _focusNode.canRequestFocus = editable;

    int expand = widget.control.getExpand("expand", 0)!;
    var width = widget.control.getDouble("width");
    // `DropdownMenu` keeps its own width under a tight width constraint, so
    // fill the width when the parent stretches its children, as `TextField`
    // does there.
    EdgeInsets? expandedInsets = expand > 0
        ? widget.control.getPadding("expanded_insets", EdgeInsets.zero)
        : width == null && _parentStretchesWidth(widget.control)
            ? EdgeInsets.zero
            : null;

    Widget dropDown = DropdownMenu<String>(
      key: dropdownMenuKey,
      enabled: !widget.control.disabled,
      focusNode: _focusNode,
      controller: _controller,
      initialSelection: value,
      enableFilter: widget.control.getBool("enable_filter", false)!,
      enableSearch: widget.control.getBool("enable_search", true)!,
      menuHeight: widget.control.getDouble("menu_height"),
      label: widget.control.buildTextOrWidget("label",
          textStyle: widget.control.getTextStyle("label_style", theme)),
      leadingIcon: widget.control.buildIconOrWidget("leading_icon"),
      trailingIcon: widget.control.buildIconOrWidget("trailing_icon"),
      selectedTrailingIcon:
          widget.control.buildIconOrWidget("selected_trailing_icon"),
      textStyle: textStyle,
      textAlign: textAlign,
      width: width,
      errorText: widget.control.getString("error_text"),
      hintText: widget.control.getString("hint_text"),
      helperText: widget.control.getString("helper_text"),
      menuStyle: menuStyle,
      expandedInsets: expandedInsets,
      inputDecorationTheme: inputDecorationTheme,
      inputFormatters: inputFormatters.isEmpty ? null : inputFormatters,
      textInputAction: widget.control.getTextInputAction("text_input_action"),
      onSelected: widget.control.disabled
          ? null
          : (String? selection) {
              _value = selection;
              widget.control.updateProperties({"value": selection});
              widget.control.triggerEvent("select", selection);
            },
      dropdownMenuEntries: options,
    );

    if (!_didAutoFocus && autofocus) {
      _didAutoFocus = true;
      SchedulerBinding.instance.addPostFrameCallback((_) {
        if (!mounted) return;
        FocusScope.of(context, createDependency: false).autofocus(_focusNode);
      });
    }

    return LayoutControl(control: widget.control, child: dropDown);
  }
}

/// A vertical ListView and a stretch-aligned View or non-wrapping Column
/// give their children the full width.
bool _parentStretchesWidth(Control control) {
  var parent = control.parent;
  switch (parent?.type) {
    case "Column" when !parent!.getBool("wrap", false)!:
    case "View":
      return parent!.getString("horizontal_alignment") == "stretch";
    case "ListView":
      return !parent!.getBool("horizontal", false)!;
    default:
      return false;
  }
}
