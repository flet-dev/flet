import 'package:collection/collection.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter/services.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/animations.dart';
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

/// Minimum width of the trailing arrow button: an IconButton's own minimum,
/// 40 in Material 3 and 48 in Material 2. With the 4px of padding on each
/// side of it, its slot is as wide as when the dropdown sets no size.
double _trailingButtonMinWidth(ThemeData theme) => theme.useMaterial3 ? 40 : 48;

/// Height cap for the trailing arrow's slot in a dense dropdown: the button
/// inside is then 24 tall, enough for the 18px icon of a dense field.
const double _denseTrailingSlotHeight = 32;

/// The `width` and `height` of the field, null where it sizes itself.
typedef _FieldSize = ({double? width, double? height});

/// Animates between two sizes of the field. A dimension that is set or unset
/// changes at once, as there is no number to animate from or to.
class _FieldSizeTween extends Tween<_FieldSize> {
  _FieldSizeTween({super.begin, super.end});

  /// Interpolates one dimension.
  double? _lerp(double? a, double? b, double t) =>
      a == null || b == null ? b : a + (b - a) * t;

  @override
  _FieldSize lerp(double t) => (
        width: _lerp(begin!.width, end!.width, t),
        height: _lerp(begin!.height, end!.height, t),
      );
}

/// Builds the field at [size], animated over [animation] when it is set.
///
/// Without [animation], the field takes [size] at once and an animation that
/// is still running ends there, so turning [animation] on again later
/// animates only from the size shown.
class _AnimatedFieldSize extends ImplicitlyAnimatedWidget {
  /// The size the field takes, or animates to.
  final _FieldSize size;

  /// Whether a change of [size] is animated.
  final bool animate;

  /// Builds the field at the size of the current frame.
  final Widget Function(BuildContext context, _FieldSize size) builder;

  _AnimatedFieldSize({
    super.key,
    required this.size,
    required this.builder,
    ImplicitAnimationDetails? animation,
  })  : animate = animation != null,
        super(
            duration: animation?.duration ?? Duration.zero,
            curve: animation?.curve ?? Curves.linear);

  @override
  AnimatedWidgetBaseState<_AnimatedFieldSize> createState() =>
      _AnimatedFieldSizeState();
}

/// Keeps the tween of [_AnimatedFieldSize] between builds.
class _AnimatedFieldSizeState
    extends AnimatedWidgetBaseState<_AnimatedFieldSize> {
  /// The tween from the size shown to the target size.
  _FieldSizeTween? _size;

  @override
  void forEachTween(TweenVisitor<dynamic> visitor) {
    _size = visitor(_size, widget.size,
            (value) => _FieldSizeTween(begin: value as _FieldSize))
        as _FieldSizeTween?;
  }

  @override
  void didUpdateWidget(_AnimatedFieldSize oldWidget) {
    super.didUpdateWidget(oldWidget);
    // A zero duration doesn't end an animation whose target is unchanged, so
    // without `animate_size` the tween is set to the target and stopped.
    if (!widget.animate) {
      _size = _FieldSizeTween(begin: widget.size, end: widget.size);
      controller.value = 1.0;
    }
  }

  @override
  Widget build(BuildContext context) =>
      widget.builder(context, _size!.evaluate(animation));
}

