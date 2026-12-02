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

/// Shows an iOS-style sheet by pushing a [CupertinoSheetRoute] while the
/// control's `open` property is `true`.
///
/// The route belongs to this widget's state and is removed when the state is
/// disposed. A state that mounts the control again shows a new sheet if the
/// control is still open.
class CupertinoSheetControl extends StatefulWidget {
  final Control control;

  const CupertinoSheetControl({super.key, required this.control});

  @override
  State<CupertinoSheetControl> createState() => _CupertinoSheetControlState();
}

/// A [CupertinoSheetRoute] whose top gap can be smaller than the distance an
/// upward drag stretches the sheet.
///
/// [CupertinoSheetTransition] subtracts that distance from the gap and uses the
/// result as a padding, which must not be negative. For a smaller gap, the
/// transition gets [_minTransitionTopGap] and is extended above the screen by
/// the difference, so the sheet still starts at the requested gap.
class _SheetRoute extends CupertinoSheetRoute<void> {
  /// Larger than the stretch distance, 0.008 of the screen height.
  static const _minTransitionTopGap = 0.01;

  /// The part of the transition above the screen, as a fraction of its height.
  final double _topOverflow;

  _SheetRoute({
    required super.scrollableBuilder,
    required super.enableDrag,
    required super.showDragHandle,
    required super.hasPlatformViews,
    double? topGap,
  })  : _topOverflow =
            topGap == null ? 0.0 : math.max(0.0, _minTransitionTopGap - topGap),
        super(
            topGap:
                topGap == null ? null : math.max(_minTransitionTopGap, topGap));

  /// The gap the sheet is shown with.
  double get effectiveTopGap => topGap - _topOverflow;

  @override
  Widget buildTransitions(BuildContext context, Animation<double> animation,
      Animation<double> secondaryAnimation, Widget child) {
    final transition =
        super.buildTransitions(context, animation, secondaryAnimation, child);
    if (_topOverflow == 0.0) return transition;
    return Stack(
      clipBehavior: Clip.none,
      children: [
        Positioned(
          top: -_topOverflow * MediaQuery.heightOf(context),
          left: 0,
          right: 0,
          bottom: 0,
          child: transition,
        ),
      ],
    );
  }
}

class _CupertinoSheetControlState extends State<CupertinoSheetControl> {
  /// Only the latest route for a control may report its dismissal, even when
  /// its previous route is still sliding out on another view.
  static final _latestRoute = Expando<CupertinoSheetRoute<void>>();

