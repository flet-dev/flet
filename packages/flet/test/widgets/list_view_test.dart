import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

/// Records the events controls send to Python, with their data.
class _EventBackend extends FletBackend {
  _EventBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [FletCoreExtension()],
            multiView: false);

  final events = <(String, dynamic)>[];

  @override
  void triggerControlEvent(Control control, String eventName, [dynamic data]) {
    events.add((eventName, data));
  }
}

/// A `Container` of the given [height] that shows `Item <n>`.
Map<String, dynamic> _item(int n, {double height = 50}) => {
      '_c': 'Container',
      '_i': 100 + n * 2,
      'height': height,
      'content': {'_c': 'Text', '_i': 101 + n * 2, 'value': 'Item $n'},
    };

/// Shows a list control of [type], `ReorderableListView` unless given, with
/// three 50-pixel items and the extra [props], and returns the backend that
/// records its events.
Future<_EventBackend> _pumpList(WidgetTester tester,
    {String type = 'ReorderableListView',
    Map<String, dynamic> props = const {}}) async {
  final backend = _EventBackend();
  final list = Control.fromMap({
    '_c': type,
    '_i': 1,
    'on_reorder': true,
    'controls': [_item(0), _item(1), _item(2)],
    ...props,
  }, backend);
  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: backend,
      child: MaterialApp(home: Scaffold(body: ControlWidget(control: list)))));
  await tester.pumpAndSettle();
  return backend;
}

/// The top edge of the text of item [n].
double _top(WidgetTester tester, int n) =>
    tester.getTopLeft(find.text('Item $n')).dy;

void main() {
  for (final type in ['ListView', 'ReorderableListView']) {
    for (final onDemand in [true, false]) {
      testWidgets(
          '$type: item_extent wins over prototype_item '
          '(build_controls_on_demand=$onDemand)', (tester) async {
        await _pumpList(tester, type: type, props: {
          'item_extent': 60,
          'prototype_item': _item(9, height: 80),
          'build_controls_on_demand': onDemand,
        });

        expect(_top(tester, 1) - _top(tester, 0), 60);
        expect(tester.takeException(), isNull);
      });
    }
  }

  group('ReorderableListView', () {
    for (final onDemand in [true, false]) {
      group('build_controls_on_demand=$onDemand', () {
        testWidgets('puts spacing between items', (tester) async {
          await _pumpList(tester, props: {
            'spacing': 20,
            'build_controls_on_demand': onDemand,
          });

          expect(_top(tester, 1) - _top(tester, 0), 70);
          expect(_top(tester, 2) - _top(tester, 1), 70);
          expect(find.byType(Divider), findsNothing);
        });

        testWidgets('puts spacing between items in reverse', (tester) async {
          await _pumpList(tester, props: {
            'spacing': 20,
            'reverse': true,
            'build_controls_on_demand': onDemand,
          });

          expect(_top(tester, 0) - _top(tester, 1), 70);
          expect(_top(tester, 1) - _top(tester, 2), 70);
        });

        testWidgets('shows dividers of divider_thickness', (tester) async {
          await _pumpList(tester, props: {
            'spacing': 20,
            'divider_thickness': 3,
            'build_controls_on_demand': onDemand,
          });

          final dividers = tester.widgetList<Divider>(find.byType(Divider));
          expect(dividers, hasLength(2));
          for (final divider in dividers) {
            expect(divider.height, 20);
            expect(divider.thickness, 3);
          }
          expect(_top(tester, 1) - _top(tester, 0), 70);
        });

        testWidgets('sizes items by prototype_item', (tester) async {
          await _pumpList(tester, props: {
            'prototype_item': _item(9, height: 80),
            'build_controls_on_demand': onDemand,
          });

          expect(_top(tester, 1) - _top(tester, 0), 80);
          expect(tester.takeException(), isNull);
        });
      });
    }

    testWidgets('reports item indexes when reordering items with spacing',
        (tester) async {
      final backend = await _pumpList(tester, props: {'spacing': 20});

      // Long-press item 0 and drop it below item 2.
      final gesture = await tester.startGesture(
          tester.getCenter(find.text('Item 0')),
          kind: PointerDeviceKind.touch);
      await tester.pump(kLongPressTimeout + const Duration(milliseconds: 100));
      for (var i = 0; i < 10; i++) {
        await gesture.moveBy(const Offset(0, 20));
        await tester.pump(const Duration(milliseconds: 50));
      }
      await tester.pump(const Duration(milliseconds: 500));
      await gesture.up();
      await tester.pumpAndSettle();

      final reorders = backend.events.where((e) => e.$1 == 'reorder');
      expect(reorders.map((e) => e.$2), [
        {'old_index': 0, 'new_index': 2}
      ]);
      expect(_top(tester, 1) < _top(tester, 2), isTrue);
      expect(_top(tester, 2) < _top(tester, 0), isTrue);
      expect(_top(tester, 0) - _top(tester, 2), 70);
    });
  });
}
