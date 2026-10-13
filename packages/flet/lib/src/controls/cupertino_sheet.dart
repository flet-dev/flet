import 'dart:math' as math;

import 'package:cupertino_ui/cupertino_ui.dart';
import 'package:material_ui/material_ui.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/colors.dart';
import '../utils/misc.dart';
import '../utils/numbers.dart';
import '../widgets/control_inherited_notifier.dart';
import '../widgets/error.dart';

/// Shows an iOS-style sheet by pushing a [CupertinoSheetRoute] onto the
/// nearest [Navigator] while the control's `open` property is `true`.
///
/// The route belongs to this widget's state. When the state is disposed, for
/// example because the control was removed, hidden or moved to another view,
/// the route is removed with it, and a state that mounts the control again
/// shows a new sheet if the control is still open.
class CupertinoSheetControl extends StatefulWidget {
  final Control control;

  const CupertinoSheetControl({super.key, required this.control});

  @override
  State<CupertinoSheetControl> createState() => _CupertinoSheetControlState();
}

class _CupertinoSheetControlState extends State<CupertinoSheetControl> {
  /// The `open` value this state last acted on.
  ///
  /// It is kept in the state rather than on the control, so that a state that
  /// mounts an open control after the state that showed its sheet was
  /// disposed shows the sheet again.
  bool _lastOpen = false;

  /// The route of the sheet this state shows or is closing, tracked so that
  /// closing the sheet pops exactly this route, never whatever route happens
  /// to be on top.
  ///
  /// Only this route's completion resets `open` and sends the `dismiss` event.
  /// A route that was replaced by reopening the sheet during its exit
  /// transition, or abandoned when this state was disposed while the control
  /// was still open, completes without either, so it cannot report the sheet
  /// that is open now as dismissed. So does this route if it completes after
  /// this state was disposed and the control has been opened again, because a
  /// state that mounted the control since may show a new sheet for it.
  CupertinoSheetRoute<void>? _route;

  /// Builds the sheet's page.
  ///
  /// It reads [widget]'s control each time the route builds, and rebuilds when
  /// that control changes, so `content` and `bgcolor` stay live while the
  /// sheet is shown. Once this state is disposed it builds nothing, so a route
  /// that is still running its exit transition does not build from it.
  ///
  /// The page is a [Material], because the route is not below the view's
  /// [Scaffold] and Material controls in `content` need a [Material] ancestor.
  /// It is padded by the bottom view inset so that the on-screen keyboard
  /// does not cover the content. That inset is then removed from the content's
  /// [MediaQuery], as [CupertinoPageScaffold] and [Scaffold] do, so that a
  /// scaffold inside the content, such as a `Pagelet`, does not pad for the
  /// keyboard a second time.
  ///
  /// When [showDragHandle] is `true`, [CupertinoSheetRoute] replaces the
  /// content's [MediaQueryData.padding] with a top padding that clears the
  /// handle, which would make a [SafeArea] in the content ignore the home
  /// indicator and side notches. The content gets that padding back from
  /// [_restoreSafeAreaPadding].
  Widget _buildSheet(BuildContext context, bool showDragHandle) {
    if (!mounted) return const SizedBox.shrink();
    final control = widget.control;
    return ControlInheritedNotifier(
      notifier: control,
      child: Builder(builder: (context) {
        if (!mounted) return const SizedBox.shrink();
        ControlInheritedNotifier.of(context);
        final content = control.buildWidget("content");
        if (content == null) {
          return const ErrorControl("CupertinoSheet.content must be visible");
        }
        var mediaQuery = MediaQuery.of(context);
        if (showDragHandle) {
          mediaQuery = _restoreSafeAreaPadding(mediaQuery);
        }
        return Material(
          color: control.getColor("bgcolor", context,
              CupertinoColors.systemBackground.resolveFrom(context)),
          child: Padding(
            padding: EdgeInsets.only(bottom: mediaQuery.viewInsets.bottom),
            child: MediaQuery(
              data: mediaQuery.removeViewInsets(removeBottom: true),
              child: content,
            ),
          ),
        );
      }),
    );
  }

