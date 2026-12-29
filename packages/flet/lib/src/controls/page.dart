import 'dart:async';
import 'dart:ui' as ui;
import 'dart:ui';

import 'package:collection/collection.dart';
import 'package:cupertino_ui/cupertino_ui.dart';
import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../extensions/control.dart';
import '../flet_backend.dart';
import '../models/control.dart';
import '../models/keyboard_event.dart';
import '../models/multi_view.dart';
import '../models/page_design.dart';
import '../routing/deep_linking_bootstrap.dart';
import '../routing/route_information_provider.dart';
import '../routing/route_parser.dart';
import '../routing/route_state.dart';
import '../routing/router_delegate.dart';
import '../services/embedded_window.dart';
import '../services/service_binding.dart';
import '../services/service_registry.dart';
import '../utils/animations.dart';
import '../utils/app_driver.dart';
import '../utils/device_info.dart';
import '../utils/locale.dart';
import '../utils/log_value.dart';
import '../utils/numbers.dart';
import '../utils/package_info.dart';
import '../utils/platform.dart';
import '../utils/platform_utils_web.dart'
    if (dart.library.io) "../utils/platform_utils_non_web.dart";
import '../utils/session_store_web.dart'
    if (dart.library.io) "../utils/session_store_non_web.dart";
import '../utils/theme.dart';
import '../utils/time.dart';
import '../utils/user_fonts.dart';
import '../widgets/animated_transition_page.dart';
import '../widgets/boot_screen.dart';
import '../widgets/page_context.dart';
import '../widgets/embedded_app_scope.dart';
import '../widgets/page_media.dart';
import 'control_widget.dart';

class PageControl extends StatefulWidget {
  final Control control;

  PageControl({Key? key, required this.control})
      : super(key: key ?? ValueKey("control_${control.id}"));

  @override
  State<PageControl> createState() => _PageControlState();
}

class _PageControlState extends State<PageControl> with WidgetsBindingObserver {
  final _navigatorKey = GlobalKey<NavigatorState>();
  final _rootKey = GlobalKey();
  late final RouteState _routeState;
  late final SimpleRouterDelegate _routerDelegate;
  late final RouteParser _routeParser;
  late final RouteInformationProvider _routeInformationProvider;
  late final AppLifecycleListener _appLifecycleListener;
  ServiceRegistry? _services;
  String? _servicesUid;
  Control? _servicesControl;
  ServiceBinding? _windowService;
  Control? _windowControl;
  bool? _prevOnKeyboardEvent;
  bool _keyboardHandlerSubscribed = false;
  List<Locale>? _locales;
  String? _prevViewRoutes;
  // Views popped here (the app bar's Back, the system back, a swipe) that the
  // app hasn't removed yet, by control id rather than route: two views on the
  // stack may share a route, and popping one must not hide the other.
  final Set<int> _pendingPoppedViewIds = <int>{};
  final Set<int> _sentViewPopEventsForIds = <int>{};
  // The view behind each Navigator page of the last build.
  final Map<LocalKey, Control> _viewsByPageKey = <LocalKey, Control>{};

  final Map<int, MultiView> _multiViews = <int, MultiView>{};
  bool _registeredFromMultiViews = false;

  // True when this page is a nested/embedded app (hosted inside another Flet
  // app via FletApp, so its backend has a controlId). Embedded pages chain
  // their system back handling to the host through [_childBackButtonDispatcher].
  bool _isEmbedded = false;
  EmbeddedAppScope? _embeddedScope;
  String? _reportedTitle;
  EmbeddedWindowService? _embeddedWindow;
  FocusNode? _embeddedFocus;

  // For an embedded page, a child of the host Router's back button dispatcher.
  // Without it, MaterialApp.router/CupertinoApp.router would install their own
  // RootBackButtonDispatcher, and a system/edge-swipe back that the embedded
  // app can't handle (e.g. it has a single view) would call SystemNavigator.pop()
  // and exit the whole host app instead of propagating to the host, which would
  // pop the view embedding this app.
  ChildBackButtonDispatcher? _childBackButtonDispatcher;

