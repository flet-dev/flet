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
}
