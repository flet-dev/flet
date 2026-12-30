/// `page.on_keyboard_event` of an embedded app: it gets the keys pressed in
/// it, not those the user types into the app it's shown in.
library;

import 'package:flet/flet.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/utils/app_driver.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:msgpack_dart/msgpack_dart.dart' as msgpack;
import 'package:provider/provider.dart';

/// Plays the Python side of an app whose page has a text and a text field.
class _FakeChannel implements FletBackendChannel {
  _FakeChannel(this.onPacket, {required this.listens});

  final FletBackendChannelOnPacketCallback onPacket;
  final bool listens;
  final keys = <String>[];

  @override
  Future connect() async {
    final body = msgpack.serialize([
      MessageAction.registerClient.value,
      {
        "session_id": "session",
        "page_patch": {
          "_c": "Page",
          "_i": 1,
          "on_keyboard_event": listens,
          "views": [
            {
              "_c": "View",
              "_i": 10,
              "route": "/",
              "controls": [
                {"_c": "Text", "_i": 11, "value": "app"},
                {"_c": "TextField", "_i": 12},
              ],
            },
          ],
          "_overlay": {"_c": "Overlay", "_i": 2, "controls": []},
          "_dialogs": {"_c": "Dialogs", "_i": 3, "controls": []},
        },
        "error": "",
      }
    ]);
    onPacket(Uint8List.fromList([0x00, ...body]));
  }

  @override
  void send(Uint8List packet) {
    if (packet.isEmpty || packet[0] != 0x00) return;
    final [action, payload] =
        msgpack.deserialize(Uint8List.sublistView(packet, 1)) as List;
    if (action == MessageAction.controlEvent.value &&
        payload["name"] == "keyboard_event") {
      keys.add(payload["data"]["key"]);
    }
  }

  @override
  bool get isLocalConnection => true;

  @override
  int get defaultReconnectIntervalMs => 0;

  @override
  void disconnect() {}
}

void main() {
  late _FakeChannel app;
  late FocusNode field;

  FletApp fletApp({int? controlId, bool listens = true}) => FletApp(
        pageUrl: "mock",
        assetsDir: "",
        controlId: controlId,
        extensions: [FletCoreExtension()],
        channelBuilder: ({required onPacket, required onDisconnect}) =>
            app = _FakeChannel(onPacket, listens: listens),
      );

  /// A host with a text field of its own, in a scope of its own, next to an
  /// embedded app.
  Future<void> open(WidgetTester tester, {bool listens = true}) async {
    field = FocusNode();
    addTearDown(field.dispose);
    final host = FletBackend(
      pageUri: Uri.parse("mock"),
      assetsDir: "",
      extensions: [FletCoreExtension()],
      multiView: false,
      channelBuilder: ({required onPacket, required onDisconnect}) =>
          _FakeChannel(onPacket, listens: false),
    );
    addTearDown(host.dispose);
    await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: host,
      child: MaterialApp(
        home: Material(
          child: Column(children: [
            FocusScope(child: TextField(focusNode: field)),
            Expanded(child: fletApp(controlId: 5, listens: listens)),
          ]),
        ),
      ),
    ));
    await tester.pumpAndSettle();
    expect(find.text("app"), findsOneWidget);
  }

  Future<List<String>> press(
      WidgetTester tester, LogicalKeyboardKey key) async {
    app.keys.clear();
    await tester.sendKeyEvent(key);
    await tester.pumpAndSettle();
    return [...app.keys];
  }

  final desktop = TargetPlatformVariant.only(TargetPlatform.macOS);
  // Here a field keeps the focus when something else is tapped.
  final phone = TargetPlatformVariant.only(TargetPlatform.iOS);

  testWidgets("gets keys before anything has the focus", (tester) async {
    await open(tester);
    expect(await press(tester, LogicalKeyboardKey.keyA), ["A"]);
  }, variant: desktop);

  testWidgets("doesn't get what's typed into the host", (tester) async {
    await open(tester);
    await tester.tap(find.byType(TextField).first);
    await tester.pumpAndSettle();
    expect(field.hasPrimaryFocus, isTrue);
    expect(await press(tester, LogicalKeyboardKey.keyA), isEmpty);
  }, variant: desktop);

  testWidgets("doesn't get keys while a dialog of the host is open",
      (tester) async {
    await open(tester);
    showDialog<void>(
        context: tester.element(find.byType(TextField).first),
        builder: (_) => const Dialog(child: Text("dialog")));
    await tester.pumpAndSettle();
    expect(await press(tester, LogicalKeyboardKey.keyA), isEmpty);
  }, variant: desktop);

  for (final kind in [PointerDeviceKind.mouse, PointerDeviceKind.touch]) {
    for (final platform in [TargetPlatform.macOS, TargetPlatform.iOS]) {
      testWidgets(
          "gets them after a ${kind.name} press in it, ${platform.name}",
          (tester) async {
        await open(tester);
        await tester.tap(find.byType(TextField).first, kind: kind);
        await tester.pumpAndSettle();
        expect(field.hasPrimaryFocus, isTrue);

        await tester.tap(find.text("app"), kind: kind);
        await tester.pumpAndSettle();
        expect(field.hasFocus, isFalse);
        expect(await press(tester, LogicalKeyboardKey.keyB), ["B"]);

        // Back to the host.
        await tester.tap(find.byType(TextField).first, kind: kind);
        await tester.pumpAndSettle();
        expect(await press(tester, LogicalKeyboardKey.keyC), isEmpty);
      }, variant: TargetPlatformVariant.only(platform));
    }
  }

  testWidgets("a press on a field in it focuses that field", (tester) async {
    await open(tester);
    await tester.tap(find.byType(TextField).last);
    await tester.pumpAndSettle();
    final own = tester.widget<EditableText>(find.byType(EditableText).last);
    expect(own.focusNode.hasPrimaryFocus, isTrue);
    expect(await press(tester, LogicalKeyboardKey.keyD), ["D"]);
  }, variant: desktop);

  testWidgets("one that doesn't listen to keys leaves the focus alone",
      (tester) async {
    await open(tester, listens: false);
    await tester.tap(find.byType(TextField).first);
    await tester.pumpAndSettle();
    await tester.tap(find.text("app"));
    await tester.pumpAndSettle();
    expect(field.hasPrimaryFocus, isTrue);
  }, variant: phone);

  testWidgets("a driver's tap leaves the focus with the user", (tester) async {
    await open(tester);
    await tester.tap(find.byType(TextField).first);
    await tester.pumpAndSettle();
    final driver = AppDriver(tester.element(find.byType(FletApp)));
    Map<String, dynamic>? result;
    driver.act([
      {
        "action": "tap",
        "target": {"text": "app"}
      }
    ], pointer: "touch").then((value) => result = value);
    for (var i = 0; i < 50 && result == null; i++) {
      await tester.pump(const Duration(milliseconds: 50));
    }
    expect(result!["steps"].single["status"], "ok");
    await tester.pumpAndSettle();
    expect(field.hasPrimaryFocus, isTrue);
  }, variant: phone);

  testWidgets("an app that isn't embedded gets every key", (tester) async {
    await tester.pumpWidget(fletApp());
    await tester.pumpAndSettle();
    expect(await press(tester, LogicalKeyboardKey.keyA), ["A"]);
    await tester.tap(find.byType(TextField));
    await tester.pumpAndSettle();
    expect(await press(tester, LogicalKeyboardKey.keyB), ["B"]);
  }, variant: phone);
}
