import 'dart:typed_data';

import 'package:flet/flet.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:msgpack_dart/msgpack_dart.dart' as msgpack;
import 'package:provider/provider.dart';

/// A transport that connects at once and lets the test report disconnects.
class _Channel implements FletBackendChannel {
  final FletBackendChannelOnDisconnectCallback onDisconnect;
  final FletBackendChannelOnPacketCallback onPacket;

  _Channel(this.onDisconnect, this.onPacket);

  /// Sends one server message through the normal packet decoder.
  void receive(MessageAction action, Map<String, dynamic> payload) {
    final body = msgpack.serialize([action.value, payload]);
    onPacket(Uint8List.fromList([0, ...body]));
  }

  @override
  Future connect() async {}

  @override
  bool get isLocalConnection => true;

  @override
  int get defaultReconnectIntervalMs => 10;

  @override
  void send(Uint8List packet) {}

  @override
  void disconnect() {}
}

/// Returns a backend whose every connection attempt adds its channel to
/// [channels].
FletBackend _backend(List<_Channel> channels) => FletBackend(
      pageUri: Uri.parse("mock"),
      assetsDir: "",
      extensions: [],
      multiView: false,
      channelBuilder: ({
        required FletBackendChannelOnPacketCallback onPacket,
        required FletBackendChannelOnDisconnectCallback onDisconnect,
      }) {
        final channel = _Channel(onDisconnect, onPacket);
        channels.add(channel);
        return channel;
      },
    );

Future<void> _settle() => Future.delayed(const Duration(milliseconds: 100));

void main() {
  test('a disconnect reported twice by a channel reconnects once', () async {
    final channels = <_Channel>[];
    final backend = _backend(channels);
    await backend.connect();

    channels[0].onDisconnect();
    channels[0].onDisconnect();
    await _settle();

    // The first connection plus exactly one reconnect.
    expect(channels, hasLength(2));

    backend.dispose();
  });

  test('a disconnect from a replaced channel does not reconnect', () async {
    final channels = <_Channel>[];
    final backend = _backend(channels);
    await backend.connect();
    channels[0].onDisconnect();
    await _settle();
    expect(channels, hasLength(2));

    channels[0].onDisconnect();
    await _settle();
    expect(channels, hasLength(2));

    // The current channel still reconnects.
    channels[1].onDisconnect();
    await _settle();
    expect(channels, hasLength(3));

    backend.dispose();
  });

  testWidgets('an equal replacement takes over the mounted text listener',
      (tester) async {
    final backend = _backend([]);
    addTearDown(backend.dispose);

    /// Returns a fresh instance with the same properties as before.
    Control text() =>
        Control.fromMap({'_c': 'Text', '_i': 10, 'value': 'QUEUE:1'}, backend);

    /// Rebuilds the same subtree with a different control.
    Future<void> mount(Control control) =>
        tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
            value: backend,
            child: MaterialApp(home: ControlWidget(control: control))));

    final first = text();
    await mount(first);
    final element = tester.element(find.text('QUEUE:1'));
    final next = text();
    expect(next, equals(first));
    expect(next, isNot(same(first)));
    await mount(next);
    expect(tester.element(find.text('QUEUE:1')), same(element));

    next.update({'value': 'QUEUE:2'}, shouldNotify: true);
    await tester.pump();
    expect(find.text('QUEUE:2'), findsOneWidget);

    // A notification from the detached instance must not reveal a silent edit.
    next.update({'value': 'QUEUE:3'});
    first.notify();
    await tester.pump();
    expect(find.text('QUEUE:2'), findsOneWidget);
    next.notify();
    await tester.pump();
    expect(tester.element(find.text('QUEUE:3')), same(element));
  });

  for (final (kind, reactive, immediate) in [
    ('component', true, false),
    ('component patched before the first frame', true, true),
    ('plain text', false, false),
  ]) {
    testWidgets('$kind keeps updating after two reconnects', (tester) async {
      final channels = <_Channel>[];
      final backend = _backend(channels);
      addTearDown(backend.dispose);

      /// Replays a full page snapshot, including the current text.
      void register(int value) {
        final text = {'_c': 'Text', '_i': 10, 'value': 'QUEUE:$value'};
        channels.last.receive(MessageAction.registerClient, {
          'session_id': 'session',
          'page_patch': {
            '_c': 'Page',
            '_i': 1,
            'views': [
              {
                '_c': 'View',
                '_i': 3,
                'route': '/',
                'controls':
                    reactive ? {'_c': 'C', '_i': 9, '_b': text} : [text],
              },
            ],
            '_overlay': {'_c': 'Overlay', '_i': 2, 'controls': []},
            '_dialogs': {'_c': 'Dialogs', '_i': 4, 'controls': []},
          },
          'error': '',
        });
      }

      /// Targets the component body or the plain text itself, as Python does.
      void patch(int value) =>
          channels.last.receive(MessageAction.patchControl, {
            'id': reactive ? 9 : 10,
            'patch': [
              if (reactive)
                [
                  0,
                  {
                    '_b': [1]
                  }
                ]
              else
                [0],
              [0, reactive ? 1 : 0, 'value', 'QUEUE:$value'],
            ],
          });

      await backend.connect();
      register(1);
      await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
          value: backend, child: ControlWidget(control: backend.page)));
      await tester.pumpAndSettle();
      expect(find.text('QUEUE:1'), findsOneWidget);
      for (final value in [1, 3]) {
        final channel = channels.last;
        channel.onDisconnect();
        await tester
            .pump(Duration(milliseconds: channel.defaultReconnectIntervalMs));
        expect(channels.last, isNot(same(channel)));
        register(value);
        if (!immediate) {
          await tester.pumpAndSettle();
          await tester.pump(const Duration(milliseconds: 120));
        }
        patch(value + 1);
        await tester.pumpAndSettle();
        expect(find.text('QUEUE:${value + 1}'), findsOneWidget);
        await tester.pump(const Duration(milliseconds: 350));
        patch(value + 2);
        await tester.pump();
        expect(find.text('QUEUE:${value + 2}'), findsOneWidget);
      }
      expect(channels, hasLength(3));
    });
  }
}
