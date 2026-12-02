import 'package:cupertino_ui/cupertino_ui.dart';
import 'package:material_ui/material_ui.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/animations.dart';
import '../utils/colors.dart';
import '../utils/numbers.dart';
import '../widgets/control_inherited_notifier.dart';
import '../widgets/dialog_route_owner.dart';
import '../widgets/error.dart';
import 'base_controls.dart';

class CupertinoAlertDialogControl extends StatefulWidget {
  final Control control;

  const CupertinoAlertDialogControl({super.key, required this.control});

  @override
  State<CupertinoAlertDialogControl> createState() =>
      _CupertinoAlertDialogControlState();
}

class _CupertinoAlertDialogControlState
    extends State<CupertinoAlertDialogControl> with DialogRouteOwner {
  @override
  Control get dialogControl => widget.control;

  Widget _createCupertinoAlertDialog() {
    final control = widget.control;
    return ControlInheritedNotifier(
      notifier: control,
      child: Builder(builder: (context) {
        ControlInheritedNotifier.of(context);
        final routeAnimation = ModalRoute.of(context)?.animation ??
            const AlwaysStoppedAnimation(1.0);
        var insetAnimation = parseAnimation(
            control.get("inset_animation"),
            ImplicitAnimationDetails(
                duration: const Duration(milliseconds: 100),
                curve: Curves.decelerate))!;

        final dialog = CupertinoAlertDialog(
          insetAnimationCurve: insetAnimation.curve,
          insetAnimationDuration: insetAnimation.duration,
          title: control.buildTextOrWidget("title"),
          content: control.buildWidget("content"),
          actions: control.buildWidgets("actions"),
        );
        return Stack(
          fit: StackFit.expand,
          children: [
            IgnorePointer(
              child: FadeTransition(
                opacity: routeAnimation,
                child: ColoredBox(
                  color: control.getColor("barrier_color", context) ??
                      DialogTheme.of(context).barrierColor ??
                      Theme.of(context).dialogTheme.barrierColor ??
                      Colors.black54,
                ),
              ),
            ),
            SafeArea(child: BaseControl(control: control, child: dialog)),
          ],
        );
      }),
    );
  }

  @override
  Widget build(BuildContext context) {
    final control = widget.control;
    debugPrint("CupertinoAlertDialog build: ${control.id}");

    final lastOpen = control.getBool("_open", false)!;
    var open = control.getBool("open", false)!;
    var modal = control.getBool("modal", false)!;

    if (open && !lastOpen && canShowDialog) {
      if (control.get("title") == null &&
          control.get("content") == null &&
          control.children("actions").isEmpty) {
        return const ErrorControl(
            "CupertinoAlertDialog has nothing to display. Provide at minimum one of the following: title, content, actions.");
      }

      control.updateProperties({"_open": open}, python: false);

      showDialogRoute<dynamic>(
          (context, builder) => showDialog(
              barrierDismissible: !modal,
              // Render the barrier in the dialog widget so it updates live.
              barrierColor: Colors.transparent,
              useSafeArea: false,
              useRootNavigator: false,
              context: context,
              builder: builder),
          (context) => _createCupertinoAlertDialog(), (_) {
        debugPrint("Dismissing CupertinoAlertDialog(${control.id})");
        control.updateProperties({"_open": false}, python: false);
        control.updateProperties({"open": false});
        control.triggerEvent("dismiss");
      });
    } else if (!open && lastOpen) {
      control.updateProperties({"_open": false}, python: false);
      closeDialogRoute();
    }
    return const SizedBox.shrink();
  }
}
