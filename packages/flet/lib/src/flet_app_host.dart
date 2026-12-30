/// What an embedded [FletApp] tells the app it is shown in.
///
/// A `FletApp` control's host is the Flet app around it, which gets these as
/// events of the control. A Flutter app gives its own with
/// [EmbeddedFletApp]; the embedded app then has no parent backend.
abstract class FletAppHost {
  const FletAppHost();

  /// The app failed to start or crashed.
  void onError(String message);

  /// A line the app's Python printed.
  void onPythonOutput(String text, bool isStderr);

  /// Whether the host answers requests now; if not, a request fails at once
  /// as `unhandled`.
  bool get handlesRequests;

  /// The app asks the host to do [name] with [args] (`page.request_host()`).
  /// Answered with `FletBackend.completeHostRequest(id, reply)`.
  void onRequest(int id, String name, dynamic args);
}
