import 'package:cupertino_ui/cupertino_ui.dart';
import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

class _TestBackend extends FletBackend {
  _TestBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [FletCoreExtension()],
            multiView: false);
}

const _surfaceSize = Size(400, 800);

/// Opens a `CupertinoBottomSheet` (id 1) with [props] and returns it.
Future<Control> _pumpSheet(
    WidgetTester tester, _TestBackend backend, Map<String, dynamic> props,
    {bool dark = false}) async {
  tester.view.devicePixelRatio = 1.0;
  tester.view.physicalSize = _surfaceSize;
  addTearDown(tester.view.reset);

  final sheet = Control.fromMap(
      {'_c': 'CupertinoBottomSheet', '_i': 1, 'open': true, ...props}, backend);
  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
    value: backend,
    child: MaterialApp(
      theme: ThemeData(brightness: dark ? Brightness.dark : Brightness.light),
      home: Scaffold(
        body: Stack(children: [
          const Center(child: Text('Page content')),
          ControlWidget(control: sheet),
        ]),
      ),
    ),
  ));
  await tester.pumpAndSettle();
  return sheet;
}

/// Finds a [DecoratedBox] that paints a background color.
final _background = find.byWidgetPredicate((widget) =>
    widget is DecoratedBox &&
    widget.decoration is BoxDecoration &&
    (widget.decoration as BoxDecoration).color != null);

/// The sheet's background, the nearest colored [DecoratedBox] above [finder].
Finder _sheetOf(Finder finder) =>
    find.ancestor(of: finder, matching: _background).first;

/// The color of the sheet background [sheet].
Color? _colorOf(WidgetTester tester, Finder sheet) =>
    (tester.widget<DecoratedBox>(sheet).decoration as BoxDecoration).color;

const _datePicker = {'_c': 'CupertinoDatePicker', '_i': 2};

