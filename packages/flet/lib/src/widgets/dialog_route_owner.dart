import 'package:flutter/widgets.dart';

import '../models/control.dart';
import '../utils/misc.dart';
import '../utils/numbers.dart';

/// Shows the route of a dialog control, such as an `AlertDialog`, while its
/// `open` property is `true`, and owns that route.
///
/// The control's `_open` property records whether its route is shown. The
/// route belongs to the state that pushed it:
///
/// * [closeDialogRoute] pops exactly that route, never whatever route is on
///   top, and [showDialogRoute] reports the dismissal once the route's exit
///   transition has finished.
/// * When the state is disposed, as when the control is hidden, removed or
///   moved to another view, the route is removed with it. If the control is
///   still open, the removed route reports nothing, and `_open` is reset so
///   the next state that builds the control shows the dialog again.
mixin DialogRouteOwner<T extends StatefulWidget> on State<T> {
  /// Routes removed with their state while the control was still open.
  static final _abandoned = Expando<bool>();

  /// The dialog control this state shows.
  Control get dialogControl;

  /// The route this state shows or is closing.
  ModalRoute<dynamic>? _dialogRoute;

  /// Shows the dialog after the current frame.
  ///
  /// [present] shows it, such as with `showDialog`, building its content with
  /// the builder it is given. [onClosed] receives the route's result once the
  /// route has been popped and its exit transition has finished.
  void showDialogRoute<R>(
      Future<R?> Function(BuildContext context, WidgetBuilder builder) present,
      WidgetBuilder builder,
      void Function(R? result) onClosed) {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      ModalRoute<dynamic>? route;
      present(context, (routeContext) {
        if (route == null) {
          route = ModalRoute.of(routeContext);
          _dialogRoute = route;
        }
        return builder(routeContext);
      }).then((result) {
        final shown = route;
        (shown?.completed ?? Future<void>.value()).then((_) {
          if (shown != null) {
            if (identical(shown, _dialogRoute)) _dialogRoute = null;
            if (_abandoned[shown] == true) return;
          }
          onClosed(result);
        });
      });
    });
  }

  /// Closes the dialog's route after the current frame, because popping
  /// during build fails when the same frame opens another route, such as a `SnackBar`.
  void closeDialogRoute() {
    final route = _dialogRoute;
    if (route != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        closeModalRoute(route);
      });
    }
  }

  @override
  void dispose() {
    final route = _dialogRoute;
    if (route != null && route.isActive) {
      final control = dialogControl;
      final open = control.getBool("open", false)!;
      if (open) _abandoned[route] = true;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (route.isActive) route.navigator?.removeRoute(route);
        // Updates this state's control itself, not the control the backend
        // now has under its id: a control that replaced it, such as one
        // re-added by Python, records its own route.
        if (open) control.update({"_open": false}, shouldNotify: true);
      });
    }
    super.dispose();
  }
}
