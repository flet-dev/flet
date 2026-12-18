import 'dart:math' as math;

import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/controls/dropdown.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

class _TestBackend extends FletBackend {
  _TestBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [],
            multiView: false);
}

void main() {
  for (final wrap in [false, true]) {
    testWidgets('Dropdown width in a stretch-aligned Column with wrap=$wrap',
        (tester) async {
      final backend = _TestBackend();
      final column = Control.fromMap({
        '_c': 'Column',
        '_i': 1,
        'wrap': wrap,
        'horizontal_alignment': 'stretch',
        'controls': [
          {'_c': 'Dropdown', '_i': 2, 'options': []},
        ],
      }, backend);
      await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
        value: backend,
        child: MaterialApp(
          home: Scaffold(
            body: SizedBox(width: 400, child: ControlWidget(control: column)),
          ),
        ),
      ));

      expect(tester.takeException(), isNull);
      final fieldWidth = tester.getSize(find.byType(TextField)).width;
      expect(fieldWidth, wrap ? lessThan(400) : equals(400));
    });
  }

  testWidgets('Dropdown.expanded_insets is applied when expand is set',
      (tester) async {
    final backend = _TestBackend();
    final control = Control(
        id: 1,
        type: 'Dropdown',
        properties: {
          'expand': 1,
          'expanded_insets': {
            'left': 40.0,
            'top': 0.0,
            'right': 40.0,
            'bottom': 0.0
          },
          'options': [],
        },
        backend: backend);

    await tester.pumpWidget(
        MaterialApp(home: Scaffold(body: DropdownControl(control: control))));

    expect(tester.takeException(), isNull);
    final menu =
        tester.widget<DropdownMenu<String>>(find.byType(DropdownMenu<String>));
    expect(menu.expandedInsets, const EdgeInsets.fromLTRB(40, 0, 40, 0));
  });

  testWidgets(
      'Dropdown falls back to zero insets when expand is set without expanded_insets',
      (tester) async {
    final backend = _TestBackend();
    final control = Control(
        id: 1,
        type: 'Dropdown',
        properties: {
          'expand': 1,
          'options': [],
        },
        backend: backend);

    await tester.pumpWidget(
        MaterialApp(home: Scaffold(body: DropdownControl(control: control))));

    expect(tester.takeException(), isNull);
    final menu =
        tester.widget<DropdownMenu<String>>(find.byType(DropdownMenu<String>));
    expect(menu.expandedInsets, EdgeInsets.zero);
  });

  testWidgets('Dropdown has null expandedInsets when not expanded',
      (tester) async {
    final backend = _TestBackend();
    final control = Control(
        id: 1,
        type: 'Dropdown',
        properties: {
          'expanded_insets': {
            'left': 40.0,
            'top': 0.0,
            'right': 40.0,
            'bottom': 0.0
          },
          'options': [],
        },
        backend: backend);

    await tester.pumpWidget(
        MaterialApp(home: Scaffold(body: DropdownControl(control: control))));

    expect(tester.takeException(), isNull);
    final menu =
        tester.widget<DropdownMenu<String>>(find.byType(DropdownMenu<String>));
    expect(menu.expandedInsets, isNull);
  });

  testWidgets(
      'Dropdown.text_input_action NEXT moves focus from an editable '
      'dropdown', (tester) async {
    final backend = _TestBackend();
    final control = Control(
        id: 1,
        type: 'Dropdown',
        properties: {
          'editable': true,
          'text_input_action': 'next',
          'options': [],
        },
        backend: backend);
    final next = FocusNode();
    addTearDown(next.dispose);
    await tester.pumpWidget(MaterialApp(
        home: Scaffold(
            body: Column(children: [
      DropdownControl(control: control),
      TextField(focusNode: next),
    ]))));

    expect(
        tester
            .widget<TextField>(find.descendant(
                of: find.byType(DropdownMenu<String>),
                matching: find.byType(TextField)))
            .textInputAction,
        TextInputAction.next);

    await tester.tap(find.byType(DropdownMenu<String>));
    await tester.pumpAndSettle();
    await tester.testTextInput.receiveAction(TextInputAction.next);
    await tester.pumpAndSettle();
    expect(next.hasFocus, isTrue);
  });

  group('Dropdown sizing', () {
    for (final height in [24.0, 40.0, 56.0, 96.0]) {
      testWidgets('height $height sizes the field and centers the arrow',
          (tester) async {
        final dropdowns = await _pumpDropdowns(tester, [
          {},
          {'height': height},
        ]);
        final field = _fieldRect(tester, dropdowns[1]);
        expect(field.height, height);
        final arrow = tester.getRect(find
            .descendant(of: dropdowns[1], matching: find.byType(IconButton))
            .first);
        expect(arrow.center.dy, field.center.dy);
        expect(arrow.top, greaterThanOrEqualTo(field.top));
        expect(arrow.bottom, lessThanOrEqualTo(field.bottom));
        // The arrow icon isn't squeezed: it's 18 (dense, below 48) or 24
        // tall, or as tall as the 4px-inset button of a 24px field.
        final icon = tester.getSize(find
            .descendant(of: dropdowns[1], matching: find.byType(Icon))
            .first);
        expect(icon.height, math.min(height < 48 ? 18.0 : 24.0, height - 8));
        // The height doesn't change the width.
        expect(tester.getSize(dropdowns[1]).width,
            tester.getSize(dropdowns[0]).width);
      });
    }

    testWidgets('a custom trailing_icon keeps its size in a short field',
        (tester) async {
      final dropdowns = await _pumpDropdowns(tester, [
        {
          'height': 24.0,
          'trailing_icon': {
            '_c': 'Container',
            '_i': 900,
            'width': 20.0,
            'height': 10.0,
            'bgcolor': '#00ff00',
          },
        },
      ]);
      final field = _fieldRect(tester, dropdowns[0]);
      final icon = tester.getRect(find
          .descendant(of: dropdowns[0], matching: find.byType(ControlWidget))
          .first);
      expect(icon.size, const Size(20, 10));
      expect(icon.center.dy, field.center.dy);
      expect(field.contains(icon.topLeft) && field.contains(icon.bottomRight),
          isTrue);
    });

    testWidgets('helper text goes below a field of the given height',
        (tester) async {
      final dropdowns = await _pumpDropdowns(tester, [
        {'height': 40.0, 'helper_text': 'Helper'},
      ]);
      expect(_fieldRect(tester, dropdowns[0]).height, 40);
      expect(tester.getSize(dropdowns[0]).height, greaterThan(40));
    });

    for (final density in [VisualDensity.standard, VisualDensity.compact]) {
      testWidgets('dense matches a dense TextField at $density',
          (tester) async {
        final theme = ThemeData(visualDensity: density);
        final dropdowns = await _pumpDropdowns(
            tester,
            [
              {'dense': true},
            ],
            theme: theme,
            extra: const TextField(
                decoration: InputDecoration(
                    isDense: true, border: OutlineInputBorder())));
        final textField = tester.getSize(find.byType(InputDecorator).last);
        expect(_fieldRect(tester, dropdowns[0]).height, textField.height);
        expect(textField.height,
            lessThan(density == VisualDensity.compact ? 48 : 56));
      });
    }

    for (final (props, menuSize) in [
      // Three options need 160 of the 200 allowed.
      ({'menu_height': 200.0, 'bgcolor': '#ffeeee'}, const Size(212.8, 160)),
      ({'menu_width': 120.0}, const Size(120, 160)),
      ({'menu_width': 320.0}, const Size(320, 160)),
    ]) {
      testWidgets('menu with $props is $menuSize', (tester) async {
        await _pumpDropdowns(tester, [props]);
        await tester.tap(find.byType(TextField).first);
        await tester.pumpAndSettle();
        final item = find.widgetWithText(MenuItemButton, 'Option 0').last;
        final panel = find
            .ancestor(of: item, matching: find.byType(ConstrainedBox))
            .evaluate()
            .map((e) => tester.getSize(find.byWidget(e.widget).first))
            .where((size) => size.width < 800)
            .reduce((a, b) => a.height >= b.height ? a : b);
        expect(panel.width, closeTo(menuSize.width, 0.1));
        expect(panel.height, menuSize.height);
      });
    }

    testWidgets('a styled menu is as wide as the field on desktop',
        variant: TargetPlatformVariant.only(TargetPlatform.macOS),
        (tester) async {
      final dropdowns = await _pumpDropdowns(tester, [
        {'width': 200.0, 'menu_height': 300.0, 'bgcolor': '#ffeeee'}
      ]);
      expect(_fieldRect(tester, dropdowns[0]).width, 200);
      await tester.tap(find.byType(TextField).first);
      await tester.pumpAndSettle();
      // Three options at the standard density, as in an unstyled menu.
      expect(_menuSize(tester), const Size(200, 160));
    });

    for (final (props, menuSize) in [
      ({'menu_width': 240.0}, const Size(240, 100)),
      ({'menu_height': 80.0}, const Size(150, 80)),
    ]) {
      testWidgets('$props keeps the other limit of menu_style.max_size',
          (tester) async {
        await _pumpDropdowns(tester, [
          {
            'menu_style': {
              'max_size': {'width': 150.0, 'height': 100.0}
            },
            ...props,
          }
        ]);
        await tester.tap(find.byType(TextField).first);
        await tester.pumpAndSettle();
        expect(_menuSize(tester), menuSize);
      });
    }

    for (final change in [
      {'dense': true},
      {'height': 40.0},
      {'animate_size': 200},
    ]) {
      testWidgets('setting $change keeps the typed text and the open menu',
          (tester) async {
        final dropdowns = await _pumpDropdowns(tester, [
          {'editable': true, 'value': 'k0'},
        ]);
        await tester.tap(find.byType(TextField).first);
        await tester.pumpAndSettle();
        await tester.enterText(find.byType(TextField).first, 'edited');
        await tester.pumpAndSettle();
        expect(_menuSize(tester).height, 160);

        _controlOf(tester, dropdowns[0]).updateProperties(
            Map<String, dynamic>.of(change),
            python: false,
            notify: true);
        await tester.pumpAndSettle();
        expect(
            tester
                .widget<TextField>(find.byType(TextField).first)
                .controller!
                .text,
            'edited');
        expect(_menuSize(tester).height, 160);
      });
    }

    testWidgets('animate_size animates the width and height of the field',
        (tester) async {
      final dropdowns = await _pumpDropdowns(tester, [
        {'animate_size': 200, 'width': 200.0, 'height': 40.0},
      ]);
      expect(_fieldRect(tester, dropdowns[0]).size, const Size(200, 40));

      _controlOf(tester, dropdowns[0]).updateProperties(
          {'width': 300.0, 'height': 80.0},
          python: false, notify: true);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(_fieldRect(tester, dropdowns[0]).size, const Size(250, 60));
      await tester.pumpAndSettle();
      expect(_fieldRect(tester, dropdowns[0]).size, const Size(300, 80));
    });

    testWidgets('turning animate_size off ends a running animation',
        (tester) async {
      final dropdowns = await _pumpDropdowns(tester, [
        {'animate_size': 200, 'width': 200.0},
      ]);

      _controlOf(tester, dropdowns[0])
          .updateProperties({'width': 300.0}, python: false, notify: true);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(_fieldRect(tester, dropdowns[0]).width, 250);

      _controlOf(tester, dropdowns[0]).updateProperties({'animate_size': null},
          python: false, notify: true);
      await tester.pump();
      expect(_fieldRect(tester, dropdowns[0]).width, 300);

      // Turned back on before the first animation would have ended, it
      // doesn't resume that animation.
      await tester.pump(const Duration(milliseconds: 25));
      _controlOf(tester, dropdowns[0])
          .updateProperties({'animate_size': 200}, python: false, notify: true);
      await tester.pump();
      expect(_fieldRect(tester, dropdowns[0]).width, 300);
      await tester.pump(const Duration(milliseconds: 50));
      expect(_fieldRect(tester, dropdowns[0]).width, 300);

      // A later change animates from the size shown.
      _controlOf(tester, dropdowns[0])
          .updateProperties({'width': 400.0}, python: false, notify: true);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(_fieldRect(tester, dropdowns[0]).width, 350);
      await tester.pumpAndSettle();
      expect(_fieldRect(tester, dropdowns[0]).width, 400);
    });

    testWidgets('expand in a Column keeps the width, and animates it',
        (tester) async {
      final backend = FletBackend(
          pageUri: Uri.parse('http://localhost'),
          assetsDir: '',
          extensions: [FletCoreExtension()],
          multiView: false);
      final column = Control.fromMap({
        '_c': 'Column',
        '_i': 1,
        'controls': [
          {
            '_c': 'Dropdown',
            '_i': 2,
            '_internals': {
              'skip_properties': ['width', 'height']
            },
            'width': 200.0,
            'expand': 1,
            'animate_size': 200,
            'options': [],
          },
        ],
      }, backend);
      await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
        value: backend,
        child: MaterialApp(
          home: Scaffold(
            body: SizedBox(width: 400, child: ControlWidget(control: column)),
          ),
        ),
      ));
      expect(tester.takeException(), isNull);
      double width() => tester.getSize(find.byType(TextField)).width;
      expect(width(), 200);

      column
          .children('controls')
          .first
          .updateProperties({'width': 300.0}, python: false, notify: true);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(width(), 250);
      await tester.pumpAndSettle();
      expect(width(), 300);
    });

    testWidgets('animate_size animates a field without width and height',
        (tester) async {
      final dropdowns = await _pumpDropdowns(tester, [
        {'animate_size': 200},
      ]);
      double height() => tester.getSize(dropdowns[0]).height;
      expect(height(), 56);

      _controlOf(tester, dropdowns[0])
          .updateProperties({'dense': true}, python: false, notify: true);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(height(), 52);
      await tester.pumpAndSettle();
      expect(height(), 48);
    });

    testWidgets('height keeps the horizontal padding of the app theme',
        (tester) async {
      final dropdowns = await _pumpDropdowns(
          tester,
          [
            {'height': 64.0, 'value': 'k0'},
          ],
          theme: ThemeData(
              inputDecorationTheme: const InputDecorationThemeData(
                  contentPadding:
                      EdgeInsets.symmetric(horizontal: 32, vertical: 20))));
      final field = _fieldRect(tester, dropdowns[0]);
      final text = tester.getRect(find
          .descendant(of: dropdowns[0], matching: find.byType(EditableText))
          .first);
      // 32, and the 4 an outline border adds before the text.
      expect(text.left - field.left, 36);
      expect(text.center.dy, field.center.dy);
      expect(field.height, 64);
    });
  });
}

