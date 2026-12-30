import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  Widget host(String run, EmbeddedFletAppController controller,
          {Size size = const Size(393, 852)}) =>
      Directionality(
        textDirection: TextDirection.ltr,
        child: Center(
          child: SizedBox.fromSize(
            size: size,
            child: EmbeddedFletApp(
              key: ValueKey(run),
              controller: controller,
              url: "mock",
              storagePrefix: "app.1.",
              isolated: true,
            ),
          ),
        ),
      );

  testWidgets("a new key runs the app again under the same controller",
      (tester) async {
    tester.view.physicalSize = const Size(2400, 3000);
    addTearDown(tester.view.reset);
    final controller = EmbeddedFletAppController();
    FletBackend backend() =>
        FletBackend.of(tester.element(find.byType(ControlWidget).first));

    await tester.pumpWidget(host("1", controller));
    final first = backend();
    final firstState = tester.state(find.byType(FletApp));
    expect(first.isEmbedded, isTrue);
    expect(controller.describe()["status"], "ok");
    // The app's page is the box it is given, not the window.
    expect(controller.describe()["width"], 393);

    // Rebuilding with the same key keeps it.
    await tester.pumpWidget(host("1", controller, size: const Size(300, 600)));
    expect(tester.state(find.byType(FletApp)), same(firstState));

    await tester.pumpWidget(host("2", controller));
    expect(tester.state(find.byType(FletApp)), isNot(same(firstState)));
    expect(backend(), isNot(same(first)));
    // The outgoing app's dispose must not detach the new one.
    expect(controller.describe()["status"], "ok");

    await tester.pumpWidget(const SizedBox());
    expect(controller.describe()["status"], "error");
    expect((await controller.waitIdle())["status"], "error");
    expect(controller.completeHostRequest(1, {"result": 1}), isFalse);
    await tester.pump(const Duration(seconds: 5));
  });

  testWidgets("a request gets the host's answer, or why there is none",
      (tester) async {
    await tester.pumpWidget(Directionality(
      textDirection: TextDirection.ltr,
      child: EmbeddedFletApp(
        url: "mock",
        storagePrefix: "app.1.",
        isolated: true,
        onRequest: (name, args) async => switch (name) {
          "double" => (args as int) * 2,
          "ask" => throw const HostRequestRefused("The user said no."),
          "break" => throw StateError("broken"),
          "bare" => throw UnimplementedError(),
          _ => throw UnsupportedError("No '$name' here."),
        },
      ),
    ));
    final app =
        FletBackend.of(tester.element(find.byType(ControlWidget).first));
    Map error(String kind, String message) => {
          "error": {"kind": kind, "message": message}
        };
    expect(await app.requestHost("double", 4), {"result": 8});
    expect(await app.requestHost("ask", null),
        error("refused", "The user said no."));
    expect(await app.requestHost("break", null),
        error("failed", "Bad state: broken"));
    expect(await app.requestHost("other", null),
        error("unhandled", "No 'other' here."));
    expect(await app.requestHost("bare", null),
        error("unhandled", "The host app doesn't handle 'bare'."));

    await tester.pumpWidget(const SizedBox());
    await tester.pump(const Duration(seconds: 5));
  });
}
