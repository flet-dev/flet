import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

Future<Control> pumpScroll(
    WidgetTester tester, String type, Map<String, dynamic> options) async {
  final backend = FletBackend(
      pageUri: Uri.parse('http://localhost'),
      assetsDir: '',
      extensions: [FletCoreExtension()],
      multiView: false);
  final control = Control.fromMap({
    '_c': type,
    '_i': 1,
    'controls': [
      for (int i = 0; i < 60; i++)
        {'_c': 'Text', '_i': i + 2, 'value': 'Item $i', 'height': 40.0}
    ],
    ...options,
  }, backend);
  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: backend,
      child: MaterialApp(
          home: Scaffold(
              body: SizedBox(
                  width: 300,
                  height: 300,
                  child: ControlWidget(control: control))))));
  await tester.pumpAndSettle();
  return control;
}

void main() {
  for (final type in [
    'ListView',
    'GridView',
    'Column',
    'ReorderableListView'
  ]) {
    testWidgets('$type honors scroll options', (tester) async {
      await pumpScroll(tester, type, {
        if (type == 'Column') 'scroll': 'auto',
        if (type == 'GridView') 'runs_count': 2,
        'drag_devices': ['mouse', 'touch'],
        'scroll_physics': 'clamping',
        'drag_start_behavior': 'down'
      });
      final finder = find.byType(Scrollable).first;
      final scroll = tester.widget<Scrollable>(finder);
      expect(scroll.dragStartBehavior, DragStartBehavior.down);
      expect(tester.state<ScrollableState>(finder).position.physics,
          isA<ClampingScrollPhysics>());
      expect(ScrollConfiguration.of(tester.element(finder)).dragDevices,
          {PointerDeviceKind.mouse, PointerDeviceKind.touch});
      await tester.drag(finder, const Offset(0, -100),
          kind: PointerDeviceKind.mouse);
      await tester.pumpAndSettle();
      expect(tester.state<ScrollableState>(finder).position.pixels,
          greaterThan(0));
    });
  }

  testWidgets(
      'changing drag devices preserves the offset and restores defaults',
      (tester) async {
    final list = await pumpScroll(tester, 'ListView', {});
    final finder = find.byType(Scrollable).first;
    double offset() => tester.state<ScrollableState>(finder).position.pixels;

    Future<void> drag(PointerDeviceKind kind, {required bool moves}) async {
      final before = offset();
      await tester.drag(finder, const Offset(0, -100), kind: kind);
      await tester.pumpAndSettle();
      expect(offset(), moves ? greaterThan(before) : equals(before));
    }

    Future<void> setDevices(List<String>? devices) async {
      final before = offset();
      list.update({'drag_devices': devices}, shouldNotify: true);
      await tester.pumpAndSettle();
      expect(offset(), before);
    }

    await drag(PointerDeviceKind.mouse, moves: false);
    await drag(PointerDeviceKind.touch, moves: true);
    await setDevices(['mouse']);
    await drag(PointerDeviceKind.touch, moves: false);
    await drag(PointerDeviceKind.mouse, moves: true);
    await setDevices([]);
    await drag(PointerDeviceKind.mouse, moves: false);
    await drag(PointerDeviceKind.touch, moves: false);
    await setDevices(null);
    await drag(PointerDeviceKind.mouse, moves: false);
    await drag(PointerDeviceKind.touch, moves: true);
  });

  testWidgets('a non-scrolling column passes drag devices to its list',
      (tester) async {
    final column = await pumpScroll(tester, 'Column', {
      'drag_devices': ['mouse'],
      'controls': [
        {
          '_c': 'ListView',
          '_i': 2,
          'height': 200.0,
          'controls': [
            for (int i = 0; i < 40; i++)
              {'_c': 'Text', '_i': i + 3, 'value': 'Item $i', 'height': 40.0}
          ],
        }
      ],
    });
    final finder = find.byType(Scrollable);
    double offset() => tester.state<ScrollableState>(finder).position.pixels;
    Future<void> dragMouse() async {
      await tester.drag(finder, const Offset(0, -90),
          kind: PointerDeviceKind.mouse);
      await tester.pumpAndSettle();
    }

    await dragMouse();
    final first = offset();
    expect(first, greaterThan(0));

    final list = column.children('controls').single;
    list.update({'drag_devices': <String>[]}, shouldNotify: true);
    await tester.pumpAndSettle();
    await dragMouse();
    expect(offset(), first);

    list.update({'drag_devices': null}, shouldNotify: true);
    await tester.pumpAndSettle();
    await dragMouse();
    expect(offset(), greaterThan(first));

    final last = offset();
    column.update({'drag_devices': null}, shouldNotify: true);
    await tester.pumpAndSettle();
    await dragMouse();
    expect(offset(), last);
  });

  for (final entry in {
    'bouncing': BouncingScrollPhysics,
    'clamping': ClampingScrollPhysics,
    'always': AlwaysScrollableScrollPhysics,
    'never': NeverScrollableScrollPhysics,
    'page': PageScrollPhysics,
  }.entries) {
    testWidgets('ListView uses ${entry.key} physics', (tester) async {
      await pumpScroll(tester, 'ListView', {
        'scroll': 'auto',
        'scroll_physics': entry.key,
        'drag_devices': ['mouse'],
      });
      final finder = find.byType(Scrollable).first;
      final position = tester.state<ScrollableState>(finder).position;
      expect(position.physics.runtimeType, entry.value);
      expect(tester.widget<Scrollable>(finder).dragStartBehavior,
          DragStartBehavior.start);
      await tester.drag(finder, const Offset(0, -205),
          kind: PointerDeviceKind.mouse);
      await tester.pumpAndSettle();
      expect(position.pixels > 0, entry.key != 'never');
      if (entry.key == 'page') {
        expect(position.pixels % position.viewportDimension, closeTo(0, 0.01));
      }
    });
  }
}
