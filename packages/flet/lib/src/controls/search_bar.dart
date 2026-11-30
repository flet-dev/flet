import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/borders.dart';
import '../utils/box.dart';
import '../utils/colors.dart';
import '../utils/edge_insets.dart';
import '../utils/form_field.dart';
import '../utils/numbers.dart';
import '../utils/text.dart';
import 'base_controls.dart';
import 'control_widget.dart';

class SearchBarControl extends StatefulWidget {
  final Control control;

  SearchBarControl({Key? key, required this.control})
      : super(key: key ?? ValueKey("control_${control.id}"));

  @override
  State<SearchBarControl> createState() => _SearchBarControlState();
}

class _SearchBarControlState extends State<SearchBarControl> {
  late final SearchController _controller;

  TextCapitalization? _textCapitalization;
  late final FocusNode _focusNode;
  String? _lastFocusValue;
  String? _lastBlurValue;

  @override
  void initState() {
    super.initState();
    _controller = SearchController();
    _controller.addListener(_searchTextChanged);
    _focusNode = FocusNode();
    _focusNode.addListener(_onFocusChange);
    widget.control.addInvokeMethodListener(_invokeMethod);
  }

  void _onFocusChange() {
    widget.control.triggerEvent(_focusNode.hasFocus ? "focus" : "blur");
  }

  @override
  void dispose() {
    _controller.removeListener(_searchTextChanged);
    _controller.dispose();
    _focusNode.removeListener(_onFocusChange);
    _focusNode.dispose();
    widget.control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }

  void _searchTextChanged() {
    _updateValue(_controller.text);
  }

  void _updateValue(String value) {
    value = applyCapitalization(value);
    if (_controller.value.text != value) {
      _controller.value = TextEditingValue(
        text: value,
        selection: TextSelection.collapsed(offset: value.length),
      );
    }

    widget.control.updateProperties({"value": value});
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    debugPrint("SearchBar.$name($args)");
    switch (name) {
      case "close_view":
        if (_controller.isOpen) {
          var text = args["text"];
          _updateValue(text);
          _controller.closeView(text);
        }
        break;
      case "open_view":
        if (!_controller.isOpen) {
          _controller.openView();
        }
        break;
      case "focus":
        _focusNode.requestFocus();
      case "blur":
        _focusNode.unfocus();
        if (_controller.isOpen) {
          _unfocusViewHeader();
        }
      default:
        throw Exception("Unknown SearchBar method: $name");
    }
  }

  /// Removes focus from the text field in the header of the open view.
  ///
  /// [SearchAnchor] builds that text field with a focus node of its own, so it
  /// is reached through the primary focus. The primary focus is unfocused only
  /// when it belongs to a text field driven by this SearchBar's [_controller],
  /// which leaves focus alone when it is held by another control, such as a
  /// text field in the suggestions or in a dialog shown over the view.
  void _unfocusViewHeader() {
    final primaryFocus = FocusManager.instance.primaryFocus;
    final editable =
        primaryFocus?.context?.findAncestorStateOfType<EditableTextState>();
    if (identical(editable?.widget.controller, _controller)) {
      primaryFocus!.unfocus();
    }
  }

  String applyCapitalization(String text) {
    switch (_textCapitalization) {
      /// Capitalizes the first character of each word.
      case TextCapitalization.words:
        return text
            .split(RegExp(r'\s+'))
            .map((word) => word.isNotEmpty
                ? word[0].toUpperCase() + word.substring(1).toLowerCase()
                : word)
            .join(' ');

      /// Capitalizes the first character of each sentence.
      case TextCapitalization.sentences:
        return text
            .split('. ')
            .map((sentence) => sentence.isNotEmpty
                ? sentence.trimLeft()[0].toUpperCase() +
                    sentence.substring(1).toLowerCase()
                : sentence)
            .join('. ');

      /// Capitalizes all characters.
      case TextCapitalization.characters:
        return text.toUpperCase();

      /// No change.
      case TextCapitalization.none:
        return text;
      case null:
        return text;
    }
  }