/// Replaces the given dimensions of [size] in every widget state, and keeps
/// its other ones, or no limit where it has none.
WidgetStateProperty<Size> _overrideSize(WidgetStateProperty<Size?>? size,
        {double? width, double? height}) =>
    WidgetStateProperty.resolveWith((states) {
      final base = size?.resolve(states) ?? Size.infinite;
      return Size(width ?? base.width, height ?? base.height);
    });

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

  /// Keeps the menu's state, such as the text typed in it, when `animate_size`
  /// adds or removes a widget above it.
  final GlobalKey _menuKey = GlobalKey();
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

  /// Whether the field is dense, by its own `dense` or the app theme's.
  bool _isDense(ThemeData theme) =>
      widget.control.getBool("dense") ?? theme.inputDecorationTheme.isDense;

  /// The decoration of a field [height] tall, or as tall as its content needs
  /// if [height] is null.
  InputDecorationThemeData _buildInputDecorationTheme(
      BuildContext context, double? height) {
    var theme = Theme.of(context);
    var fillColor = widget.control.getColor("fill_color", context);
    var borders = parseFormFieldBorders(widget.control, theme);
    var filled = widget.control.getBool("filled");
    var denseProp = widget.control.getBool("dense");
    var hasSubtext = widget.control.getString("helper_text") != null ||
        widget.control.getString("error_text") != null;
    var contentPadding = widget.control.getPadding("content_padding");
    var visualDensity =
        theme.inputDecorationTheme.visualDensity ?? theme.visualDensity;

    // How the field's height is decided (see InputDecorator): the field is as
    // tall as the taller of its text (with its vertical content padding) and
    // its icon slots, and at least 48 unless dense.
    //
    // The trailing arrow is an IconButton that DropdownMenu wraps in 4px of
    // padding, and DropdownMenu hands it the decoration's
    // `suffixIconConstraints` too, so the same constraints size both the slot
    // and the button inside it. A slot exactly `height` tall makes the field
    // exactly that tall, and the button then fills it, less the padding.
    BoxConstraints? prefixIconConstraints;
    BoxConstraints? suffixIconConstraints;
    var isDense = denseProp;
    if (height != null) {
      // Below 48 the field must be dense, or it can't get shorter than 48.
      if (height < kMinInteractiveDimension) isDense = true;
      suffixIconConstraints = BoxConstraints(
          minWidth: _trailingButtonMinWidth(theme),
          minHeight: height,
          maxHeight: height);
      // The leading slot keeps its usual minimum width but no minimum
      // height, so it can't make the field taller than `height` either.
      prefixIconConstraints = visualDensity
          .effectiveConstraints(const BoxConstraints(
              minWidth: kMinInteractiveDimension,
              minHeight: kMinInteractiveDimension))
          .copyWith(minHeight: 0, maxHeight: height);
      // The height is fixed and the text is centered in it, so vertical
      // padding could only push the text out of the field. Keep the
      // horizontal padding: the app theme's if unset, or else Material's
      // default for this border.
      var horizontalPadding = contentPadding ??
          theme.inputDecorationTheme.contentPadding
              ?.resolve(Directionality.of(context)) ??
          EdgeInsets.symmetric(
              horizontal: (borders.border ?? theme.inputDecorationTheme.border)!
                          .isOutline ||
                      (filled ?? theme.inputDecorationTheme.filled)
                  ? 12
                  : 0);
      contentPadding = EdgeInsets.only(
          left: horizontalPadding.left, right: horizontalPadding.right);
    } else if (_isDense(theme)) {
      // A plain IconButton is 40 tall, or 48 with the padded tap target of
      // touch platforms, so its slot would keep a dense field as tall as a
      // regular one. Cap it so the text decides the height, as in a dense
      // TextField.
      suffixIconConstraints = BoxConstraints(
          minWidth: _trailingButtonMinWidth(theme),
          maxHeight: _denseTrailingSlotHeight);
    }

    // Start from the app's input decoration theme: DropdownMenu uses the
    // theme it is given in place of the app's, so unset values must keep the
    // app's (`Theme.input_decoration_theme`) rather than Material's.
    return theme.inputDecorationTheme.copyWith(
      // The text and the slots above leave the field exactly `height` tall,
      // unless the text can't fit (say, a floating label above it under an
      // underline border). Then keep it to `height` anyway. Not when there is
      // helper or error text: these constraints also cover the text below
      // the field, whose height isn't known here, so the field grows instead.
      constraints: height != null && !hasSubtext
          ? BoxConstraints(maxHeight: height)
          : null,
      prefixIconConstraints: prefixIconConstraints,
      suffixIconConstraints: suffixIconConstraints,
      filled: filled,
      fillColor: fillColor,
      hoverColor: widget.control.getColor("hover_color", context),
      hintStyle: widget.control.getTextStyle("hint_style", theme),
      errorStyle: widget.control.getTextStyle("error_style", theme),
      helperStyle: widget.control.getTextStyle("helper_style", theme),
      border: borders.border,
      enabledBorder: borders.enabledBorder,
      focusedBorder: borders.focusedBorder,
      errorBorder: borders.errorBorder,
      focusedErrorBorder: borders.focusedErrorBorder,
      disabledBorder: borders.disabledBorder,
      isDense: isDense,
      contentPadding: contentPadding,
    );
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

    var menuWidth = widget.control.getDouble("menu_width");
    var bgColor = widget.control.getWidgetStateColor("bgcolor", theme);
    var elevation = widget.control.getWidgetStateDouble("elevation");

    TextStyle? textStyle = widget.control.getTextStyle("text_style", theme);
    if (textSize != null || color != null) {
      textStyle =
          (textStyle ?? theme.dropdownMenuTheme.textStyle ?? const TextStyle())
              .copyWith(
                  fontSize: textSize,
                  color: color ?? theme.colorScheme.onSurface);
    }

    var menuHeight = widget.control.getDouble("menu_height");
    MenuStyle? menuStyle = widget.control.getMenuStyle("menu_style", theme);
    if (bgColor != null ||
        elevation != null ||
        menuWidth != null ||
        menuHeight != null) {
      // A menu style passed to DropdownMenu replaces its default one, whose
      // standard visual density keeps the menu as wide as the field. Without
      // it the menu takes the theme's density, which on desktop is compact:
      // 8px narrower than the field, with shorter options.
      final baseStyle = menuStyle ??
          theme.dropdownMenuTheme.menuStyle ??
          const MenuStyle(visualDensity: VisualDensity.standard);
      menuStyle = baseStyle.copyWith(
        backgroundColor: bgColor,
        elevation: elevation,
        // `menu_height` is a maximum: a menu with fewer options is shorter.
        // It isn't passed as DropdownMenu.menuHeight, which replaces the
        // whole maximumSize and would drop `menu_width` from it.
        maximumSize: menuWidth != null || menuHeight != null
            ? _overrideSize(baseStyle.maximumSize,
                width: menuWidth, height: menuHeight)
            : null,
        // DropdownMenu makes the menu at least as wide as the field, up to
        // the maximum width, so the maximum alone gives a narrower menu its
        // width but not a wider one. A fixed width gives both. A fixed size
        // also fixes the height when there is a maximum height, so a menu
        // with both `menu_width` and `menu_height` is exactly that tall.
        fixedSize: menuWidth != null
            ? _overrideSize(baseStyle.fixedSize, width: menuWidth)
            : null,
      );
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
    var height = widget.control.getDouble("height");
    // `DropdownMenu` keeps its own width under a tight width constraint, so
    // fill the width when the parent stretches its children, as `TextField`
    // does there.
    EdgeInsets? expandedInsets = expand > 0
        ? widget.control.getPadding("expanded_insets", EdgeInsets.zero)
        : width == null && _parentStretchesWidth(widget.control)
            ? EdgeInsets.zero
            : null;

    if (!_didAutoFocus && autofocus) {
      _didAutoFocus = true;
      SchedulerBinding.instance.addPostFrameCallback((_) {
        if (!mounted) return;
        FocusScope.of(context, createDependency: false).autofocus(_focusNode);
      });
    }

    Widget buildMenu(BuildContext context, _FieldSize size) {
      final dropdownMenu = DropdownMenu<String>(
        key: dropdownMenuKey,
        enabled: !widget.control.disabled,
        focusNode: _focusNode,
        controller: _controller,
        initialSelection: value,
        enableFilter: widget.control.getBool("enable_filter", false)!,
        enableSearch: widget.control.getBool("enable_search", true)!,
        label: widget.control.buildTextOrWidget("label",
            textStyle: widget.control.getTextStyle("label_style", theme)),
        leadingIcon: widget.control.buildIconOrWidget("leading_icon"),
        trailingIcon: widget.control.buildIconOrWidget("trailing_icon"),
        selectedTrailingIcon:
            widget.control.buildIconOrWidget("selected_trailing_icon"),
        textStyle: textStyle,
        textAlign: textAlign,
        width: size.width,
        errorText: widget.control.getString("error_text"),
        hintText: widget.control.getString("hint_text"),
        helperText: widget.control.getString("helper_text"),
        menuStyle: menuStyle,
        expandedInsets: expandedInsets,
        inputDecorationTheme: _buildInputDecorationTheme(context, size.height),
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

      // The trailing button of a field with a set height or a dense one is sized
      // to the field, so it can be much taller than wide, or too short for its
      // usual 8px padding around the icon. Drop that padding, so the icon keeps
      // its room, and make it round, so its hover and press highlight stays a
      // circle that fits inside the field instead of a tall pill.
      //
      // The theme is there for every field: adding it later would recreate the
      // menu, which closes it and discards the text typed in it.
      // With `expandedInsets`, `DropdownMenu` takes its width from its parent,
      // so a set width is applied around it, as when `expand` doesn't stretch
      // the field across, such as in a `Column`. The box is there for every
      // field, for the same reason as the theme below.
      final field = SizedBox(
          width: expandedInsets != null ? size.width : null,
          child: dropdownMenu);

      var iconButtonTheme = IconButtonTheme.of(context);
      return IconButtonTheme(
        data: size.height != null || _isDense(theme)
            ? IconButtonThemeData(
                style: const ButtonStyle(
                padding: WidgetStatePropertyAll(EdgeInsets.zero),
                shape: WidgetStatePropertyAll(CircleBorder()),
              ).merge(iconButtonTheme.style))
            : iconButtonTheme,
        child: field,
      );
    }

    // The generic size wrapper skips the width and height of this control, so
    // `animate_size` is applied here.
    final animation = widget.control.getAnimation("animate_size");
    Widget dropdown = _AnimatedFieldSize(
      key: _menuKey,
      size: (width: width, height: height),
      animation: animation,
      builder: buildMenu,
    );
    if (animation != null && width == null && height == null) {
      dropdown = AnimatedSize(
          duration: animation.duration,
          curve: animation.curve,
          child: dropdown);
    }

    return LayoutControl(control: widget.control, child: dropdown);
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
