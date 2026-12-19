import 'package:flutter/widgets.dart';

import '../flet_backend.dart';
import '../models/control.dart';
import '../utils/keys.dart';
import '../widgets/control_inherited_notifier.dart';
import '../widgets/error.dart';

/// Builds the Flutter [Widget] for a [Control].
///
/// Responsibilities:
/// - Resolves a stable Flutter [Key] from the control's `key` property (including
///   registering a scroll [GlobalKey] with the backend).
/// - Delegates widget creation to registered extensions.
/// - Builds the result in this control's standard "control context":
///   [ControlInheritedNotifier] (reactivity) and per-control theme overrides.
/// Identifies a child [ControlWidget] among its siblings by control id.
///
/// Its own type, so it never equals a user's `key` (a `ValueKey<int>` with the
/// same number), which Flet applies to the widget the control builds.
class ControlIdKey extends ValueKey<int> {
  const ControlIdKey(super.value);
}

class ControlWidget extends StatelessWidget {
  final Control control;

  const ControlWidget({super.key, required this.control});

  @override
  Widget build(BuildContext context) {
    ControlKey? controlKey = control.getKey("key");
    Key? key;
    if (controlKey is ControlScrollKey) {
      // A scroll key needs to be a GlobalKey so the backend can access state.
      key = GlobalKey();
      FletBackend.of(context).globalKeys[controlKey.toString()] =
          key as GlobalKey;
    } else if (controlKey != null) {
      key = valueKeyFromValue(controlKey.value);
    }

    return control.buildInControlContext((context) {
      for (var extension in FletBackend.of(context).extensions) {
        final widget = extension.createWidget(key, control);
        if (widget != null) return widget;
      }
      return ErrorControl("Unknown control: ${control.type}",
          description: "This Flet client doesn't include it. A control from a "
              "third-party extension needs a client built with that "
              "extension: run 'flet build <platform>' or 'flet debug' (on "
              "desktop, 'flet run' then uses the client in "
              "build/<platform>).\n\nExtension authors: check that the "
              "control's name matches in Python and Dart.",
          url:
              "https://flet.dev/docs/extend/user-extensions#run-the-example-app");
    });
  }
}
