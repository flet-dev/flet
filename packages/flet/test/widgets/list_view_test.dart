import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter/foundation.dart';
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

/// The `ControlWidget` of the control with [id].
Finder _controlWidget(int id) => find.byWidgetPredicate(
    (widget) => widget is ControlWidget && widget.control.id == id);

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

        testWidgets('treats negative spacing as zero', (tester) async {
          await _pumpList(tester, props: {
            'spacing': -1,
            'divider_thickness': 3,
            'build_controls_on_demand': onDemand,
          });

          expect(_top(tester, 1) - _top(tester, 0), 50);
          expect(_top(tester, 2) - _top(tester, 1), 50);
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
      });
    }

    testWidgets('keeps the last control focused when a control is appended',
        (tester) async {
      final backend = await _pumpList(tester, props: {
        'spacing': 20,
        'controls': [
          _item(0),
          {'_c': 'TextField', '_i': 50},
        ],
      });
      await tester.tap(find.byType(TextField));
      await tester.pump();
      final field = tester.state<EditableTextState>(find.byType(EditableText));
      expect(field.widget.focusNode.hasFocus, isTrue);

      final list = tester.widget<ControlWidget>(_controlWidget(1)).control;
      list.applyPatch([
        [
          0,
          {
            'controls': [1]
          }
        ],
        [1, 1, 2, _item(2)],
      ], backend);
      await tester.pumpAndSettle();

      expect(find.text('Item 2'), findsOneWidget);
      expect(tester.state<EditableTextState>(find.byType(EditableText)),
          same(field));
      expect(field.widget.focusNode.hasFocus, isTrue);
    });

    for (final (from, to) in [(0, 20), (20, 0)]) {
      testWidgets(
          'keeps a control focused when spacing changes from $from to $to',
          (tester) async {
        await _pumpList(tester, props: {
          'spacing': from,
          'controls': [
            _item(0),
            {'_c': 'TextField', '_i': 50},
          ],
        });
        await tester.tap(find.byType(TextField));
        await tester.pump();
        final field =
            tester.state<EditableTextState>(find.byType(EditableText));
        expect(field.widget.focusNode.hasFocus, isTrue);

        tester
            .widget<ControlWidget>(_controlWidget(1))
            .control
            .update({'spacing': to}, shouldNotify: true);
        await tester.pumpAndSettle();

        expect(tester.state<EditableTextState>(find.byType(EditableText)),
            same(field));
        expect(field.widget.focusNode.hasFocus, isTrue);
        expect(
            find.byIcon(Icons.drag_handle),
            defaultTargetPlatform == TargetPlatform.macOS
                ? findsNWidgets(2)
                : findsNothing);
      },
          variant: const TargetPlatformVariant(
              {TargetPlatform.android, TargetPlatform.macOS}));
    }

    testWidgets('centers desktop drag handles on their controls, not the gaps',
        (tester) async {
      final backend = await _pumpList(tester, props: {
        'spacing': 40,
        'controls': [
          _item(0, height: 20),
          _item(1, height: 20),
          _item(2, height: 20),
        ],
      });

      final handles = find.byIcon(Icons.drag_handle);
      expect(handles, findsNWidgets(3));
      for (var n = 0; n < 3; n++) {
        expect(tester.getCenter(handles.at(n)).dy,
            tester.getCenter(_controlWidget(100 + n * 2)).dy);
      }

      // Drag item 0 by its handle below item 2.
      final gesture = await tester.startGesture(tester.getCenter(handles.at(0)),
          kind: PointerDeviceKind.mouse);
      for (var i = 0; i < 10; i++) {
        await gesture.moveBy(const Offset(0, 15));
        await tester.pump(const Duration(milliseconds: 50));
      }
      await tester.pump(const Duration(milliseconds: 500));
      await gesture.up();
      await tester.pumpAndSettle();

      expect(backend.events.where((e) => e.$1 == 'reorder').map((e) => e.$2), [
        {'old_index': 0, 'new_index': 2}
      ]);
    }, variant: TargetPlatformVariant.only(TargetPlatform.macOS));

    testWidgets('sizes items from a prototype_item with a drag handle',
        (tester) async {
      await _pumpList(tester, props: {
        'show_default_drag_handles': false,
        'prototype_item': {
          '_c': 'ReorderableDragHandle',
          '_i': 90,
          'content': _item(9, height: 80),
        },
      });

      expect(_top(tester, 1) - _top(tester, 0), 80);
      expect(_top(tester, 2) - _top(tester, 1), 80);
    });

    for (final spacing in [0, 20]) {
      testWidgets(
          'reports item indexes when reordering items with spacing '
          '$spacing', (tester) async {
        final backend = await _pumpList(tester, props: {'spacing': spacing});

        // Long-press item 0 and drop it below item 2.
        final gesture = await tester.startGesture(
            tester.getCenter(find.text('Item 0')),
            kind: PointerDeviceKind.touch);
        await tester
            .pump(kLongPressTimeout + const Duration(milliseconds: 100));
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
        expect(_top(tester, 0) - _top(tester, 2), 50 + spacing);
      });
    }
  });
}