  /// Returns [data] with the left, right and bottom padding that
  /// [CupertinoSheetRoute] drops when it shows a drag handle.
  ///
  /// They are computed from [MediaQueryData.viewPadding] and
  /// [MediaQueryData.viewInsets], the way the platform computes
  /// [MediaQueryData.padding]. The top padding, which clears the handle, is
  /// kept.
  static MediaQueryData _restoreSafeAreaPadding(MediaQueryData data) {
    final viewPadding = data.viewPadding;
    final viewInsets = data.viewInsets;
    return data.copyWith(
      padding: EdgeInsets.fromLTRB(
        math.max(0.0, viewPadding.left - viewInsets.left),
        data.padding.top,
        math.max(0.0, viewPadding.right - viewInsets.right),
        math.max(0.0, viewPadding.bottom - viewInsets.bottom),
      ),
    );
  }

  /// Pushes the sheet's route after the current frame and makes it [_route].
  ///
  /// `enable_drag`, `show_drag_handle`, `top_gap` and `has_platform_views` are
  /// read here, so changes to them apply the next time the sheet opens.
  ///
  /// The route's scroll controller is not given to scrollable controls in
  /// `content`, which keep their own controllers, so dragging them down
  /// scrolls them rather than closing the sheet.
  void _showSheet() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      final control = widget.control;
      final showDragHandle = control.getBool("show_drag_handle", false)!;
      final route = CupertinoSheetRoute<void>(
        scrollableBuilder: (context, scrollController) =>
            _buildSheet(context, showDragHandle),
        enableDrag: control.getBool("enable_drag", true)!,
        showDragHandle: showDragHandle,
        hasPlatformViews: control.getBool("has_platform_views", false)!,
        topGap: control.getDouble("top_gap"),
      );
      _route = route;
      Navigator.of(context).push(route);
      route.completed.then((_) => _onRouteCompleted(route, control));
    });
  }

  /// Resets `open` and sends the `dismiss` event once [route] has been popped,
  /// by a drag, the back gesture or [_closeSheet], and its exit transition has
  /// finished, unless it is no longer [_route].
  ///
  /// Once this state is disposed, a state that mounted the control since may
  /// show a new sheet for it, so [route] then reports its dismissal only while
  /// the control is closed.
  void _onRouteCompleted(CupertinoSheetRoute<void> route, Control control) {
    if (!identical(route, _route)) return;
    if (!mounted && control.getBool("open", false)!) return;
    _route = null;
    _lastOpen = false;
    control.updateProperties({"open": false});
    control.triggerEvent("dismiss");
  }

  /// Closes [_route] after the current frame.
  ///
  /// Popping during build throws "setState() called during build" when the
  /// same frame also opens another route or overlay, such as a [SnackBar].
  ///
  /// [_route] is kept until it completes, so that its completion reports the
  /// dismissal.
  void _closeSheet() {
    final route = _route;
    if (route != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        closeModalRoute(route);
      });
    }
  }

  /// Removes [_route] after the current frame, without an exit transition,
  /// because it must not outlive this state.
  ///
  /// It is removed after the frame because a route cannot be removed while
  /// the widget tree is locked. A route that is already running its exit
  /// transition finishes it.
  ///
  /// If the control is still open, the route is abandoned: its completion
  /// neither resets `open` nor sends `dismiss`, and a state that mounts the
  /// control again shows the sheet again. If the control was closed, `dismiss`
  /// is still sent once the route is gone, because a sheet shown with
  /// `page.show_dialog()` only leaves the page on that event, unless the
  /// control has been opened again by then.
  @override
  void dispose() {
    final route = _route;
    if (route != null) {
      if (widget.control.getBool("open", false)!) {
        _route = null;
      }
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (route.isActive) route.navigator!.removeRoute(route);
      });
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final control = widget.control;
    debugPrint("CupertinoSheet build: ${control.id}");

    final open = control.getBool("open", false)!;

    if (open && !_lastOpen) {
      _lastOpen = true;
      _showSheet();
    } else if (!open && _lastOpen) {
      _lastOpen = false;
      _closeSheet();
    }

    return const SizedBox.shrink();
  }
}