  @override
  void initState() {
    debugPrint("Page.initState: ${widget.control.id}");
    super.initState();

    WidgetsBinding.instance.addObserver(this);
    widget.control.backend.pageNavigatorKey = _navigatorKey;
    _updateMultiViews();

    _routeParser = RouteParser();
    final backend = FletBackend.of(context);
    _isEmbedded = backend.controlId != null;
    if (_isEmbedded) {
      _embeddedFocus =
          FocusNode(debugLabel: "Embedded page", skipTraversal: true);
    }
    final isEmbedded = _isEmbedded;
    final defaultRouteName =
        WidgetsBinding.instance.platformDispatcher.defaultRouteName;
    final pendingInitial = isEmbedded
        ? null
        : FletDeepLinkingBootstrap.takePendingInitialRouteInformation();
    final initial = isEmbedded
        ? RouteInformation(uri: Uri(path: '/'))
        : FletRouteInformationProvider.normalize(
            pendingInitial ??
                RouteInformation(
                  uri: Uri.tryParse(defaultRouteName) ?? Uri(path: '/'),
                ),
          );
    _routeInformationProvider = isEmbedded
        ? FletLocalRouteInformationProvider(initialRouteInformation: initial)
        : FletRouteInformationProvider(initialRouteInformation: initial);
    if (!isEmbedded) {
      FletDeepLinkingBootstrap.markRouterReady();
    }

    _routeState = RouteState(_routeParser);
    _routeState.addListener(_routeChanged);

    _routerDelegate = SimpleRouterDelegate(
      routeState: _routeState,
      navigatorKey: _navigatorKey,
      builder: (context) => _buildNavigator(context, _navigatorKey),
      popRouteHandler: _handleSystemPopRoute,
    );

    _appLifecycleListener = AppLifecycleListener(
        onShow: () => _handleAppLifecycleTransition('show'),
        onResume: () => _handleAppLifecycleTransition('resume'),
        onHide: () => _handleAppLifecycleTransition('hide'),
        onInactive: () => _handleAppLifecycleTransition('inactive'),
        onPause: () => _handleAppLifecycleTransition('pause'),
        onDetach: () => _handleAppLifecycleTransition('detach'),
        onRestart: () => _handleAppLifecycleTransition('restart'));

    _attachKeyboardListenerIfNeeded();
    widget.control.addInvokeMethodListener(_invokeMethod);
    widget.control.addListener(_onPageControlChanged);
    _ensureServiceRegistries();
  }

  @override
  void didChangeDependencies() {
    debugPrint("Page.didChangeDependencies: ${widget.control.id}");
    super.didChangeDependencies();

    // Resolve the host scope *before* the services, not after: the embedded
    // window service is built from it, so looking it up later leaves that
    // service with nothing to apply on the pass that creates it.
    //
    // Reading it here rather than in initState both registers the dependency
    // and re-runs this method whenever the host changes what it wants.
    if (_isEmbedded) {
      _embeddedScope = EmbeddedAppScope.maybeOf(context);
    }

    _ensureServiceRegistries();
    _loadFontsIfNeeded(FletBackend.of(context));

    // Take the route the host wants, and tell it our title.
    if (_isEmbedded) {
      var wanted = _embeddedScope?.route;
      if (wanted != null && wanted.isNotEmpty && wanted != _routeState.route) {
        // Push through the local provider so the Router parses it and updates
        // RouteState - the same path a self-navigation takes.
        (_routeInformationProvider as FletLocalRouteInformationProvider)
            .didPushRouteInformation(RouteInformation(uri: Uri.parse(wanted)));
      }
      _reportTitleToHost();
    }

    // Hook this page's system back handling into the host Router so an
    // unhandled back propagates to the host (which pops the embedding view)
    // instead of exiting the whole app.
    if (_isEmbedded && _childBackButtonDispatcher == null) {
      final parentBackButtonDispatcher =
          Router.maybeOf(context)?.backButtonDispatcher;
      if (parentBackButtonDispatcher != null) {
        _childBackButtonDispatcher =
            parentBackButtonDispatcher.createChildBackButtonDispatcher();
      }
    }
  }

  @override
  void didUpdateWidget(covariant PageControl oldWidget) {
    debugPrint("Page.didUpdateWidget: ${widget.control.id}");
    super.didUpdateWidget(oldWidget);
    _updateMultiViews();
    _ensureServiceRegistries();
    _attachKeyboardListenerIfNeeded();
    _loadFontsIfNeeded(FletBackend.of(context));
  }

  @override
  void didChangeMetrics() {
    _updateMultiViews();
  }

  @override
  void didChangeLocales(List<Locale>? locales) {
    super.didChangeLocales(locales);

    final effectiveLocales =
        locales ?? WidgetsBinding.instance.platformDispatcher.locales;
    final nextLocales = List<Locale>.unmodifiable(effectiveLocales);
    if (_locales != null &&
        const ListEquality<Locale>().equals(_locales!, nextLocales)) {
      return;
    }

    _locales = nextLocales;
    widget.control.triggerEvent(
      'locale_change',
      {'locales': nextLocales.map((l) => l.toMap()).toList(growable: false)},
    );
  }

