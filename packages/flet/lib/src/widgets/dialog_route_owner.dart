import 'package:flutter/widgets.dart';

import '../models/control.dart';
import '../utils/misc.dart';
import '../utils/numbers.dart';

/// Shows the route of a dialog control, such as an `AlertDialog`, while its
/// `open` property is `true`, and owns that route.
///
/// The control's `_open` property records whether its route is shown. The
/// route belongs to the state that pushed it, for the control it was shown
/// for:
///
/// * [closeDialogRoute] pops exactly that route, never whatever route is on
///   top, and [showDialogRoute] reports the dismissal once the route's exit
///   transition has finished, unless the state has shown a newer route since.
/// * When the route is released while the control is still open, the route
///   is removed and reports nothing, and `_open` is reset so the next state
///   that builds the control shows the dialog again. That happens when:
///   * the state is disposed, as when the control is hidden, removed or moved
///     to another view;
///   * the state builds a new control, as when Python re-adds the dialog with
///     the same id before Flutter builds another frame;
///   * the page that shows the control is removed, as when its view is
///     popped: the `Navigator` pops the dialog's route with the page.
mixin DialogRouteOwner<T extends StatefulWidget> on State<T> {
  /// Routes released while their control was still open.
  static final _abandoned = Expando<bool>();

  /// The dialog control this state shows.
  Control get dialogControl;

  /// The route this state shows or is closing.
  ModalRoute<dynamic>? _dialogRoute;

  /// The control [_dialogRoute] was shown for.
  Control? _routeControl;

  /// How many routes this state has shown. A route reports its dismissal only
  /// if it is the last one, so a route that is still closing when the dialog
  /// is opened again doesn't close the new one.
  int _shows = 0;

  /// Whether this state can show the dialog: not while the page that shows
  /// the control is being removed, as when its view is popped. The state that
  /// builds the control in the view below shows it instead.
  bool get canShowDialog => ModalRoute.of(context)?.isActive ?? true;

  /// Shows the dialog after the current frame.
  ///
  /// [present] shows it, such as with `showDialog`, building its content with
  /// the builder it is given. [onClosed] receives the route's result once the
  /// route has been popped and its exit transition has finished.
  void showDialogRoute<R>(
      Future<R?> Function(BuildContext context, WidgetBuilder builder) present,
      WidgetBuilder builder,
      void Function(R? result) onClosed) {
    final show = ++_shows;
    final control = dialogControl;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      final host = ModalRoute.of(context);
      ModalRoute<dynamic>? route;
      present(context, (routeContext) {
        if (route == null) {
          route = ModalRoute.of(routeContext);
          _dialogRoute = route;
          _routeControl = control;
        }
        return builder(routeContext);
      }).then((result) {
        final shown = route;
        // The route was popped with the page that shows the control. Popping
        // the route itself, as a dismissal does, leaves that page active.
        if (shown != null &&
            host != null &&
            !host.isActive &&
            _abandoned[shown] != true &&
            control.getBool("open", false)!) {
          _abandoned[shown] = true;
          control.update({"_open": false}, shouldNotify: true);
        }
        (shown?.completed ?? Future<void>.value()).then((_) {
          if (shown != null) {
            if (identical(shown, _dialogRoute)) _dialogRoute = null;
            if (_abandoned[shown] == true) return;
          }
          if (show != _shows) return;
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

  /// Removes [_dialogRoute], unless it is already closing, in which case it
  /// finishes and reports its dismissal.
  void _releaseDialogRoute() {
    final route = _dialogRoute;
    final control = _routeControl ?? dialogControl;
    _dialogRoute = null;
    _routeControl = null;
    if (route == null || !route.isActive) return;
    final open = control.getBool("open", false)!;
    if (open) _abandoned[route] = true;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (route.isActive) route.navigator?.removeRoute(route);
      // Updates the control the route was shown for, not the control the
      // backend now has under its id: a control that replaced it, such as one
      // re-added by Python, records its own route.
      if (open) control.update({"_open": false}, shouldNotify: true);
    });
  }

  @override
  void didUpdateWidget(covariant T oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (_dialogRoute != null && !identical(dialogControl, _routeControl)) {
      _releaseDialogRoute();
    }
  }

  @override
  void dispose() {
    _releaseDialogRoute();
    super.dispose();
  }
}
