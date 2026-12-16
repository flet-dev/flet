import 'package:flet/flet.dart';
import 'package:flet_ads/flet_ads.dart';
import 'package:flet_ads/utils/native.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';
// ignore: implementation_imports
import 'package:google_mobile_ads/src/ad_instance_manager.dart';
import 'package:material_ui/material_ui.dart';

/// Records the events that controls send to Python.
class _Backend extends FletBackend {
  _Backend()
      : super(
          pageUri: Uri.parse("http://localhost"),
          assetsDir: "",
          extensions: [],
          multiView: false,
          tester: null,
        );

  final events = <String>[];

  @override
  void triggerControlEvent(Control control, String eventName, [data]) =>
      events.add(eventName);
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  final messenger =
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
  late _Backend backend;
  late List<MethodCall> calls;

  setUp(() {
    debugDefaultTargetPlatformOverride = TargetPlatform.iOS;
    backend = _Backend();
    calls = [];
    instanceManager = AdInstanceManager("plugins.flutter.io/google_mobile_ads");
    messenger.setMockMethodCallHandler(instanceManager.channel, (call) async {
      calls.add(call);
      return call.method == "getAdSize" ? AdSize.banner : null;
    });
    messenger.setMockMethodCallHandler(
      SystemChannels.platform_views,
      (call) async => null,
    );
  });

  tearDown(() => debugDefaultTargetPlatformOverride = null);

  /// The arguments of the calls of [method] made to the ads SDK.
  List<Map> argumentsOf(String method) => [
        for (final call in calls)
          if (call.method == method) call.arguments as Map,
      ];

  /// Sends an event of an ad from the ads SDK.
  Future<void> send(int adId, String name, [Map<String, dynamic>? args]) =>
      messenger.handlePlatformMessage(
        instanceManager.channel.name,
        instanceManager.channel.codec.encodeMethodCall(
          MethodCall("onAdEvent", {"adId": adId, "eventName": name, ...?args}),
        ),
        (_) {},
      );

  Control create(String type, Map<String, dynamic> properties) => Control(
        id: 1,
        type: type,
        properties: {
          "unit_id": "unit",
          for (final event in ["load", "error", "open", "close"])
            "on_$event": true,
          ...properties,
        },
        backend: backend,
      );

  group("BannerAd", () {
    Future<void> show(WidgetTester tester, Control control, {double? width}) =>
        tester.pumpWidget(
          MaterialApp(
            home: Align(
              alignment: Alignment.topLeft,
              child: SizedBox(
                width: width,
                child: Column(
                  children: [Extension().createWidget(null, control)!],
                ),
              ),
            ),
          ),
        );

    testWidgets("takes the size of its ad", (tester) async {
      await show(tester, create("BannerAd", {}));
      expect(find.byType(AdWidget), findsNothing);

      await send(0, "onAdLoaded");
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
      expect(tester.getSize(find.byType(AdWidget)), const Size(320, 50));
      expect(backend.events, ["load"]);
      debugDefaultTargetPlatformOverride = null;
    });

    testWidgets("is never smaller than its ad", (tester) async {
      final control = create("BannerAd", {
        "width": 100,
        "height": 20,
        "_internals": {
          "skip_properties": ["width", "height"],
        },
      });
      await show(tester, control);
      await send(0, "onAdLoaded");
      await tester.pumpAndSettle();
      expect(tester.getSize(find.byType(AdWidget)), const Size(320, 50));

      control.properties.addAll({"width": 400, "height": 90});
      await show(tester, control);
      await tester.pumpAndSettle();
      expect(tester.getSize(find.byType(AdWidget)), const Size(320, 50));
      expect(
        tester.getRect(find.byType(AdWidget)).center,
        tester.getRect(find.byType(LayoutControl)).center,
      );
      expect(tester.getSize(find.byType(LayoutControl)), const Size(400, 90));
      expect(argumentsOf("loadBannerAd"), hasLength(1));
      debugDefaultTargetPlatformOverride = null;
    });

    testWidgets("is requested only if it fits the screen", (tester) async {
      tester.view.devicePixelRatio = 1;
      tester.view.physicalSize = const Size(400, 800);
      addTearDown(tester.view.reset);
      final control = create("BannerAd", {"size": "leaderboard"});
      await show(tester, control);
      await tester.pumpAndSettle();
      expect(argumentsOf("loadBannerAd"), isEmpty);
      expect(backend.events, ["error"]);

      tester.view.physicalSize = const Size(800, 400);
      await tester.pump();
      await tester.pump(const Duration(seconds: 1));
      expect(argumentsOf("loadBannerAd"), hasLength(1));
      debugDefaultTargetPlatformOverride = null;
    });

    testWidgets("passes the height limit of an inline ad to Google", (
      tester,
    ) async {
      final control = create(
        "BannerAd",
        {"size": "inlineAdaptive", "width": 300, "max_height": 250},
      );
      AdSize requested() => argumentsOf("loadBannerAd").last["size"] as AdSize;
      await show(tester, control);
      expect((requested() as InlineAdaptiveSize).maxHeight, 250);

      control.properties["max_height"] = 100;
      await show(tester, control);
      await tester.pump(const Duration(seconds: 1));
      expect((requested() as InlineAdaptiveSize).maxHeight, 100);

      control.properties["max_height"] = 20;
      await show(tester, control);
      await tester.pump(const Duration(seconds: 1));
      expect(argumentsOf("loadBannerAd"), hasLength(2));
      expect(backend.events, ["error"]);
      debugDefaultTargetPlatformOverride = null;
    });

    testWidgets("with a fixed size is requested only within its limits", (
      tester,
    ) async {
      final control = create(
        "BannerAd",
        {"size": "mediumRectangle", "max_height": 249},
      );
      await show(tester, control);
      await tester.pumpAndSettle();
      control.properties.addAll({"max_height": 250, "max_width": 299});
      await show(tester, control);
      await tester.pump(const Duration(seconds: 1));
      expect(argumentsOf("loadBannerAd"), isEmpty);

      control.properties["max_width"] = 300;
      await show(tester, control);
      await tester.pump(const Duration(seconds: 1));
      expect(argumentsOf("loadBannerAd"), hasLength(1));
      debugDefaultTargetPlatformOverride = null;
    });

    testWidgets("replaces its ad only when an ad property changes", (
      tester,
    ) async {
      final control = create("BannerAd", {});
      await show(tester, control);
      await send(0, "onAdLoaded");
      await tester.pumpAndSettle();
      final first = tester.state(find.byType(AdWidget));

      control.properties["opacity"] = 0.5;
      await show(tester, control);
      await tester.pumpAndSettle();
      expect(argumentsOf("loadBannerAd"), hasLength(1));

      control.properties["unit_id"] = "other";
      await show(tester, control);
      await tester.pump();
      expect(argumentsOf("loadBannerAd").last["adUnitId"], "other");
      expect(argumentsOf("disposeAd").single["adId"], 0);

      await send(1, "onAdLoaded");
      await tester.pumpAndSettle();
      expect(tester.state(find.byType(AdWidget)), isNot(same(first)));
      debugDefaultTargetPlatformOverride = null;
    });

    testWidgets("keeps its ad when a refresh fails", (tester) async {
      await show(tester, create("BannerAd", {}));
      await send(0, "onAdLoaded");
      await tester.pumpAndSettle();

      await send(0, "onAdFailedToLoad", {
        "loadAdError": LoadAdError(1, "domain", "no fill", null),
      });
      await tester.pumpAndSettle();

      expect(find.byType(AdWidget), findsOneWidget);
      expect(backend.events, ["load", "error"]);
      debugDefaultTargetPlatformOverride = null;
    });

    testWidgets("requests one ad after its width changes", (tester) async {
      final control = create("BannerAd", {"size": "inlineAdaptive"});
      await show(tester, control, width: 400);
      for (var width = 399.0; width > 390; width--) {
        await show(tester, control, width: width);
        await tester.pump(const Duration(milliseconds: 16));
      }
      expect(argumentsOf("loadBannerAd"), hasLength(1));

      await tester.pump(const Duration(seconds: 1));
      expect(argumentsOf("loadBannerAd"), hasLength(2));
      final size = argumentsOf("loadBannerAd").last["size"] as AdSize;
      expect(size.width, 391);
      debugDefaultTargetPlatformOverride = null;
    });
  });