/// The size of the open menu.
Size _menuSize(WidgetTester tester) => tester.getSize(find
    .ancestor(
        of: find.widgetWithText(MenuItemButton, 'Option 0').last,
        matching: find.byType(Material))
    .first);

/// The control behind [dropdown].
Control _controlOf(WidgetTester tester, Finder dropdown) =>
    tester.widget<DropdownControl>(dropdown).control;

/// The rectangle the field's border is drawn in, which a field can paint
/// smaller than its layout box.
Rect _fieldRect(WidgetTester tester, Finder dropdown) => tester.getRect(find
    .descendant(
        of: dropdown,
        matching: find.byWidgetPredicate(
            (w) => w.runtimeType.toString() == '_BorderContainer'))
    .first);

/// Pumps a column of dropdowns with three options each, one per entry of
/// [props], followed by [extra], and returns a finder for each dropdown.
Future<List<Finder>> _pumpDropdowns(
    WidgetTester tester, List<Map<String, dynamic>> props,
    {ThemeData? theme, Widget? extra}) async {
  await tester.binding.setSurfaceSize(const Size(800, 800));
  addTearDown(() => tester.binding.setSurfaceSize(null));
  final backend = FletBackend(
      pageUri: Uri.parse('http://localhost'),
      assetsDir: '',
      extensions: [FletCoreExtension()],
      multiView: false);
  final controls = [
    for (var i = 0; i < props.length; i++)
      Control.fromMap({
        '_c': 'Dropdown',
        '_i': 10 * (i + 1),
        // What Python's Dropdown sends: the field takes the height itself.
        '_internals': {
          'skip_properties': ['width', 'height']
        },
        'options': [
          for (var o = 0; o < 3; o++)
            {
              '_c': 'DropdownOption',
              '_i': 10 * (i + 1) + o + 1,
              'key': 'k$o',
              'text': 'Option $o'
            },
        ],
        ...props[i],
      }, backend),
  ];
  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: backend,
      child: MaterialApp(
          theme: theme,
          home: Scaffold(
              body: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                for (final c in controls) ControlWidget(control: c),
                if (extra != null) SizedBox(width: 200, child: extra),
              ])))));
  expect(tester.takeException(), isNull);
  return [
    for (final c in controls) find.byKey(ValueKey('control_${c.id}')),
  ];
}
