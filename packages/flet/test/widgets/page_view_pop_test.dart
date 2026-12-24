/// Popping a view with the app bar's Back, the system back or a swipe hides it
/// at once and tells Python, which removes it from `page.views`.
///
/// Two views on the stack may share a route: a declarative app whose tab root
/// also serves a detail route renders both with the tab's route. Popping the
/// top one must hide only that view - not every view with its route, which
/// left no view to show, only the boot screen, until the app restarted.
///
/// A system Back with a dialog, picker, sheet or menu open over the top view
/// closes only that, as Flutter's `Navigator` does.
library;

import 'dart:typed_data';

import 'package:flet/flet.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:msgpack_dart/msgpack_dart.dart' as msgpack;
import 'package:provider/provider.dart';

/// An in-memory transport that plays the Python side of the protocol.
class _FakeChannel implements FletBackendChannel {
  final List<Uint8List> sent = [];
  late FletBackendChannelOnPacketCallback _onPacket;

  FletBackendChannelBuilder get builder => ({
        required FletBackendChannelOnPacketCallback onPacket,
        required FletBackendChannelOnDisconnectCallback onDisconnect,
      }) {
        _onPacket = onPacket;
        return this;
      };

  void receive(MessageAction action, Map<String, dynamic> payload) {
    final body = msgpack.serialize([action.value, payload]);
    _onPacket(Uint8List.fromList([0x00, ...body]));
  }

  void receivePatch(int id, List<dynamic> patch) =>
      receive(MessageAction.patchControl, {"id": id, "patch": patch});

  /// The control events the client has sent to Python so far.
  List<Map> get controlEvents => sent
      .where((packet) => packet.isNotEmpty && packet[0] == 0x00)
      .map((packet) =>
          msgpack.deserialize(Uint8List.sublistView(packet, 1)) as List)
      .where((message) => message[0] == MessageAction.controlEvent.value)
      .map((message) => message[1] as Map)
      .toList();

  List<Map> get viewPops =>
      controlEvents.where((e) => e["name"] == "view_pop").toList();

  @override
  Future connect() async {}

  @override
  bool get isLocalConnection => true;

  @override
  int get defaultReconnectIntervalMs => 0;

  @override
  void send(Uint8List packet) => sent.add(Uint8List.fromList(packet));

  @override
  void disconnect() {}
}

Map<String, dynamic> _view(int id, String route, String text) => {
      "_c": "View",
      "_i": id,
      "route": route,
      "controls": [
        {"_c": "Text", "_i": id + 100, "value": text},
      ],
    };

/// Python removing `page.views[index]`.
List<dynamic> _removeView(int index) => [
      [
        0,
        {
          "views": [1]
        }
      ],
      [OperationType.remove.value, 1, index],
    ];

void main() {
  late _FakeChannel channel;
  late FletBackend backend;

  Future<void> start(WidgetTester tester, List<Map<String, dynamic>> views,
      {List<Map<String, dynamic>> dialogs = const []}) async {
    channel = _FakeChannel();
    backend = FletBackend(
      pageUri: Uri.parse("mock"),
      assetsDir: "",
      extensions: [FletCoreExtension()],
      multiView: false,
      channelBuilder: channel.builder,
    );
    final started = backend;
    addTearDown(started.dispose);
    await backend.connect();
    channel.receive(MessageAction.registerClient, {
      "session_id": "session",
      "page_patch": {
        "_c": "Page",
        "_i": 1,
        "on_view_pop": true,
        "views": views,
        "_overlay": {"_c": "Overlay", "_i": 2, "controls": []},
        "_dialogs": {"_c": "Dialogs", "_i": 3, "controls": dialogs},
      },
      "error": "",
    });
    await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
        value: backend, child: ControlWidget(control: backend.page)));
    await tester.pumpAndSettle();
  }

  NavigatorState pageNavigator(WidgetTester tester) =>
      tester.state<NavigatorState>(find.byType(Navigator).last);

  testWidgets('popping one of two views with the same route keeps the other',
      (tester) async {
    await start(tester, [_view(10, "/", "list"), _view(11, "/", "detail")]);
    expect(find.text("detail"), findsOneWidget);

    pageNavigator(tester).pop();
    await tester.pumpAndSettle();

    expect(find.text("list"), findsOneWidget);
    expect(find.text("detail"), findsNothing);
    expect(channel.viewPops.length, 1);
    expect(channel.viewPops.single["data"], {"route": "/"});

    // Python removes the popped view; the one under it stays.
    channel.receivePatch(1, _removeView(1));
    await tester.pumpAndSettle();
    expect(find.text("list"), findsOneWidget);
  });

  testWidgets('a system Back closes a dialog over the top view, not the view',
      (tester) async {
    await start(tester, [
      _view(10, "/", "home"),
      _view(11, "/items", "items"),
    ], dialogs: [
      {
        "_c": "AlertDialog",
        "_i": 20,
        "open": true,
        "title": {"_c": "Text", "_i": 21, "value": "dialog"},
      },
    ]);
    expect(find.text("dialog"), findsOneWidget);

    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.text("dialog"), findsNothing);
    expect(find.text("items"), findsOneWidget);
    expect(channel.viewPops, isEmpty);

    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(channel.viewPops.single["data"], {"route": "/items"});
  });

  testWidgets('a view popped by route stays hidden until Python removes it',
      (tester) async {
    await start(tester, [_view(10, "/", "home"), _view(11, "/items", "items")]);

    pageNavigator(tester).pop();
    await tester.pumpAndSettle();
    expect(find.text("items"), findsNothing);
    expect(find.text("home"), findsOneWidget);
    expect(channel.viewPops.single["data"], {"route": "/items"});

    channel.receivePatch(1, _removeView(1));
    await tester.pumpAndSettle();
    expect(find.text("home"), findsOneWidget);
    expect(channel.viewPops.length, 1);
  });
}