  @override
  Widget build(BuildContext context) {
    var value = widget.control.getString("value", "")!;
    if (value != _controller.text) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        _controller.text = value;
      });
    }

    bool onChange = widget.control.hasEventHandler("change");
    bool onTap = widget.control.hasEventHandler("tap");
    bool onSubmit = widget.control.hasEventHandler("submit");
    TextInputType keyboardType =
        widget.control.getTextInputType("keyboard_type", TextInputType.text)!;
    var textInputAction =
        widget.control.getTextInputAction("text_input_action");

    var focusValue = widget.control.getString("focus");
    var blurValue = widget.control.getString("blur");
    if (focusValue != null && focusValue != _lastFocusValue) {
      _lastFocusValue = focusValue;
      _focusNode.requestFocus();
    }
    if (blurValue != null && blurValue != _lastBlurValue) {
      _lastBlurValue = blurValue;
      _focusNode.unfocus();
    }

    var theme = Theme.of(context);

    _textCapitalization = parseTextCapitalization(
        widget.control.getString("capitalization"),
        theme.searchBarTheme.textCapitalization);

    Widget anchor = SearchAnchor(
        searchController: _controller,
        headerHintStyle:
            widget.control.getTextStyle("view_hint_text_style", theme),
        headerTextStyle:
            widget.control.getTextStyle("view_header_text_style", theme),
        viewSide: widget.control.getBorderSide("view_side", theme),
        viewPadding: widget.control.getPadding("view_padding"),
        viewBarPadding: widget.control.getPadding("view_bar_padding"),
        shrinkWrap: widget.control.getBool("shrink_wrap"),
        isFullScreen: widget.control.getBool("full_screen", false),
        viewBackgroundColor: widget.control.getColor("view_bgcolor", context),
        dividerColor: widget.control.getColor("divider_color", context),
        viewHintText: widget.control.getString("view_hint_text"),
        viewElevation: widget.control.getDouble("view_elevation"),
        headerHeight: widget.control.getDouble("view_header_height"),
        viewConstraints:
            widget.control.getBoxConstraints("view_size_constraints"),
        viewShape: widget.control.getShape("view_shape", theme),
        viewTrailing: widget.control.buildWidgets("view_trailing"),
        viewLeading: widget.control.buildWidget("view_leading"),
        viewOnSubmitted: onSubmit
            ? (String value) {
                _updateValue(value);
                widget.control.triggerEvent("submit", value);
              }
            : null,
        viewOnChanged: onChange
            ? (String value) {
                _updateValue(value);
                widget.control.triggerEvent("change", value);
              }
            : null,
        textCapitalization: _textCapitalization,
        keyboardType: keyboardType,
        textInputAction: textInputAction,
        builder: (BuildContext context, SearchController controller) {
          return SearchBar(
            controller: controller,
            keyboardType: keyboardType,
            textInputAction: textInputAction,
            textCapitalization: _textCapitalization,
            autoFocus: widget.control.getBool("autofocus", false)!,
            focusNode: _focusNode,
            hintText: widget.control.getString("bar_hint_text"),
            elevation: widget.control.getWidgetStateDouble("bar_elevation"),
            shape:
                widget.control.getWidgetStateOutlinedBorder("bar_shape", theme),
            padding: widget.control.getWidgetStatePadding("bar_padding"),
            constraints:
                widget.control.getBoxConstraints("bar_size_constraints"),
            textStyle:
                widget.control.getWidgetStateTextStyle("bar_text_style", theme),
            hintStyle: widget.control
                .getWidgetStateTextStyle("bar_hint_text_style", theme),
            shadowColor:
                widget.control.getWidgetStateColor("bar_shadow_color", theme),
            side: widget.control
                .getWidgetStateBorderSide("bar_border_side", theme),
            backgroundColor:
                widget.control.getWidgetStateColor("bar_bgcolor", theme),
            overlayColor:
                widget.control.getWidgetStateColor("bar_overlay_color", theme),
            scrollPadding: widget.control
                .getPadding("bar_scroll_padding", const EdgeInsets.all(20.0))!,
            leading: widget.control.buildWidget("bar_leading"),
            trailing: widget.control.buildWidgets("bar_trailing"),
            onTap: onTap ? () => widget.control.triggerEvent("tap") : null,
            onTapOutside: widget.control.hasEventHandler("tap_outside_bar")
                ? (PointerDownEvent? event) =>
                    widget.control.triggerEvent("tap_outside_bar")
                : null,
            onSubmitted: onSubmit
                ? (String value) {
                    _updateValue(value);
                    widget.control.triggerEvent("submit", value);
                  }
                : null,
            onChanged: onChange
                ? (String value) {
                    _updateValue(value);
                    widget.control.triggerEvent("change", value);
                  }
                : null,
          );
        },
        suggestionsBuilder:
            (BuildContext context, SearchController controller) {
          Widget suggestions =
              _SearchBarSuggestionsHost(control: widget.control);
          if (widget.control.hasEventHandler("tap_outside_view")) {
            suggestions = TextFieldTapRegion(
              onTapOutside: (PointerDownEvent event) =>
                  widget.control.triggerEvent("tap_outside_view"),
              child: suggestions,
            );
          }
          return [suggestions];
        });

    return LayoutControl(control: widget.control, child: anchor);
  }
}

class _SearchBarSuggestionsHost extends StatefulWidget {
  final Control control;

  const _SearchBarSuggestionsHost({required this.control});

  @override
  State<_SearchBarSuggestionsHost> createState() =>
      _SearchBarSuggestionsHostState();
}

class _SearchBarSuggestionsHostState extends State<_SearchBarSuggestionsHost> {
  late List<Control> _controls;

  @override
  void initState() {
    super.initState();
    _controls = widget.control.children("controls");
    widget.control.addListener(_handleControlChange);
  }

  @override
  void didUpdateWidget(covariant _SearchBarSuggestionsHost oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.control != widget.control) {
      oldWidget.control.removeListener(_handleControlChange);
      _controls = widget.control.children("controls");
      widget.control.addListener(_handleControlChange);
    }
  }

  @override
  void dispose() {
    widget.control.removeListener(_handleControlChange);
    super.dispose();
  }

  void _handleControlChange() {
    if (!mounted) return;

    var controls = widget.control.children("controls");

    // compare ids of current and next controls to avoid unnecessary rebuilds
    var currentIds = _controls.map((c) => c.id).toList(growable: false);
    var nextIds = controls.map((c) => c.id).toList(growable: false);
    if (listEquals(currentIds, nextIds)) {
      _controls = controls;
      return;
    }

    // ids differ, update state to trigger rebuild
    setState(() {
      _controls = controls;
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_controls.isEmpty) {
      return const SizedBox.shrink();
    }

    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: _controls
          .map(
              (child) => ControlWidget(key: ValueKey(child.id), control: child))
          .toList(growable: false),
    );
  }
}
