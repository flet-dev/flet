import 'package:material_ui/material_ui.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/colors.dart';
import '../utils/misc.dart';
import '../utils/numbers.dart';
import 'base_controls.dart';

class FloatingToolbarControl extends StatelessWidget {
  final Control control;

  const FloatingToolbarControl({super.key, required this.control});

  @override
  Widget build(BuildContext context) {
    debugPrint("FloatingToolbar build: ${control.id}");

    final theme = Theme.of(context);
    final vibrant = control.getBool("vibrant", false)!;
    final direction = control.getAxis("direction", Axis.horizontal)!;
    final horizontal = direction == Axis.horizontal;
    final fab = control.buildWidget("floating_action_button");
    final colors = vibrant
        // Standard icon buttons take their color from `onSurfaceVariant`.
        ? theme.colorScheme
            .copyWith(onSurfaceVariant: theme.colorScheme.onPrimaryContainer)
        : theme.colorScheme;
    final fabTheme = theme.floatingActionButtonTheme;

    final toolbar = Material(
      color: control.getColor("bgcolor", context,
          vibrant ? colors.primaryContainer : colors.surfaceContainer)!,
      shape: const StadiumBorder(),
      elevation: control.getDouble("elevation", fab != null ? 1 : 0)!,
      textStyle:
          theme.textTheme.labelLarge?.copyWith(color: colors.onSurfaceVariant),
      child: ConstrainedBox(
        constraints: horizontal
            ? const BoxConstraints(minHeight: 64)
            : const BoxConstraints(minWidth: 64),
        child: Padding(
          padding: const EdgeInsets.all(8),
          child: Flex(
            direction: direction,
            mainAxisSize: MainAxisSize.min,
            spacing: 4,
            children: control.buildWidgets("controls"),
          ),
        ),
      ),
    );

    return LayoutControl(
      control: control,
      child: Theme(
        data: theme.copyWith(
          colorScheme: colors,
          floatingActionButtonTheme: fabTheme.copyWith(
            backgroundColor: fabTheme.backgroundColor ??
                (vibrant
                    ? colors.tertiaryContainer
                    : colors.secondaryContainer),
            foregroundColor: fabTheme.foregroundColor ??
                (vibrant
                    ? colors.onTertiaryContainer
                    : colors.onSecondaryContainer),
            elevation: fabTheme.elevation ?? 1,
          ),
        ),
        child: Flex(
          direction: direction,
          mainAxisSize: MainAxisSize.min,
          children: [
            _Collapsible(
              expanded: control.getBool("expanded", true)!,
              direction: direction,
              child: Padding(
                padding: EdgeInsetsDirectional.only(
                    end: fab != null && horizontal ? 8 : 0,
                    bottom: fab != null && !horizontal ? 8 : 0),
                child: toolbar,
              ),
            ),
            if (fab != null) fab,
          ],
        ),
      ),
    );
  }
}

/// Shrinks [child] to nothing along [direction] when it isn't [expanded].
class _Collapsible extends StatefulWidget {
  final bool expanded;
  final Axis direction;
  final Widget child;

  const _Collapsible(
      {required this.expanded, required this.direction, required this.child});

  @override
  State<_Collapsible> createState() => _CollapsibleState();
}

class _CollapsibleState extends State<_Collapsible>
    with SingleTickerProviderStateMixin {
  late final _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 300),
      value: widget.expanded ? 1 : 0);
  late final _size =
      CurvedAnimation(parent: _controller, curve: Easing.emphasizedDecelerate);

  @override
  void didUpdateWidget(_Collapsible oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.expanded != oldWidget.expanded) {
      widget.expanded ? _controller.forward() : _controller.reverse();
    }
  }

  @override
  void dispose() {
    _size.dispose();
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final horizontal = widget.direction == Axis.horizontal;
    return ExcludeFocus(
      excluding: !widget.expanded,
      child: ExcludeSemantics(
        excluding: !widget.expanded,
        child: AnimatedBuilder(
          animation: _size,
          builder: (context, child) => ClipRect(
            // At full size, clipping would cut the shadow.
            clipBehavior: _size.value == 1 ? Clip.none : Clip.hardEdge,
            child: Align(
              alignment: AlignmentDirectional.bottomEnd,
              widthFactor: horizontal ? _size.value : 1,
              heightFactor: horizontal ? 1 : _size.value,
              child: child,
            ),
          ),
          child: widget.child,
        ),
      ),
    );
  }
}
