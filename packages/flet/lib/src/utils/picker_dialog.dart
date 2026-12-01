import 'package:material_ui/material_ui.dart';

import '../models/control.dart';
import 'misc.dart';
import 'numbers.dart';

/// One showing of a picker's dialog.
class _PickerOpening {
  ModalRoute? route;
}

/// The latest opening of each picker, by control.
final Expando<_PickerOpening> _openings = Expando();

/// Shows the dialog of a picker [control] when its `open` becomes `true`, and
/// closes it when Python sets `open` to `false`.
///
/// [show] shows the dialog with the builder it's given, which builds
/// [buildDialog]. [onClosed] runs once the dialog's route has finished closing,
/// with the value the user picked or `null`. It doesn't run for an opening a
/// newer one replaced, so a picker Python closes and reopens while its previous
/// dialog is still closing keeps the new dialog open.
void updatePickerDialog<T>(
  Control control, {
  required Future<T?> Function(WidgetBuilder builder) show,
  required Widget Function() buildDialog,
  required void Function(T? result) onClosed,
}) {
  final open = control.getBool("open", false)!;
  final lastOpen = control.getBool("_open", false)!;

  if (open && !lastOpen) {
    control.updateProperties({"_open": true}, python: false);
    final opening = _PickerOpening();
    _openings[control] = opening;

    WidgetsBinding.instance.addPostFrameCallback((_) {
      // Python may have closed the picker before this frame.
      if (!identical(_openings[control], opening)) return;
      if (!control.getBool("open", false)!) {
        _openings[control] = null;
        return;
      }
      show((context) {
        opening.route ??= ModalRoute.of(context);
        return buildDialog();
      }).then((result) {
        (opening.route?.completed ?? Future.value()).then((_) {
          if (!identical(_openings[control], opening)) return;
          _openings[control] = null;
          onClosed(result);
        });
      });
    });
  } else if (!open && lastOpen) {
    control.updateProperties({"_open": false}, python: false);
    final route = _openings[control]?.route;
    if (route != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        closeModalRoute(route);
      });
    }
  }
}