void main() {
  late _TestBackend backend;
  setUp(() => backend = _TestBackend());

  testWidgets('CupertinoBottomSheet shows its content as it is by default',
      (tester) async {
    await _pumpSheet(tester, backend, {
      'content': {'_c': 'Text', '_i': 2, 'value': 'Sheet content'},
    });

    expect(tester.takeException(), isNull);
    expect(find.text('Sheet content'), findsOneWidget);
    expect(find.ancestor(of: find.text('Sheet content'), matching: _background),
        findsNothing);
  });

  for (final modal in [false, true]) {
    testWidgets('CupertinoActionSheet margin respects modal=$modal',
        (tester) async {
      await _pumpSheet(tester, backend, {
        'modal': modal,
        'content': {
          '_c': 'CupertinoActionSheet',
          '_i': 2,
          'actions': [
            {'_c': 'CupertinoActionSheetAction', '_i': 3, 'content': 'Proceed'},
          ],
        },
      });

      final action = find.text('Proceed');
      await tester.tapAt(Offset(2, tester.getCenter(action).dy));
      await tester.pumpAndSettle();

      expect(action, modal ? findsOneWidget : findsNothing);
    });
  }

  testWidgets(
      'CupertinoBottomSheet places a picker on a sheet of the given height',
      (tester) async {
    await _pumpSheet(tester, backend, {'height': 216, 'content': _datePicker});

    expect(tester.takeException(), isNull);
    final sheet = _sheetOf(find.byType(CupertinoDatePicker));
    expect(tester.getSize(sheet).height, 216);
    expect(tester.getRect(sheet).bottom, _surfaceSize.height);
    expect(_colorOf(tester, sheet), isSameColorAs(CupertinoColors.white));
  });

  testWidgets(
      'CupertinoBottomSheet places any content on a sheet, such as a picker '
      'under a toolbar', (tester) async {
    await _pumpSheet(tester, backend, {
      'height': 260,
      'content': {
        '_c': 'Column',
        '_i': 3,
        '_internals': {'host_expanded': true},
        'spacing': 0,
        'controls': [
          {'_c': 'Text', '_i': 4, 'value': 'Done'},
          {..._datePicker, 'expand': true},
        ],
      },
    });

    expect(tester.takeException(), isNull);
    final sheet = _sheetOf(find.byType(CupertinoDatePicker));
    expect(tester.getSize(sheet).height, 260);
    expect(tester.getRect(_sheetOf(find.text('Done'))), tester.getRect(sheet));
    expect(
        tester.getSize(find.byType(CupertinoDatePicker)).height, lessThan(260));
  });

  testWidgets('CupertinoBottomSheet applies padding and bgcolor',
      (tester) async {
    await _pumpSheet(tester, backend, {
      'height': 216,
      'padding': {'left': 0, 'top': 20, 'right': 0, 'bottom': 0},
      'bgcolor': 'red',
      'content': _datePicker,
    });

    final sheet = _sheetOf(find.byType(CupertinoDatePicker));
    expect(_colorOf(tester, sheet), Colors.red);
    expect(tester.getTopLeft(find.byType(CupertinoDatePicker)).dy,
        tester.getTopLeft(sheet).dy + 20);
  });

  testWidgets('CupertinoBottomSheet applies changes while it is open',
      (tester) async {
    final control = await _pumpSheet(
        tester, backend, {'height': 216, 'content': _datePicker});

    control.update({'height': 300, 'bgcolor': 'blue'}, shouldNotify: true);
    await tester.pumpAndSettle();

    final sheet = _sheetOf(find.byType(CupertinoDatePicker));
    expect(tester.getSize(sheet).height, 300);
    expect(_colorOf(tester, sheet), Colors.blue);
  });

  testWidgets('CupertinoBottomSheet uses its enclosing container color scheme',
      (tester) async {
    final container = Control.fromMap({
      '_c': 'Container',
      '_i': 3,
      'theme': {
        'color_scheme': {'primary': '#12ab34'},
      },
      'content': {
        '_c': 'CupertinoBottomSheet',
        '_i': 1,
        'open': true,
        'height': 216,
        'bgcolor': 'primary',
        'content': _datePicker,
      },
    }, backend);
    await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: backend,
      child:
          MaterialApp(home: Scaffold(body: ControlWidget(control: container))),
    ));
    await tester.pumpAndSettle();

    final sheet = _sheetOf(find.byType(CupertinoDatePicker));
    expect(_colorOf(tester, sheet), isSameColorAs(const Color(0xff12ab34)));
  });

  testWidgets('CupertinoBottomSheet keeps the sheet above the keyboard',
      (tester) async {
    await _pumpSheet(tester, backend, {'height': 216, 'content': _datePicker});

    tester.view.viewInsets = const FakeViewPadding(bottom: 300);
    await tester.pumpAndSettle();

    final sheet = _sheetOf(find.byType(CupertinoDatePicker));
    expect(tester.getRect(sheet).bottom, _surfaceSize.height - 300);
  });

  testWidgets('CupertinoBottomSheet keeps its content in the bottom safe area',
      (tester) async {
    const safeArea = FakeViewPadding(bottom: 34);
    tester.view.padding = safeArea;
    tester.view.viewPadding = safeArea;
    await _pumpSheet(tester, backend, {'height': 216, 'content': _datePicker});

    final sheet = _sheetOf(find.byType(CupertinoDatePicker));
    expect(tester.getRect(sheet).bottom, _surfaceSize.height);
    expect(tester.getRect(find.byType(CupertinoDatePicker)).bottom,
        _surfaceSize.height - safeArea.bottom);
  });

  for (final bgcolor in [null, 'systemBackground']) {
    testWidgets(
        'CupertinoBottomSheet resolves its background in dark mode '
        '(bgcolor: $bgcolor)', (tester) async {
      await _pumpSheet(
          tester,
          backend,
          {
            'height': 216,
            if (bgcolor != null) 'bgcolor': bgcolor,
            'content': _datePicker,
          },
          dark: true);

      final color =
          _colorOf(tester, _sheetOf(find.byType(CupertinoDatePicker)));
      expect(color,
          isSameColorAs(CupertinoColors.systemBackground.darkElevatedColor));
    });
  }

  testWidgets(
      'CupertinoBottomSheet keeps a focused text field focused when the sheet '
      'properties change', (tester) async {
    final control = await _pumpSheet(tester, backend, {
      'content': {'_c': 'TextField', '_i': 2},
    });
    await tester.tap(find.byType(TextField));
    await tester.pump();
    final field = tester.state<EditableTextState>(find.byType(EditableText));
    expect(field.widget.focusNode.hasFocus, isTrue);

    // The first sheet property, then another one, then none.
    for (final props in [
      {'height': 216},
      {
        'padding': {'left': 8, 'top': 8, 'right': 8, 'bottom': 8}
      },
      {'height': null, 'padding': null},
    ]) {
      control.update(props, shouldNotify: true);
      await tester.pumpAndSettle();

      expect(tester.state<EditableTextState>(find.byType(EditableText)),
          same(field),
          reason: '$props');
      expect(field.widget.focusNode.hasFocus, isTrue, reason: '$props');
    }
  });

  testWidgets(
      'CupertinoBottomSheet draws Material ink above the sheet background',
      (tester) async {
    await _pumpSheet(tester, backend, {'height': 216, 'content': _datePicker});

    final ink = find
        .ancestor(
            of: find.byType(CupertinoDatePicker),
            matching: find.byType(Material))
        .first;
    expect(find.ancestor(of: ink, matching: _background), findsOneWidget);
  });
}
