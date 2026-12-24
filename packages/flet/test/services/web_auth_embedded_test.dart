/// An embedded app (a `FletApp` control inside another Flet app) can't use
/// `WebAuth`: its host owns the sign-in callback. On Android and iOS that is
/// the app's callback scheme and its one pending native session, so
/// [WebAuthService] must refuse an embedded backend's calls before they reach
/// the native plugin, on every platform and not only on the web.
library;

import 'package:flet/flet.dart';
import 'package:flet/src/services/web_auth.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

const _nativeChannel = MethodChannel('dev.flet/web_auth');

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  final nativeCalls = <String>[];

  setUp(() {
    nativeCalls.clear();
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(_nativeChannel, (call) async {
      nativeCalls.add(call.method);
      if (call.method == "get_callback_scheme") {
        return "com.example.host.auth";
      }
      return {"callback_url": "com.example.host.auth://oauth_callback"};
    });
  });

  tearDown(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(_nativeChannel, null);
  });

  FletBackend backend({FletBackend? parent}) {
    final b = FletBackend(
      pageUri: Uri.parse("http://localhost"),
      assetsDir: "",
      extensions: [],
      multiView: false,
      controlId: parent != null ? 5 : null,
      parentFletBackend: parent,
    );
    addTearDown(b.dispose);
    return b;
  }

  Future<dynamic> invoke(FletBackend b, String name, [Map? args]) {
    final control = Control(id: 1, type: "WebAuth", properties: {}, backend: b);
    final service = WebAuthService(control: control)..init();
    addTearDown(service.dispose);
    return control.invokeMethod(name, args ?? {}, const Duration(seconds: 1));
  }

  group("embedded app", () {
    late FletBackend guest;

    setUp(() => guest = backend(parent: backend()));

    test("is embedded", () => expect(guest.isEmbedded, isTrue));

    test("authenticate is refused before the native session", () async {
      final result = await invoke(guest, "authenticate", {
        "url": "https://idp.example/authorize",
        "redirect_url": "com.example.host.auth://oauth_callback",
        "callback_scheme": "com.example.host.auth",
      });
      expect(result["error"], "unsupported_platform");
      expect(nativeCalls, isEmpty);
    });

    test("can't read the host's callback scheme", () async {
      final result = await invoke(guest, "resolve_mobile_callback_scheme");
      expect(result["error"], "unsupported_platform");
      expect(nativeCalls, isEmpty);
    });

    test("can't cancel the host's sign-in", () async {
      expect(await invoke(guest, "cancel"), isNull);
      expect(nativeCalls, isEmpty);
    });
  });

  test("a top-level app reaches the native session", () async {
    final host = backend();
    expect(host.isEmbedded, isFalse);
    await invoke(host, "cancel");
    expect(nativeCalls, ["cancel"]);
  });
}
