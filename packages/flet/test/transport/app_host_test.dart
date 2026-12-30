import 'package:flet/flet.dart';
import 'package:flutter_test/flutter_test.dart';

class _Host extends FletAppHost {
  bool answers = true;
  final errors = <String>[];
  final output = <(String, bool)>[];
  final requests = <(int, String, dynamic)>[];

  @override
  void onError(String message) => errors.add(message);

  @override
  void onPythonOutput(String text, bool isStderr) =>
      output.add((text, isStderr));

  @override
  bool get handlesRequests => answers;

  @override
  void onRequest(int id, String name, dynamic args) =>
      requests.add((id, name, args));
}

FletBackend _backend(
    {FletAppHost? host,
    FletAppErrorsHandler? errors,
    String? storagePrefix,
    int? fileStorageQuota,
    bool? isolated}) {
  final backend = FletBackend(
      pageUri: Uri.parse("mock"),
      assetsDir: "",
      extensions: [],
      multiView: false,
      host: host,
      errorsHandler: errors,
      storagePrefix: storagePrefix,
      fileStorageQuota: fileStorageQuota,
      isolated: isolated);
  addTearDown(backend.dispose);
  return backend;
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test("an app with a host is embedded, without a parent backend", () {
    expect(_backend(host: _Host()).isEmbedded, isTrue);
    expect(_backend().isEmbedded, isFalse);
  });

  test("an app with a host has an embedded app's storage limits", () {
    final app =
        _backend(host: _Host(), storagePrefix: "app.1.", isolated: true);
    expect(app.storagePrefix, "app.1.");
    expect(app.isolated, isTrue);
    expect(app.fileStorageQuota, FletBackend.defaultEmbeddedFileStorageQuota);
    expect(app.sharedPreferencesQuota,
        FletBackend.defaultEmbeddedSharedPreferencesQuota);
    expect(_backend(host: _Host(), fileStorageQuota: 5).fileStorageQuota, 5);
    // A top-level app still has none.
    expect(_backend().fileStorageQuota, isNull);
    expect(_backend().sharedPreferencesQuota, isNull);
  });

  test("errors go to the host", () {
    final host = _Host();
    final errors = FletAppErrorsHandler();
    _backend(host: host, errors: errors);
    errors.onError("boom");
    expect(host.errors, ["boom"]);
  });

  test("requests go to the host and come back with its answer", () async {
    final host = _Host();
    final app = _backend(host: host);
    final reply = app.requestHost("oauth", {"provider": "google"});
    final (id, name, args) = host.requests.single;
    expect(name, "oauth");
    expect(args, {"provider": "google"});
    expect(app.completeHostRequest(id, {"result": 1}), isTrue);
    expect(await reply, {"result": 1});

    host.answers = false;
    expect(
        (await app.requestHost("oauth", null))["error"]["kind"], "unhandled");
    expect((await _backend().requestHost("oauth", null))["error"]["kind"],
        "not_embedded");
  });
}