  @override
  void dispose() {
    debugPrint("Page.dispose: ${widget.control.id}");
    if (identical(widget.control.backend.pageNavigatorKey, _navigatorKey)) {
      widget.control.backend.pageNavigatorKey = null;
    }
    WidgetsBinding.instance.removeObserver(this);
    _routeState.removeListener(_routeChanged);
    _appLifecycleListener.dispose();
    if (_keyboardHandlerSubscribed) {
      HardwareKeyboard.instance.removeHandler(_handleKeyDown);
    }
    widget.control.removeInvokeMethodListener(_invokeMethod);
    widget.control.removeListener(_onPageControlChanged);
    _services?.dispose();
    _windowService?.dispose();
    _embeddedFocus?.dispose();
    super.dispose();
  }

  void _reportTitleToHost() {
    var title = widget.control.getString("title");
    if (title != null && title != _reportedTitle) {
      _reportedTitle = title;
      _embeddedScope?.onTitleChanged(title);
    }
  }

  void _onPageControlChanged() {
    _reportTitleToHost();
    _ensureServiceRegistries();
  }

  void _ensureServiceRegistries() {
    if (!mounted) {
      return;
    }
    var backend = FletBackend.of(context);

    var servicesControl = widget.control.child("_services");
    if (servicesControl != null) {
      var uid = servicesControl.internals?["uid"];
      // Rebuild the registry when the uid changes OR when the Control instance
      // itself is replaced. The uid identifies the Python-side ServiceRegistry,
      // which outlives individual patches, so it stays the same when a REPLACE
      // swaps in a fresh Control object — and ServiceRegistry listens to the
      // object it was handed. Keying on uid alone left the registry subscribed
      // to a detached Control: services registered afterwards were never built,
      // and invoking one timed out with "Timeout waiting for invoke method
      // listener for <Service>(id).<method>". Matches how `window` below tracks
      // its control by identity.
      if (_services == null ||
          _servicesUid != uid ||
          !identical(servicesControl, _servicesControl)) {
        _services?.dispose();
        _services = ServiceRegistry(
            control: servicesControl,
            propertyName: "_services",
            backend: backend);
        _servicesUid = uid;
        _servicesControl = servicesControl;
      }
    } else if (_services != null) {
      _services?.dispose();
      _services = null;
      _servicesUid = null;
      _servicesControl = null;
    }

    // An embedded app must never drive the real OS window: the window service
    // applies `page.window.*` *and* `page.title` to the actual host window
    // (services/window.dart), so a guest setting a title would rename the app
    // hosting it. It gets a simulated window wired to its host instead.
    var pageWindow = widget.control.child("window", visibleOnly: false);
    if (_isEmbedded) {
      if (pageWindow != null && _embeddedWindow?.control != pageWindow) {
        _embeddedWindow?.dispose();
        _embeddedWindow = EmbeddedWindowService(
          control: pageWindow,
          onAction: (name, args) => _embeddedScope?.onWindowAction(name, args),
        );
      } else if (pageWindow == null && _embeddedWindow != null) {
        _embeddedWindow?.dispose();
        _embeddedWindow = null;
      }
      _embeddedWindow?.apply(_embeddedScope?.window);
    }

    var windowControl = _isEmbedded ? null : pageWindow;
    if (windowControl != null) {
      if (!identical(windowControl, _windowControl)) {
        _windowService?.dispose();
        _windowService =
            ServiceBinding(control: windowControl, backend: backend);
        _windowControl = windowControl;
      }
    } else if (_windowService != null) {
      _windowService?.dispose();
      _windowService = null;
      _windowControl = null;
    }
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "take_screenshot":
        {
          // Capture context up front
          final ctx = _rootKey.currentContext;
          if (ctx == null) return null;

          // Read everything you can before awaiting
          final delay =
              parseDuration(args["delay"], const Duration(milliseconds: 20))!;
          final pixelRatio = parseDouble(
              args["pixel_ratio"], MediaQuery.of(ctx).devicePixelRatio)!;

          // Wait, then ensure the widget is still mounted
          await Future.delayed(delay);
          if (!ctx.mounted) {
            return null;
          }

          // Use the same (still-mounted) context
          final boundary = ctx.findRenderObject() as RenderRepaintBoundary?;
          if (boundary == null) return null;

          final image = await boundary.toImage(pixelRatio: pixelRatio);
          final data = await image.toByteData(format: ui.ImageByteFormat.png);
          return data?.buffer.asUint8List();
        }

      case "take_animation":
        {
          final frameDelaysMs =
              List<int>.from(args["frame_delays_ms"] ?? const []);
          final frames = <Uint8List>[];
          // In integration tests the scheduler doesn't advance animations on
          // its own during Future.delayed — WidgetTester.pump is what drives
          // the clock. Use it when available so in-flight animations progress
          // between captures; fall back to Future.delayed outside test mode.
          final tester = FletBackend.of(context).tester;
          for (final delayMs in frameDelaysMs) {
            final delay = Duration(milliseconds: delayMs);
            if (tester != null) {
              await tester.pump(duration: delay);
            } else {
              await Future.delayed(delay);
            }
            final ctx = _rootKey.currentContext;
            if (ctx == null || !ctx.mounted) return frames;
            final boundary = ctx.findRenderObject() as RenderRepaintBoundary?;
            if (boundary == null) return frames;
            final pixelRatio = parseDouble(
                args["pixel_ratio"], MediaQuery.of(ctx).devicePixelRatio)!;
            final image = await boundary.toImage(pixelRatio: pixelRatio);
            final data = await image.toByteData(format: ui.ImageByteFormat.png);
            image.dispose();
            if (data == null) return frames;
            frames.add(data.buffer.asUint8List());
          }
          return frames;
        }

      case "push_route":
        _routeState.route = args["route"];
        break;
      case "get_device_info":
        return await getDeviceInfo();
      case "get_package_info":
        return await getPackageInfo();
      case "request_host":
        var timeoutMs = parseInt(args["timeout_ms"]);
        return widget.control.backend.requestHost(
            args["name"]?.toString() ?? "", args["args"],
            timeout:
                timeoutMs != null ? Duration(milliseconds: timeoutMs) : null);
      case "set_allowed_device_orientations":
        if (isMobilePlatform()) {
          var orientations = args["orientations"]
                  ?.map((o) => parseDeviceOrientation(o))
                  .whereType<DeviceOrientation>()
                  .toList() ??
              List<DeviceOrientation>.from(DeviceOrientation.values);
          await setAllowedDeviceOrientations(orientations);
        }
        break;

      default:
        throw Exception("Unknown Page method: $name");
    }
  }

  void _updateMultiViews() {
    if (!widget.control.backend.multiView) {
      return;
    }
    bool changed = false;

    bool triggerAddViewEvent =
        SessionStore.get("triggerAddViewEvent") == null || isPyodideMode();
    for (final FlutterView view
        in WidgetsBinding.instance.platformDispatcher.views) {
      if (!_multiViews.containsKey(view.viewId)) {
        var initialData = getViewInitialData(view.viewId);
        debugLog(
            () => "View initial data ${view.viewId}: ${logValue(initialData)}");
        _multiViews[view.viewId] = MultiView(
            viewId: view.viewId, flutterView: view, initialData: initialData);
        if (triggerAddViewEvent) {
          widget.control.triggerEventWithoutSubscribers("multi_view_add",
              {"view_id": view.viewId, "initial_data": initialData});
        }
        changed = true;
      }
    }
    for (var viewId in _multiViews.keys.toList()) {
      if (!WidgetsBinding.instance.platformDispatcher.views
          .any((view) => view.viewId == viewId)) {
        _multiViews.remove(viewId);
        if (triggerAddViewEvent) {
          widget.control
              .triggerEventWithoutSubscribers("multi_view_remove", viewId);
        }
        changed = true;
      }
    }
    if (!isPyodideMode()) {
      SessionStore.set("triggerAddViewEvent", "true");
    }
    if (changed && !_registeredFromMultiViews) {
      _registeredFromMultiViews = true;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        widget.control.backend.onRouteUpdated("/");
      });
    } else {
      // re-draw
      WidgetsBinding.instance.addPostFrameCallback((_) {
        setState(() {});
      });
    }
  }

  void _routeChanged() {
    FletBackend.of(context).onRouteUpdated(_routeState.route);
    // Let the hosting FletApp control mirror the route and raise its event.
    _embeddedScope?.onRouteChanged(_routeState.route);
  }

  static String _viewRoute(Control view) =>
      view.getString("route", view.id.toString()) ?? view.id.toString();

  void _markViewAsPopped(Control view) {
    if (_pendingPoppedViewIds.add(view.id) && mounted) {
      setState(() {});
    }
    if (_sentViewPopEventsForIds.add(view.id)) {
      widget.control.triggerEventWithoutSubscribers(
          "view_pop", {"route": _viewRoute(view)});
    }
  }

  /// Whether the page [Navigator]'s top route is a pageless one, such as a
  /// dialog, picker, sheet or menu shown over the top View.
  bool _hasPagelessRouteOnTop() {
    final navigator = _navigatorKey.currentState;
    if (navigator == null) {
      return false;
    }
    Route<dynamic>? topRoute;
    navigator.popUntil((route) {
      topRoute = route;
      return true;
    });
    return topRoute != null && topRoute!.settings is! Page;
  }

  /// Handles a system Back (Android back button or gesture, browser back).
  ///
  /// Pops the top View by sending `view_pop` when the page has more than one
  /// View, the top View can pop, has no `on_confirm_pop` handler and has no
  /// dialog, picker, sheet or menu over it. Returns `null` otherwise, so the
  /// page [Navigator] handles the Back: it closes the route on top, if any.
  Future<bool?> _handleSystemPopRoute() async {
    debugPrint("Page._handleSystemPopRoute");
    final views = widget.control
        .children("views")
        .where((v) => !_pendingPoppedViewIds.contains(v.id))
        .toList();
    if (views.length <= 1 || _hasPagelessRouteOnTop()) {
      return null;
    }

    final topView = views.last;
    final canPop = topView.getBool("can_pop", true) ?? true;
    final requiresConfirm = topView.hasEventHandler("confirm_pop");
    if (!canPop || requiresConfirm) {
      return null;
    }

    _markViewAsPopped(topView);
    return true;
  }

  void _handleAppLifecycleTransition(String state) {
    widget.control.triggerEventWithoutSubscribers(
        "app_lifecycle_state_change", {"state": state});
  }

  /// Whether a key pressed now is meant for this page. `HardwareKeyboard`
  /// reports every key, including what the user types into the host app of an
  /// embedded page, which is none of the page's business. An embedded page gets
  /// them while the focus is in it, or while nothing has the focus: then it's on
  /// a scope around the page.
  bool get _receivesKeys {
    final page = _embeddedFocus;
    if (page == null || page.hasFocus) return true;
    final focused = FocusManager.instance.primaryFocus;
    return focused == null || page.ancestors.contains(focused);
  }

  /// A click or tap into an embedded page that listens to keys gives it the
  /// focus, also where there's nothing in it to focus.
  void _focusEmbedded(PointerDownEvent event) {
    // An agent trying out the app doesn't take the focus from the user.
    if (!_keyboardHandlerSubscribed ||
        AppDriver.isDriverPointer(event.pointer)) {
      return;
    }
    // Afterwards: a text field of the host that this click is outside of gives
    // up the focus now, to the scope it's in.
    scheduleMicrotask(() {
      if (mounted && !_embeddedFocus!.hasFocus) _embeddedFocus!.requestFocus();
    });
  }

  bool _handleKeyDown(KeyEvent e) {
    if (e is KeyDownEvent && _receivesKeys) {
      final k = e.logicalKey;
      if (![
        LogicalKeyboardKey.control,
        LogicalKeyboardKey.controlLeft,
        LogicalKeyboardKey.controlRight,
        LogicalKeyboardKey.alt,
        LogicalKeyboardKey.altLeft,
        LogicalKeyboardKey.altRight,
        LogicalKeyboardKey.meta,
        LogicalKeyboardKey.metaLeft,
        LogicalKeyboardKey.metaRight,
        LogicalKeyboardKey.shift,
        LogicalKeyboardKey.shiftLeft,
        LogicalKeyboardKey.shiftRight
      ].contains(k)) {
        widget.control.triggerEventWithoutSubscribers(
            "keyboard_event",
            KeyboardEvent(
                    key: k.keyLabel,
                    physicalKey: e.physicalKey.usbHidUsage,
                    isAltPressed: HardwareKeyboard.instance.isAltPressed,
                    isControlPressed:
                        HardwareKeyboard.instance.isControlPressed,
                    isShiftPressed: HardwareKeyboard.instance.isShiftPressed,
                    isMetaPressed: HardwareKeyboard.instance.isMetaPressed)
                .toMap());
      }
    }
    return false;
  }

  void _attachKeyboardListenerIfNeeded() {
    var onKeyboardEvent = widget.control.hasEventHandler("keyboard_event");
    if (onKeyboardEvent != _prevOnKeyboardEvent) {
      if (onKeyboardEvent && !_keyboardHandlerSubscribed) {
        HardwareKeyboard.instance.addHandler(_handleKeyDown);
        _keyboardHandlerSubscribed = true;
      } else if (!onKeyboardEvent && _keyboardHandlerSubscribed) {
        HardwareKeyboard.instance.removeHandler(_handleKeyDown);
        _keyboardHandlerSubscribed = false;
      }
      _prevOnKeyboardEvent = onKeyboardEvent;
    }
  }

  Future<void> _loadFontsIfNeeded(FletBackend backend) async {
    final fonts = widget.control.getFonts("fonts", {})!;
    for (final entry in fonts.entries) {
      final fontFamily = entry.key;
      final fontUrl = entry.value;
      var assetSrc = backend.getAssetSource(fontUrl);
      try {
        if (assetSrc.isFile) {
          await UserFonts.loadFontFromFile(fontFamily, assetSrc.path);
        } else {
          await UserFonts.loadFontFromUrl(fontFamily, assetSrc.path);
        }
      } catch (e) {
        debugPrint("Error loading font $fontFamily: $e");
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    debugPrint("Page.build: ${widget.control.id}");

    // clear hrefs index
    var backend = FletBackend.of(context);
    backend.globalKeys.clear();

    if (!widget.control.backend.multiView) {
      // single page mode
      return _buildApp(widget.control, null);
    } else {
      // multi-view mode
      List<Widget> views = [];
      for (var view in _multiViews.entries) {
        var multiViewControl = widget.control
            .children("multi_views")
            .firstWhereOrNull((v) => v.get("view_id") == view.key);

        var viewControl = multiViewControl?.children("views").firstOrNull;

        Widget viewChild = SizedBox(
          width: 100,
          height: 100,
          child: viewControl != null
              ? ControlWidget(control: viewControl)
              : Stack(children: [
                  PageMedia(view: multiViewControl),
                  resolveBootScreen(
                    name: backend.bootScreenName,
                    options: backend.bootScreenOptions,
                    extensions: backend.extensions,
                    status: backend.bootStatus,
                  ),
                ]),
        );

        viewChild = _buildApp(multiViewControl ?? widget.control, viewChild);
        views.add(View(view: view.value.flutterView, child: viewChild));
      }
      return ViewCollection(views: views);
    }
  }

  Widget _buildApp(Control control, Widget? home) {
    var platform = TargetPlatform.values.firstWhere(
        (a) =>
            a.name.toLowerCase() ==
            control.getString("platform", "")!.toLowerCase(),
        orElse: () => defaultTargetPlatform);

    var widgetsDesign = control.adaptive == true &&
            (platform == TargetPlatform.iOS || platform == TargetPlatform.macOS)
        ? PageDesign.cupertino
        : PageDesign.material;

    // theme
    // An embedded page does not inherit its host's theme mode: it is a
    // separate app, and an unset `theme_mode` means SYSTEM - following the
    // platform brightness its host gives it (`FletApp.platform_brightness`),
    // not whatever theme the host app itself is in.
    var themeMode = control.getThemeMode("theme_mode") ??
        (_isEmbedded ? null : PageContext.of(context)?.themeMode);

    var themeAnimationStyle =
        control.getAnimationStyle("theme_animation_style");

    var localeConfiguration =
        control.getLocaleConfiguration("locale_configuration");

    var localizationsDelegates = GlobalMaterialLocalizations.delegates;

    var brightness = context.select<FletBackend, Brightness>(
        (backend) => backend.platformBrightness);

    // An embedded page leaves the real window/tab title alone: its title
    // goes to the host (`EmbeddedAppScope.onTitleChanged`), which shows it in
    // the window it draws - or nowhere. `null` makes WidgetsApp skip its
    // `Title` widget on the web, which would otherwise overwrite the host
    // page's browser tab title.
    String? windowTitle = _isEmbedded ? null : control.getString("title", "")!;

    var newLightTheme = control.getTheme("theme", context, Brightness.light);
    var newDarkTheme = control.getString("dark_theme") == null
        ? control.getTheme("theme", context, Brightness.dark)
        : control.getTheme("dark_theme", context, Brightness.dark);

    var lightTheme = control.get("_lightTheme");
    if (lightTheme == null || newLightTheme != lightTheme) {
      control.updateProperties({"_lightTheme": newLightTheme}, python: false);
      lightTheme = newLightTheme;
    }

    var darkTheme = control.get("_darkTheme");
    if (darkTheme == null || newDarkTheme != darkTheme) {
      control.updateProperties({"_darkTheme": newDarkTheme}, python: false);
      darkTheme = newDarkTheme;
    }

    var cupertinoTheme = themeMode == ThemeMode.light ||
            ((themeMode == null || themeMode == ThemeMode.system) &&
                brightness == Brightness.light)
        ? control.getCupertinoTheme("theme", context, Brightness.light)
        : control.getString("dark_theme") != null
            ? control.getCupertinoTheme("dark_theme", context, Brightness.dark)
            : control.getCupertinoTheme("theme", context, Brightness.dark);

    var materialTheme = themeMode == ThemeMode.dark ||
            ((themeMode == null || themeMode == ThemeMode.system) &&
                brightness == Brightness.dark)
        ? darkTheme
        : lightTheme;

    final extensions = FletBackend.of(context).extensions;

    // Lets extensions wrap the navigator, so that what they provide (for
    // example a design system's theme) reaches routes and popups too.
    Widget extensionsBuilder(BuildContext context, Widget? child) {
      var result = child ?? const SizedBox.shrink();
      for (final extension in extensions) {
        result = extension.wrapApp(context, result);
      }
      return result;
    }

    Widget scaffoldMessengerBuilder(BuildContext context, Widget? child) {
      return Theme(
          data: materialTheme ?? lightTheme ?? ThemeData(),
          child: ScaffoldMessenger(
              child: Builder(
                  builder: (context) => extensionsBuilder(context, child))));
    }

    var showSemanticsDebugger =
        control.getBool("show_semantics_debugger", false)!;

    // Claim back-button priority for the embedded page so its Router (and, on a
    // fall-through, the host Router) receives system back events. Re-asserted on
    // every build, matching Flutter's nested-Router guidance.
    _childBackButtonDispatcher?.takePriority();

    // For an embedded page, do NOT let WidgetsApp's default NavigationNotification
    // handler run: it would call SystemNavigator.setFrameworkHandlesBack(false)
    // (this nested app's single view can't pop) and stop the notification, so the
    // OS finishes the whole activity on a system/edge-swipe back. Returning false
    // lets the notification bubble to the host app, whose Navigator re-reports
    // canHandlePop=true when the host can pop the view embedding this app.
    final NotificationListenerCallback<NavigationNotification>?
        onNavigationNotification = _isEmbedded ? (_) => false : null;

    Widget? app = widgetsDesign == PageDesign.cupertino
        ? home != null
            ? CupertinoApp(
                debugShowCheckedModeBanner: false,
                showSemanticsDebugger: showSemanticsDebugger,
                onNavigationNotification: onNavigationNotification,
                title: windowTitle,
                theme: cupertinoTheme,
                builder: scaffoldMessengerBuilder,
                supportedLocales: localeConfiguration.supportedLocales,
                locale: localeConfiguration.locale,
                localizationsDelegates: localizationsDelegates,
                home: home,
              )
            : CupertinoApp.router(
                debugShowCheckedModeBanner: false,
                showSemanticsDebugger: showSemanticsDebugger,
                onNavigationNotification: onNavigationNotification,
                routerDelegate: _routerDelegate,
                routeInformationParser: _routeParser,
                routeInformationProvider: _routeInformationProvider,
                backButtonDispatcher: _childBackButtonDispatcher,
                title: windowTitle,
                theme: cupertinoTheme,
                builder: scaffoldMessengerBuilder,
                localizationsDelegates: localizationsDelegates,
                supportedLocales: localeConfiguration.supportedLocales,
                locale: localeConfiguration.locale,
              )
        : home != null
            ? MaterialApp(
                debugShowCheckedModeBanner: false,
                showSemanticsDebugger: showSemanticsDebugger,
                onNavigationNotification: onNavigationNotification,
                title: windowTitle,
                theme: lightTheme,
                darkTheme: darkTheme,
                themeMode: themeMode,
                themeAnimationStyle: themeAnimationStyle,
                builder: extensionsBuilder,
                supportedLocales: localeConfiguration.supportedLocales,
                locale: localeConfiguration.locale,
                localizationsDelegates: localizationsDelegates,
                home: home,
              )
            : MaterialApp.router(
                debugShowCheckedModeBanner: false,
                showSemanticsDebugger: showSemanticsDebugger,
                onNavigationNotification: onNavigationNotification,
                routerDelegate: _routerDelegate,
                routeInformationParser: _routeParser,
                routeInformationProvider: _routeInformationProvider,
                backButtonDispatcher: _childBackButtonDispatcher,
                title: windowTitle,
                theme: lightTheme,
                darkTheme: darkTheme,
                themeMode: themeMode,
                themeAnimationStyle: themeAnimationStyle,
                builder: extensionsBuilder,
                localizationsDelegates: localizationsDelegates,
                supportedLocales: localeConfiguration.supportedLocales,
                locale: localeConfiguration.locale,
              );

    // An embedded page's own Cupertino theme, placed above its app. Flutter's
    // `Theme` (which MaterialApp applies) reuses an ambient CupertinoTheme if
    // one exists above it and only derives one from its ThemeData otherwise -
    // so an embedded page's Cupertino widgets took their colors from the host
    // app's theme. The theme here derives from this page's Material theme,
    // which is what a top-level app gets on its own. Top-level pages are left
    // alone: there their Cupertino colors also animate with MaterialApp's
    // theme changes, which an ambient theme would cut short.
    if (_isEmbedded && cupertinoTheme != null) {
      app = CupertinoTheme(data: cupertinoTheme, child: app);
    }

    if (_embeddedFocus != null) {
      app = Listener(
        onPointerDown: _focusEmbedded,
        child: Focus(
            focusNode: _embeddedFocus, includeSemantics: false, child: app),
      );
    }

    if (control.getBool("enable_screenshots") == true) {
      app = RepaintBoundary(key: _rootKey, child: app);
    }

    return PageContext(
      themeMode: themeMode,
      brightness: brightness,
      widgetsDesign: widgetsDesign,
      child: app,
    );
  }

  Widget _buildNavigator(
      BuildContext context, GlobalKey<NavigatorState> navigatorKey) {
    debugPrint("Page navigator build: ${widget.control.id}");

    var backend = FletBackend.of(context);

    var views = widget.control.children("views");
    // A popped view stays hidden until the app removes it from `views`.
    final viewIds = views.map((v) => v.id).toSet();
    _pendingPoppedViewIds.removeWhere((id) => !viewIds.contains(id));
    _sentViewPopEventsForIds.removeWhere((id) => !viewIds.contains(id));

    final effectiveViews = _pendingPoppedViewIds.isEmpty
        ? views
        : views.where((v) => !_pendingPoppedViewIds.contains(v.id)).toList();
    _viewsByPageKey.clear();

    List<Page<dynamic>> pages = [];
    if (effectiveViews.isEmpty) {
      pages.add(AnimatedTransitionPage(
          fadeTransition: true,
          duration: Duration.zero,
          child: Stack(children: [
            const PageMedia(),
            resolveBootScreen(
              name: backend.bootScreenName,
              options: backend.bootScreenOptions,
              extensions: backend.extensions,
              status: backend.bootStatus,
            ),
          ])));
    } else {
      String viewRoutes = effectiveViews
          .map((v) => v.getString("route", v.id.toString()))
          .join();

      final usedRoutes = <String>{};
      pages = effectiveViews.map((view) {
        // Keyed by route, so a view replaced by another with the same route
        // (tab roots, say) doesn't animate like a push. A second view with a
        // route already on the stack gets its own key: Navigator pages need
        // unique keys.
        final route = _viewRoute(view);
        final LocalKey key = usedRoutes.add(route)
            ? ValueKey(route)
            : ValueKey("$route#${view.id}");
        _viewsByPageKey[key] = view;
        var child = ControlWidget(control: view);

        //debugPrint("ROUTES: $_prevViewRoutes $viewRoutes");

        return _prevViewRoutes == null
            ? AnimatedTransitionPage(
                key: key,
                child: child,
                fadeTransition: true,
                duration: Duration.zero,
              )
            : AnimatedTransitionPage(
                key: key,
                child: child,
                fullscreenDialog: view.getBool("fullscreen_dialog", false)!);
      }).toList();

      _prevViewRoutes = viewRoutes;
    }

    return Navigator(
      key: navigatorKey,
      pages: pages,
      // A route pushed onto a Navigator takes the focus by default. An
      // embedded app pushes one when it starts (its boot screen, then its
      // views) and on every restart, which pulled the focus out of whatever
      // the host app had focused - e.g. a text field being typed in. It
      // gets the focus when the user clicks or taps into it instead.
      requestFocus: !_isEmbedded,
      onDidRemovePage: (page) {
        if (pages.length <= 1) {
          return;
        }

        final view = _viewsByPageKey[page.key];
        if (view != null) {
          _markViewAsPopped(view);
        }
      },
    );
  }
}
