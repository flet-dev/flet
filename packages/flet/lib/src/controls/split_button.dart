import 'package:material_ui/material_ui.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/expressive.dart';
import '../utils/popup_menu.dart';
import '../widgets/error.dart';
import 'base_controls.dart';

class SplitButtonControl extends StatefulWidget {
  final Control control;

  const SplitButtonControl({super.key, required this.control});

  @override
  State<SplitButtonControl> createState() => _SplitButtonControlState();
}

class _SplitButtonControlState extends State<SplitButtonControl> {
  final _rowKey = GlobalKey();
  bool _open = false;

  /// Shows the menu below the button until an item is chosen or it's dismissed.
  Future<void> _openMenu(BuildContext context) async {
    final entries =
        buildPopupMenuEntries(widget.control.children("items"), context);
    if (entries.isEmpty) return;

    final row = _rowKey.currentContext!.findRenderObject()! as RenderBox;
    final overlay =
        Navigator.of(context).overlay!.context.findRenderObject()! as RenderBox;
    final area = Rect.fromPoints(
        row.localToGlobal(row.size.bottomLeft(Offset.zero), ancestor: overlay),
        row.localToGlobal(row.size.bottomRight(Offset.zero),
            ancestor: overlay));

    setState(() => _open = true);
    widget.control.triggerEvent("open");
    await showMenu<String>(
        context: context,
        position: RelativeRect.fromRect(
            area.translate(0, 4), Offset.zero & overlay.size),
        items: entries);
    if (!mounted) return;
    setState(() => _open = false);
    widget.control.triggerEvent("close");
  }

  /// The shape of one part, whose corners next to the other part are small.
  WidgetStateProperty<OutlinedBorder> _shape(ButtonSizeVariant size,
      {required bool leading}) {
    final outer = Radius.circular(size.height / 2);
    return WidgetStateProperty.resolveWith((states) {
      final inner = !leading && _open
          ? outer
          : Radius.circular(states.contains(WidgetState.pressed) ||
                  states.contains(WidgetState.hovered)
              ? size.splitPressedRadius
              : size.splitInnerRadius);
      return RoundedRectangleBorder(
          borderRadius: BorderRadiusDirectional.horizontal(
              start: leading ? outer : inner, end: leading ? inner : outer));
    });
  }

  @override
  Widget build(BuildContext context) {
    debugPrint("SplitButton build: ${widget.control.id}");

    final control = widget.control;
    final icon = control.buildIconOrWidget("icon");
    final content = control.buildTextOrWidget("content");
    if (icon == null && content == null) {
      return const ErrorControl(
          "SplitButton must have either icon or a visible content specified.");
    }

    final size = control.getButtonSizeVariant("size");
    final variant = control.getExpressiveButtonVariant(
        "variant", ExpressiveButtonVariant.filled);
    final minimumSize = WidgetStatePropertyAll(Size(48, size.height));

    return LayoutControl(
      control: control,
      child: Theme(
        data: withStyleVariant(
            Theme.of(context), StyleVariant.material3Expressive),
        child: Row(
          key: _rowKey,
          mainAxisSize: MainAxisSize.min,
          spacing: 2,
          children: [
            Flexible(
              child: buildExpressiveButton(
                variant: variant,
                onPressed: control.disabled
                    ? null
                    : () => control.triggerEvent("click"),
                icon: icon,
                label: content,
                style: ButtonStyle(
                  sizeVariant: size,
                  minimumSize: minimumSize,
                  padding: WidgetStatePropertyAll(size.splitLeadingPadding),
                  shape: _shape(size, leading: true),
                ),
              ),
            ),
            MergeSemantics(
                child: Semantics(
              label: MaterialLocalizations.of(context).showMenuTooltip,
              expanded: _open,
              child: buildExpressiveButton(
                variant: variant,
                onPressed: control.disabled || control.children("items").isEmpty
                    ? null
                    : () => _openMenu(context),
                icon: AnimatedRotation(
                  turns: _open ? 0.5 : 0,
                  duration: kThemeAnimationDuration,
                  curve: Easing.standard,
                  child: const Icon(Icons.keyboard_arrow_down),
                ),
                style: ButtonStyle(
                  sizeVariant: size,
                  minimumSize: minimumSize,
                  iconSize: WidgetStatePropertyAll(size.splitTrailingIconSize),
                  padding: WidgetStatePropertyAll(EdgeInsets.symmetric(
                      horizontal: size.splitTrailingPadding)),
                  shape: _shape(size, leading: false),
                ),
              ),
            )),
          ],
        ),
      ),
    );
  }
}