  testWidgets("ads can be used in dialogs", (tester) async {
    for (final (type, size) in [
      ("BannerAd", {"size": "mediumRectangle"}),
      ("BannerAd", {"size": "inlineAdaptive", "width": 200}),
      ("NativeAd", {}),
    ]) {
      await tester.pumpWidget(
        MaterialApp(
          home: AlertDialog(
            key: UniqueKey(),
            content: Extension().createWidget(
              null,
              create(type, {...size}),
            ),
          ),
        ),
      );
      await tester.pump();
      final adId = argumentsOf(
        type == "NativeAd" ? "loadNativeAd" : "loadBannerAd",
      ).last["adId"];
      await send(adId, "onAdLoaded");
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.byType(AdWidget), findsOneWidget);
    }
    debugDefaultTargetPlatformOverride = null;
  });

  group("InterstitialAd", () {
    Future<dynamic> invoke(Control control, String method) =>
        control.invokeMethod(method, null, const Duration(seconds: 1));

    test("shows one ad at a time, and loads the next one", () async {
      final first = create("InterstitialAd", {});
      final second = create("InterstitialAd", {});
      final services = [
        for (final control in [first, second])
          Extension().createService(control)!..init(),
      ];
      await expectLater(invoke(first, "show"), throwsStateError);

      await send(0, "onAdLoaded");
      await send(1, "onAdLoaded");
      await invoke(first, "show");
      await expectLater(invoke(second, "show"), throwsStateError);

      await send(0, "adDidDismissFullScreenContent");
      await invoke(second, "show");
      await send(1, "adDidDismissFullScreenContent");

      await invoke(first, "load");
      await invoke(first, "load");
      expect(argumentsOf("loadInterstitialAd"), hasLength(3));
      expect(backend.events.where((e) => e == "close"), hasLength(2));
      for (final service in services) {
        service.dispose();
      }
    });
  });

  test("native templates are tall enough for their image on iOS", () {
    double height(double width, TargetPlatform platform, bool isSmall) =>
        getNativeTemplateHeight(width, isSmall: isSmall, platform: platform);

    expect(height(402, TargetPlatform.iOS, false), 227 + 182);
    expect(height(402, TargetPlatform.iOS, true), 101);
    expect(height(300, TargetPlatform.iOS, true), 100);
    expect(height(402, TargetPlatform.android, false), 350);
    expect(height(402, TargetPlatform.android, true), 100);
  });
}
