import 'package:cupertino_ui/cupertino_ui.dart';
import 'package:material_ui/material_ui.dart';

import '../controls/control_widget.dart';
import '../models/control.dart';
import '../utils/colors.dart';
import '../utils/edge_insets.dart';
import '../utils/misc.dart';
import '../utils/numbers.dart';
import '../widgets/control_inherited_notifier.dart';
import '../widgets/error.dart';

class _SheetBackground extends BoxDecoration {
  const _SheetBackground({super.color});

  // Without a sheet, let taps outside the content reach the modal barrier.
  @override
  bool hitTest(Size size, Offset position, {TextDirection? textDirection}) =>
      color != null;
}

class CupertinoBottomSheetControl extends StatefulWidget {
  final Control control;

  const CupertinoBottomSheetControl({
    super.key,
    required this.control,
  });

  @override
  State<CupertinoBottomSheetControl> createState() =>
      _CupertinoBottomSheetControlState();
}

class _CupertinoBottomSheetControlState
    extends State<CupertinoBottomSheetControl> {
  // The modal route this control pushed, tracked so the close path can pop
  // exactly this route (never whatever happens to be topmost) after the frame.
  ModalRoute? _popupRoute;

  /// Builds the popup's content from [control], rebuilding when it changes.
  ///
  /// `content` is shown as it is, like any widget passed to
  /// [showCupertinoModalPopup], so a control with its own surface, such as a
  /// `CupertinoActionSheet`, keeps its look. When `height`, `padding` or
  /// `bgcolor` is set, the content is placed on a sheet: a box of that height
  /// and padding with a background (`CupertinoColors.systemBackground` by
  /// default), kept above the on-screen keyboard and inside the bottom safe
  /// area. A picker, which fills the height it is given, needs that box.
  ///
  /// The widget tree is the same with and without a sheet, so changing these
  /// properties while the popup is open keeps the content's state, such as a
  /// focused text field. The [Material] that Material controls draw their ink
  /// on sits above the background, so the background doesn't hide it.
  static Widget _buildPopup(Control control) {
    return ControlInheritedNotifier(
      notifier: control,
      child: Builder(builder: (context) {
        ControlInheritedNotifier.of(context);
        final content = control.child("content");
        if (content == null) {
          return const ErrorControl("CupertinoBottomSheet.content is empty.");
        }

        final height = control.getDouble("height");
        final padding = control.getPadding("padding");
        final bgcolor = control.getColor("bgcolor", context);
        final onSheet = height != null || padding != null || bgcolor != null;

        return Padding(
          padding: EdgeInsets.only(
              bottom: onSheet ? MediaQuery.viewInsetsOf(context).bottom : 0),
          child: DecoratedBox(
            decoration: _SheetBackground(
                color: onSheet
                    ? CupertinoDynamicColor.resolve(
                        bgcolor ?? CupertinoColors.systemBackground, context)
                    : null),
            child: SizedBox(
              height: height,
              child: Padding(
                padding: padding ?? EdgeInsets.zero,
                child: SafeArea(
                  top: false,
                  left: onSheet,
                  right: onSheet,
                  bottom: onSheet,
                  child: Material(
                    type: MaterialType.transparency,
                    child: ControlWidget(control: content),
                  ),
                ),
              ),
            ),
          ),
        );
      }),
    );
  }

  @override
  Widget build(BuildContext context) {
    final control = widget.control;
    debugPrint("CupertinoBottomSheet build: ${control.id}");

    bool lastOpen = control.getBool("_open", false)!;

    var open = control.getBool("open", false)!;

    if (open && (open != lastOpen)) {
      if (control.child("content") == null) {
        return const ErrorControl("CupertinoBottomSheet.content is empty.");
      }

      control.updateProperties({"_open": open}, python: false);

      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!context.mounted) return;
        final themes = InheritedTheme.capture(
            from: context, to: Navigator.of(context).context);
        showCupertinoModalPopup(
            barrierDismissible: !control.getBool("modal", false)!,
            useRootNavigator: false,
            context: context,
            builder: (context) {
              _popupRoute = ModalRoute.of(context);
              return themes.wrap(_buildPopup(control));
            }).then((value) {
          (_popupRoute?.completed ?? Future.value()).then((_) {
            _popupRoute = null;
            control.updateProperties({"_open": false}, python: false);
            control.updateProperties({"open": false});
            control.triggerEvent("dismiss");
          });
        });
      });
    } else if (open != lastOpen && lastOpen) {
      // Mark closed now so this branch doesn't re-fire, then close after the
      // frame. Popping during build throws "setState() called during build"
      // when the same frame also opens another route/overlay (e.g. a SnackBar).
      control.updateProperties({"_open": open}, python: false);
      final route = _popupRoute;
      _popupRoute = null;
      if (route != null) {
        WidgetsBinding.instance.addPostFrameCallback((_) {
          closeModalRoute(route);
        });
      }
    }

    return const SizedBox.shrink();
  }
}