  // The route lives above the view's Directionality in the Navigator.
  final _pageDirection = ValueNotifier(TextDirection.ltr);

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final direction = Directionality.of(context);
    if (_pageDirection.value != direction) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _pageDirection.value = Directionality.of(context);
      });
    }
  }

  /// The `open` value this state last acted on. It is kept in the state, not on
  /// the control, so a state that mounts an open control shows its sheet.
  bool _lastOpen = false;

  /// The route of the sheet this state shows. Closing pops this route, never
  /// whatever route is on top, and only its completion resets `open` and sends `dismiss`.
  CupertinoSheetRoute<void>? _route;

  /// Builds the sheet's page from the control, rebuilding when the control changes.
  ///
  /// The page is a [Material], because the route is above the view's
  /// [Scaffold]. It pads for the on-screen keyboard and removes that inset from
  /// the content's [MediaQuery], so a scaffold in the content doesn't pad for
  /// it again. [_safeAreaPadding] gives the content the safe-area padding of
  /// the screen edges the sheet covers.
  Widget _buildSheet(BuildContext context, double topGap) {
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
        final mediaQuery = _safeAreaPadding(
            MediaQuery.of(context),
            MediaQuery.viewPaddingOf(Navigator.of(context).context).top,
            topGap);
        return Material(
          color: control.getCupertinoColor("bgcolor", context) ??
              CupertinoColors.systemBackground.resolveFrom(context),
          child: Padding(
            padding: EdgeInsets.only(bottom: mediaQuery.viewInsets.bottom),
            child: MediaQuery(
              data: mediaQuery.removeViewInsets(removeBottom: true),
              child: ValueListenableBuilder<TextDirection>(
                valueListenable: _pageDirection,
                child: content,
                builder: (context, direction, child) => Directionality(
                  textDirection: control.getBool("rtl", false)!
                      ? TextDirection.rtl
                      : direction,
                  child: child!,
                ),
              ),
            ),
          ),
        );
      }),
    );
  }

  /// Returns [data] with the safe-area padding of the edges the sheet covers.
  ///
  /// [CupertinoSheetRoute] removes the top padding, and with a drag handle
  /// replaces all padding with the handle's clearance. The left, right and
  /// bottom padding are computed the way the platform computes
  /// [MediaQueryData.padding]. The top keeps the handle's clearance and adds
  /// the part of the screen's top inset [screenTopInset], such as the status
  /// bar, that a sheet [topGap] from the top of the screen still covers.
  static MediaQueryData _safeAreaPadding(
      MediaQueryData data, double screenTopInset, double topGap) {
    final viewPadding = data.viewPadding;
    final viewInsets = data.viewInsets;
    final coveredTop =
        math.max(0.0, screenTopInset - topGap * data.size.height);
    return data.copyWith(
      padding: EdgeInsets.fromLTRB(
        math.max(0.0, viewPadding.left - viewInsets.left),
        data.padding.top + coveredTop,
        math.max(0.0, viewPadding.right - viewInsets.right),
        math.max(0.0, viewPadding.bottom - viewInsets.bottom),
      ),
    );
  }

  /// Pushes the sheet's route after the current frame.
  ///
  /// `enable_drag`, `show_drag_handle`, `top_gap` and `has_platform_views` are
  /// read here, so changes to them apply the next time the sheet opens.
  /// Scrollable controls in `content` keep their own controllers, so dragging
  /// them scrolls them instead of closing the sheet.
  void _showSheet() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      final control = widget.control;
      late final _SheetRoute route;
      route = _SheetRoute(
        scrollableBuilder: (context, scrollController) =>
            _buildSheet(context, route.effectiveTopGap),
        enableDrag: control.getBool("enable_drag", true)!,
        showDragHandle: control.getBool("show_drag_handle", false)!,
        hasPlatformViews: control.getBool("has_platform_views", false)!,
        topGap: control.getDouble("top_gap"),
      );
      _route = route;
      _latestRoute[control] = route;
      Navigator.of(context).push(route);
      route.popped.then((_) => _onRoutePopped(route, control));
      route.completed.then((_) => _onRouteCompleted(route, control));
    });
  }

  /// Marks the control closed as soon as the user pops [route], by a drag or
  /// the back gesture, while its exit transition is still running.
  ///
  /// A view change during that transition then disposes this state with the
  /// control closed, so the sheet is not shown again in the new view and the
  /// route's completion still sends `dismiss`. `open` reaches Python with that event.
  void _onRoutePopped(CupertinoSheetRoute<void> route, Control control) {
    if (!mounted || !identical(route, _latestRoute[control])) return;
    if (!control.getBool("open", false)!) return;
    _lastOpen = false;
    control.updateProperties({"open": false}, python: false);
  }

  /// Resets `open` and sends `dismiss` once [route] is popped and its exit
  /// transition finishes, unless another route replaced it, or this state was
  /// disposed and the control was opened again.
  void _onRouteCompleted(CupertinoSheetRoute<void> route, Control control) {
    if (!identical(route, _latestRoute[control])) return;
    _latestRoute[control] = null;
    if (!mounted && control.getBool("open", false)!) return;
    _route = null;
    _lastOpen = false;
    control.updateProperties({"open": false});
    control.triggerEvent("dismiss");
  }

  /// Pops [_route] after the current frame, because popping during build fails
  /// when the same frame opens another route, such as a [SnackBar]. [_route]
  /// stays set so its completion reports the dismissal.
  void _closeSheet() {
    final route = _route;
    if (route != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        closeModalRoute(route);
      });
    }
  }

  /// Removes [_route] after the current frame, without an exit transition,
  /// because it must not outlive this state. If the control is still open, the
  /// route is abandoned, so a state that mounts the control again shows a new
  /// sheet. Otherwise `dismiss` is still sent once the route is gone.
  @override
  void dispose() {
    final route = _route;
    if (route != null) {
      if (widget.control.getBool("open", false)! &&
          identical(route, _latestRoute[widget.control])) {
        _latestRoute[widget.control] = null;
      }
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (route.isActive) route.navigator!.removeRoute(route);
      });
    }
    _pageDirection.dispose();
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
