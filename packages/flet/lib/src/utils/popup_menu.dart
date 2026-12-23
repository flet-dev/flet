import 'package:material_ui/material_ui.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import 'edge_insets.dart';
import 'keys.dart';
import 'mouse.dart';
import 'numbers.dart';
import 'text.dart';

/// Builds a list of [PopupMenuEntry] widgets from a collection of Flet controls.
///
/// Only controls with type `PopupMenuItem` are converted. Controls without any
/// visible content are treated as menu dividers.
List<PopupMenuEntry<String>> buildPopupMenuEntries(
    Iterable<Control> items, BuildContext context) {
  return items.where((item) => item.type == "PopupMenuItem").map((item) {
    final controlKey = item.getKey("key");
    return _PopupMenuItemControl(
        key: controlKey is ControlValueKey
            ? valueKeyFromValue(controlKey.value)
            : null,
        control: item);
  }).toList();
}

/// A popup menu entry that rebuilds from its [control] whenever it changes.
///
/// A popup menu builds its entries once, when it opens, and its route is not
/// rebuilt with the menu's owner, so each entry listens to its own control to
/// show property changes made while the menu is open, for example by an
/// `on_open` handler.
///
/// A checked item is keyed by its `checked` value, with a [_CheckedKey],
/// because [CheckedPopupMenuItem] reads `checked` into its check mark only
/// when its state is created. When the item had the keyboard focus, the item
/// built for the new value gets it back.
class _PopupMenuItemControl extends PopupMenuEntry<String> {
  final Control control;

  const _PopupMenuItemControl({super.key, required this.control});

  @override
  double get height =>
      control.get("content") == null && control.get("icon") == null
          ? 16.0
          : control.getDouble("height", 48.0)!;

  @override
  bool represents(String? value) => value == control.id.toString();

  @override
  State<_PopupMenuItemControl> createState() => _PopupMenuItemControlState();
}

/// The key of a [CheckedPopupMenuItem]: its `checked` value.
///
/// Its own type, so it never equals a `ValueKey<bool>` that an app gives a
/// control as its `key`.
class _CheckedKey extends ValueKey<bool> {
  const _CheckedKey(super.value);
}

/// Builds the entry from its control, again each time the control changes.
class _PopupMenuItemControlState extends State<_PopupMenuItemControl> {
  /// A node around the entry, which has the focus while the entry does.
  final FocusNode _focusNode =
      FocusNode(canRequestFocus: false, skipTraversal: true);

  /// The `checked` value the entry was last built with.
  bool? _checked;

  @override
  void dispose() {
    _focusNode.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
      listenable: widget.control,
      builder: (context, _) =>
          Focus(focusNode: _focusNode, child: _buildEntry(context)));

  /// Gives the focus to the item built for a new `checked` value if the
  /// replaced item had it, including when the entry changes between a
  /// [PopupMenuItem] and a [CheckedPopupMenuItem].
  ///
  /// It looks only at the direct children of [_focusNode], the nodes of the
  /// item itself: its [FocusNode.descendants] list the nodes of controls in
  /// the item's content, such as a button, before the item's own node.
  void _keepFocus(bool? checked) {
    if (checked != _checked && _focusNode.hasFocus) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!mounted) return;
        _focusNode.children
            .where((node) => node.canRequestFocus && !node.skipTraversal)
            .firstOrNull
            ?.requestFocus();
      });
    }
    _checked = checked;
  }

  /// Returns a [PopupMenuItem], a [CheckedPopupMenuItem] when the control has
  /// a `checked` value, or a [PopupMenuDivider] when it has no visible content
  /// or icon.
  Widget _buildEntry(BuildContext context) {
    final item = widget.control;
    var checked = item.getBool("checked");
    _keepFocus(checked);
    var height = item.getDouble("height", 48.0)!;
    var padding = item.getPadding("padding");
    var itemContent = item.buildTextOrWidget("content");
    var itemIcon = item.buildIconOrWidget("icon");
    var mouseCursor = item.getMouseCursor("mouse_cursor");
    var labelTextStyle =
        item.getWidgetStateTextStyle("label_text_style", Theme.of(context));

    Widget? child;
    if (itemContent != null && itemIcon == null) {
      child = itemContent;
    } else if (itemContent == null && itemIcon != null) {
      child = itemIcon;
    } else if (itemContent != null && itemIcon != null) {
      child = Row(children: [
        itemIcon,
        const SizedBox(width: 8),
        itemContent,
      ]);
    }

    if (child == null) {
      return const PopupMenuDivider();
    }

    return checked != null
        ? CheckedPopupMenuItem<String>(
            key: _CheckedKey(checked),
            value: item.id.toString(),
            checked: checked,
            height: height,
            padding: padding,
            enabled: !item.disabled,
            mouseCursor: mouseCursor,
            labelTextStyle: labelTextStyle,
            onTap: () => item.triggerEvent("click", !checked),
            child: child,
          )
        : PopupMenuItem<String>(
            value: item.id.toString(),
            height: height,
            padding: padding,
            labelTextStyle: labelTextStyle,
            enabled: !item.disabled,
            mouseCursor: mouseCursor,
            onTap: () => item.triggerEvent("click"),
            child: child,
          );
  }
}
