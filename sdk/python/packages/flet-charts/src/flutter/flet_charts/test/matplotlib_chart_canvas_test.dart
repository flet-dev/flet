import 'package:flet/flet.dart';
import 'package:flet_charts/src/matplotlib_chart_canvas.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
// ignore: depend_on_referenced_packages
import 'package:provider/provider.dart';

class _EventBackend extends FletBackend {
  _EventBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [],
            multiView: false);

  final resizes = <Size>[];

  @override
  void triggerControlEvent(Control control, String eventName, [dynamic data]) {
    if (eventName == 'resize') {
      resizes.add(Size(data['w'] as double, data['h'] as double));
    }
  }
}

typedef _Wrap = Widget Function(Widget chart);

void main() {
  const surface = Size(800, 600);
  // 2:1, so a derived dimension is easy to tell from the 4:3 default.
  const figure = {'width': 600.0, 'height': 300.0};

  final cases = <String, (_Wrap, Map<String, double>?, Size)>{
    'tight': (
      (c) => Center(child: SizedBox(width: 400, height: 300, child: c)),
      figure,
      const Size(400, 300),
    ),
    'loose bounded': ((c) => Center(child: c), figure, surface),
    'expanded in Column': (
      (c) => Column(children: [Expanded(child: c)]),
      figure,
      surface,
    ),
    'unbounded height (Column)': (
      (c) => Column(children: [c]),
      figure,
      const Size(800, 400),
    ),
    'unbounded height (scroll view)': (
      (c) => SingleChildScrollView(child: c),
      figure,
      const Size(800, 400),
    ),
    'unbounded width (Row)': (
      (c) => SizedBox(height: 200, child: Row(children: [c])),
      figure,
      const Size(400, 200),
    ),
    'both unbounded': (
      (c) => Column(children: [
            Row(children: [c])
          ]),
      figure,
      const Size(600, 300),
    ),
    'unbounded height, no figure size': (
      (c) => Column(children: [c]),
      null,
      const Size(800, 600),
    ),
  };

  for (final MapEntry(key: name, value: (wrap, figureSize, expected))
      in cases.entries) {
    testWidgets('MatplotlibChartCanvas size: $name', (tester) async {
      addTearDown(() => tester.binding.setSurfaceSize(null));
      await tester.binding.setSurfaceSize(surface);

      final backend = _EventBackend();
      final control = Control(
          id: 1,
          type: 'MatplotlibChartCanvas',
          properties: {
            'on_resize': true,
            if (figureSize != null) '_internals': {'figure_size': figureSize},
          },
          backend: backend);

      await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
          value: backend,
          child: MaterialApp(
              home: Scaffold(
                  body:
                      wrap(MatplotlibChartCanvasControl(control: control))))));
      await tester.pump();

      expect(tester.takeException(), isNull);
      final painted = tester.getSize(find.descendant(
          of: find.byType(MatplotlibChartCanvasControl),
          matching: find.byType(CustomPaint)));
      expect(painted, expected);
      expect(backend.resizes, isNotEmpty);
      expect(backend.resizes.last.isFinite, isTrue,
          reason: 'reported ${backend.resizes.last}');
      expect(backend.resizes.last, expected);
    });
  }
}
