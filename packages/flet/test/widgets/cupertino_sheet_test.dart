import 'package:cupertino_ui/cupertino_ui.dart';
import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flet/src/widgets/animated_transition_page.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

/// A backend that applies control updates locally and records what would be
/// sent to Python, instead of sending it.
class _RecordingBackend extends FletBackend {
  _RecordingBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [FletCoreExtension()],
            multiView: false);

  final events = <String>[];
  final pythonUpdates = <Map<String, dynamic>>[];

  @override
  void updateControl(int id, Map<String, dynamic> props,
      {bool dart = true, bool python = true, bool notify = false}) {
    final control = controlsIndex.get(id);
    if (control == null) return;
    if (dart) control.update(props, shouldNotify: notify);
    if (python) pythonUpdates.add(props);
  }

  @override
  void triggerControlEventById(int controlId, String eventName,
      [dynamic eventData]) {
    events.add(eventName);
  }
}

/// How many views the test [Navigator] has, and whether the dialog controls
/// are mounted in the top one, as a Flet `View` mounts the page's dialogs.
typedef _Host = ({int views, bool dialogs});

const _surfaceSize = Size(400, 800);

/// Builds a `CupertinoSheet` control (id 2) with a `Text` content (id 3), a
/// closed second sheet (id 6) and a closed `SnackBar` (id 4), and pumps them
/// in the top view of a Flet-like [Navigator] that `host` describes.
Future<
        ({
          _RecordingBackend backend,
          Control sheet,
          Control secondSheet,
          Control snackBar,
          ValueNotifier<_Host> host,
          ValueNotifier<TextDirection> direction,
        })>
    _pumpSheet(WidgetTester tester,
        {Map<String, dynamic> props = const {}, bool dark = false}) async {
  tester.view.devicePixelRatio = 1.0;
  tester.view.physicalSize = _surfaceSize;
  addTearDown(tester.view.reset);

  final backend = _RecordingBackend();
  final sheet = Control.fromMap({
    '_c': 'CupertinoSheet',
    '_i': 2,
    'on_dismiss': true,
    'content': {'_c': 'Text', '_i': 3, 'value': 'Sheet content'},
    ...props,
  }, backend);
  final secondSheet = Control.fromMap({
    '_c': 'CupertinoSheet',
    '_i': 6,
    'content': {'_c': 'Text', '_i': 7, 'value': 'Second sheet content'},
  }, backend);
  final snackBar = Control.fromMap({
    '_c': 'SnackBar',
    '_i': 4,
    'content': {'_c': 'Text', '_i': 5, 'value': 'Snack bar content'},
  }, backend);
  final host = ValueNotifier<_Host>((views: 1, dialogs: true));
  addTearDown(host.dispose);
  final direction = ValueNotifier(TextDirection.ltr);
  addTearDown(direction.dispose);

  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
    value: backend,
    child: MaterialApp(
      theme: ThemeData(brightness: dark ? Brightness.dark : Brightness.light),
      home: ValueListenableBuilder<_Host>(
        valueListenable: host,
        builder: (context, h, _) => Navigator(
          pages: [
            for (var view = 1; view <= h.views; view++)
              AnimatedTransitionPage(
                key: ValueKey('view$view'),
                fadeTransition: true,
                duration: Duration.zero,
                child: ValueListenableBuilder<TextDirection>(
                  valueListenable: direction,
                  builder: (context, value, child) =>
                      Directionality(textDirection: value, child: child!),
                  child: Scaffold(
                    body: Stack(children: [
                      Center(
                          child: Text(view == 1
                              ? 'Page content'
                              : 'View $view content')),
                      if (view == h.views && h.dialogs) ...[
                        ControlWidget(key: const ValueKey(2), control: sheet),
                        ControlWidget(
                            key: const ValueKey(6), control: secondSheet),
                        ControlWidget(
                            key: const ValueKey(4), control: snackBar),
                      ],
                    ]),
                  ),
                ),
              ),
          ],
          onDidRemovePage: (_) {},
        ),
      ),
    ),
  ));
  await tester.pumpAndSettle();
  return (
    backend: backend,
    sheet: sheet,
    secondSheet: secondSheet,
    snackBar: snackBar,
    host: host,
    direction: direction,
  );
}

/// Applies a property change the way a patch from Python does.
Future<void> _patch(
    WidgetTester tester, Control control, Map<String, dynamic> props) async {
  control.update(props, shouldNotify: true);
  await tester.pumpAndSettle();
}

/// Sets `open` to `false` and pumps until the sheet's exit transition is
/// running.
Future<void> _startClosing(WidgetTester tester, Control sheet) async {
  sheet.update({'open': false}, shouldNotify: true);
  await tester.pump();
  await tester.pump(const Duration(milliseconds: 100));
}

ModalRoute<dynamic>? _routeOf(WidgetTester tester, Finder finder) =>
    ModalRoute.of(tester.element(finder));

/// The sheet's [Material], the nearest one above its content.
Finder get _sheetMaterial => find
    .ancestor(of: find.text('Sheet content'), matching: find.byType(Material))
    .first;

Color? _sheetColor(WidgetTester tester) =>
    tester.widget<Material>(_sheetMaterial).color;

double _sheetTop(WidgetTester tester) => tester.getTopLeft(_sheetMaterial).dy;

Rect _sheetMaterialRect(WidgetTester tester) => tester.getRect(_sheetMaterial);

/// Finds 'Sheet content' in onstage and offstage routes alike, such as a sheet
/// left below a view pushed on top of it.
Finder get _sheetContentAnywhere =>
    find.text('Sheet content', skipOffstage: false);

void main() {
  testWidgets('CupertinoSheet shows content in a CupertinoSheetRoute',
      (tester) async {
    final r = await _pumpSheet(tester);
    expect(tester.takeException(), isNull);
    expect(find.text('Unknown control: CupertinoSheet'), findsNothing);
    expect(find.text('Sheet content'), findsNothing);
    final pageBefore = tester.getRect(find.text('Page content'));

    await _patch(tester, r.sheet, {'open': true});

    expect(tester.takeException(), isNull);
    expect(find.text('Sheet content'), findsOneWidget);
    final route = _routeOf(tester, find.text('Sheet content'));
    expect(route, isA<CupertinoSheetRoute>());
    route as CupertinoSheetRoute;
    expect(route.enableDrag, isTrue);
    expect(route.showDragHandle, isFalse);
    expect(route.hasPlatformViews, isFalse);
    expect(route.topGap, 0.08);

    // The sheet stops below the top of the screen.
    expect(_sheetTop(tester), closeTo(_surfaceSize.height * 0.08, 1));

    // The page behind it receives the sheet's delegated transition: it moves
    // down and shrinks.
    final pageAfter = tester.getRect(find.text('Page content'));
    expect(pageAfter.top, greaterThan(pageBefore.top));
    expect(pageAfter.width, lessThan(pageBefore.width));
    expect(r.backend.events, isEmpty);
  });

  testWidgets('CupertinoSheet with top_gap leaves the page behind it as is',
      (tester) async {
    final r = await _pumpSheet(tester, props: {'top_gap': 0.5});
    final pageBefore = tester.getRect(find.text('Page content'));

    await _patch(tester, r.sheet, {'open': true});

    expect(_sheetTop(tester), closeTo(_surfaceSize.height * 0.5, 1));
    expect(tester.getRect(find.text('Page content')), pageBefore);
  });

  testWidgets('CupertinoSheet background defaults to systemBackground',
      (tester) async {
    await _pumpSheet(tester, props: {'open': true});
    expect(_sheetColor(tester), isSameColorAs(CupertinoColors.white));
  });

  testWidgets('CupertinoSheet background is elevated systemBackground in dark',
      (tester) async {
    await _pumpSheet(tester, props: {'open': true}, dark: true);
    expect(_sheetColor(tester), isSameColorAs(const Color(0xFF1C1C1E)));
  });

  testWidgets('CupertinoSheet resolves explicit dynamic colors in dark mode',
      (tester) async {
    final r = await _pumpSheet(tester,
        props: {'open': true, 'bgcolor': 'systemBackground'}, dark: true);
    expect(_sheetColor(tester), isSameColorAs(const Color(0xFF1C1C1E)));

    await _patch(tester, r.sheet, {'bgcolor': 'systemBackground,0.5'});
    expect(_sheetColor(tester), isSameColorAs(const Color(0x801C1C1E)));
  });

  testWidgets('CupertinoSheet follows the view direction while open',
      (tester) async {
    final r = await _pumpSheet(tester);
    r.direction.value = TextDirection.rtl;
    await _patch(tester, r.sheet, {'open': true});
    TextDirection sheetDirection() =>
        Directionality.of(tester.element(find.text('Sheet content')));
    expect(sheetDirection(), TextDirection.rtl);

    r.direction.value = TextDirection.ltr;
    await tester.pumpAndSettle();
    expect(sheetDirection(), TextDirection.ltr);

    await _patch(tester, r.sheet, {'rtl': true});
    expect(sheetDirection(), TextDirection.rtl);
  });

  testWidgets('CupertinoSheet applies bgcolor and updates it while open',
      (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true, 'bgcolor': 'red'});
    expect(_sheetColor(tester), Colors.red);

    await _patch(tester, r.sheet, {'bgcolor': 'blue'});
    expect(_sheetColor(tester), Colors.blue);
  });

  testWidgets('CupertinoSheet hosts Material input controls and buttons',
      (tester) async {
    final r = await _pumpSheet(tester, props: {
      'open': true,
      'content': {
        '_c': 'Column',
        '_i': 3,
        'controls': [
          {'_c': 'TextField', '_i': 8, 'label': 'Name'},
          {'_c': 'FilledButton', '_i': 9, 'content': 'Save', 'on_click': true},
        ],
      },
    });

    expect(tester.takeException(), isNull);
    expect(find.byType(TextField), findsOneWidget);
    await tester.enterText(find.byType(TextField), 'Flet');
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.text('Flet'), findsOneWidget);
    expect(r.backend.events, contains('click'));
  });

  testWidgets('CupertinoSheet keeps its content above the on-screen keyboard',
      (tester) async {
    await _pumpSheet(tester, props: {'open': true});
    expect(
        tester.getRect(find.text('Sheet content')).bottom, _surfaceSize.height);

    tester.view.viewInsets = const FakeViewPadding(bottom: 300);
    await tester.pumpAndSettle();

    expect(tester.getRect(find.text('Sheet content')).bottom,
        _surfaceSize.height - 300);
    expect(_sheetMaterialRect(tester).bottom, _surfaceSize.height);
  });

  testWidgets('CupertinoSheet does not pad a nested scaffold for the keyboard',
      (tester) async {
    await _pumpSheet(tester, props: {
      'open': true,
      'content': {
        '_c': 'Pagelet',
        '_i': 3,
        'content': {
          '_c': 'Column',
          '_i': 8,
          'controls': [
            {'_c': 'Text', '_i': 9, 'value': 'Pagelet body'},
          ],
        },
      },
    });
    final body = find
        .ancestor(of: find.text('Pagelet body'), matching: find.byType(Column))
        .first;
    expect(tester.getRect(body).bottom, _surfaceSize.height);

    tester.view.viewInsets = const FakeViewPadding(bottom: 300);
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(tester.getRect(body).bottom, _surfaceSize.height - 300);
  });

  for (final showDragHandle in [false, true]) {
    testWidgets(
        'CupertinoSheet keeps the safe area of its content '
        '(show_drag_handle=$showDragHandle)', (tester) async {
      const safeArea =
          FakeViewPadding(left: 20, top: 47, right: 30, bottom: 34);
      tester.view.padding = safeArea;
      tester.view.viewPadding = safeArea;
      await _pumpSheet(tester, props: {
        'open': true,
        'show_drag_handle': showDragHandle,
        'content': {
          '_c': 'SafeArea',
          '_i': 3,
          'content': {
            '_c': 'Column',
            '_i': 8,
            'controls': [
              {'_c': 'Text', '_i': 9, 'value': 'Sheet body'},
            ],
          },
        },
      });
      final body = find
          .ancestor(of: find.text('Sheet body'), matching: find.byType(Column))
          .first;
      final sheet = find
          .ancestor(
              of: find.text('Sheet body'), matching: find.byType(Material))
          .first;

      expect(tester.takeException(), isNull);
      final rect = tester.getRect(body);
      expect(rect.left, safeArea.left);
      expect(rect.right, _surfaceSize.width - safeArea.right);
      expect(rect.bottom, _surfaceSize.height - safeArea.bottom);
      // The sheet starts below the status bar, so the top safe area is not
      // applied again; with a drag handle, the content clears the handle.
      expect(rect.top, tester.getTopLeft(sheet).dy + (showDragHandle ? 15 : 0));

      // The keyboard covers the bottom safe area, so the content ends right
      // above the keyboard. The platform then reports no bottom padding.
      tester.view.viewInsets = const FakeViewPadding(bottom: 300);
      tester.view.padding =
          const FakeViewPadding(left: 20, top: 47, right: 30, bottom: 0);
      await tester.pumpAndSettle();
      expect(tester.getRect(body).bottom, _surfaceSize.height - 300);
    });
  }

  testWidgets(
      'CupertinoSheet passes enable_drag, show_drag_handle, top_gap and '
      'has_platform_views', (tester) async {
    await _pumpSheet(tester, props: {
      'open': true,
      'enable_drag': false,
      'show_drag_handle': true,
      'top_gap': 0.5,
      'has_platform_views': true,
    });
    final route =
        _routeOf(tester, find.text('Sheet content')) as CupertinoSheetRoute;
    expect(route.enableDrag, isFalse);
    expect(route.showDragHandle, isTrue);
    expect(route.topGap, 0.5);
    expect(route.hasPlatformViews, isTrue);
  });

  testWidgets(
      'CupertinoSheet applies enable_drag, show_drag_handle, top_gap and '
      'has_platform_views changes the next time it opens', (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true});

    await _patch(tester, r.sheet, {
      'enable_drag': false,
      'show_drag_handle': true,
      'top_gap': 0.5,
      'has_platform_views': true,
    });

    var route =
        _routeOf(tester, find.text('Sheet content')) as CupertinoSheetRoute;
    expect(route.enableDrag, isTrue);
    expect(route.showDragHandle, isFalse);
    expect(route.topGap, 0.08);
    expect(route.hasPlatformViews, isFalse);

    await _patch(tester, r.sheet, {'open': false});
    await _patch(tester, r.sheet, {'open': true});

    expect(tester.takeException(), isNull);
    route = _routeOf(tester, find.text('Sheet content')) as CupertinoSheetRoute;
    expect(route.enableDrag, isFalse);
    expect(route.showDragHandle, isTrue);
    expect(route.topGap, 0.5);
    expect(route.hasPlatformViews, isTrue);
    expect(_sheetTop(tester), closeTo(_surfaceSize.height * 0.5, 1));
  });

  testWidgets('CupertinoSheet closes on open=false and sends dismiss once',
      (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true});
    expect(find.text('Sheet content'), findsOneWidget);

    await _patch(tester, r.sheet, {'open': false});

    expect(tester.takeException(), isNull);
    expect(find.text('Sheet content'), findsNothing);
    expect(r.backend.events, ['dismiss']);
    expect(r.backend.pythonUpdates, [
      {'open': false}
    ]);

    // It opens again, and closes again with a single dismiss.
    await _patch(tester, r.sheet, {'open': true});
    expect(find.text('Sheet content'), findsOneWidget);
    await _patch(tester, r.sheet, {'open': false});
    expect(find.text('Sheet content'), findsNothing);
    expect(r.backend.events, ['dismiss', 'dismiss']);
  });

  testWidgets('CupertinoSheet reopened during its exit transition stays open',
      (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true});
    final closing = _routeOf(tester, find.text('Sheet content'))!;

    await _startClosing(tester, r.sheet);
    expect(closing.isActive, isFalse);

    // `open` is set again while the first sheet is still sliding out.
    await _patch(tester, r.sheet, {'open': true});

    expect(tester.takeException(), isNull);
    expect(find.text('Sheet content'), findsOneWidget);
    final reopened = _routeOf(tester, find.text('Sheet content'))!;
    expect(reopened, isNot(same(closing)));
    expect(reopened.isCurrent, isTrue);
    // The first sheet's completion neither resets `open` nor sends `dismiss`.
    expect(r.sheet.get<bool>('open'), isTrue);
    expect(r.backend.events, isEmpty);
    expect(r.backend.pythonUpdates, isEmpty);

    // The reopened sheet still closes, with a single dismiss.
    await _patch(tester, r.sheet, {'open': false});

    expect(find.text('Sheet content'), findsNothing);
    expect(r.backend.events, ['dismiss']);
    expect(r.backend.pythonUpdates, [
      {'open': false}
    ]);
  });

  testWidgets(
      'CupertinoSheet removed while open removes its sheet without events, '
      'and shows it again when mounted again', (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true});
    expect(find.text('Sheet content'), findsOneWidget);
    final shown = _routeOf(tester, find.text('Sheet content'))!;

    // The control leaves the page while its sheet is open, as when it is
    // removed from the page's dialogs or overlay, or hidden.
    r.host.value = (views: 1, dialogs: false);
    await tester.pump();

    expect(tester.takeException(), isNull);
    // Its route is removed after that frame, and the sheet is gone in the
    // next one, without an exit transition.
    expect(shown.isActive, isFalse);
    await tester.pump();
    expect(_sheetContentAnywhere, findsNothing);
    await tester.pumpAndSettle();
    expect(_sheetContentAnywhere, findsNothing);
    // The page behind it is back to its full size and position.
    final page = find.text('Page content');
    expect(tester.getCenter(page), _surfaceSize.center(Offset.zero));
    expect(tester.getRect(page).size, tester.getSize(page));
    // Nothing is reported, and later changes to the control build nothing.
    await _patch(tester, r.sheet, {'bgcolor': 'blue'});
    expect(tester.takeException(), isNull);
    expect(_sheetContentAnywhere, findsNothing);
    expect(r.sheet.get<bool>('open'), isTrue);
    expect(r.backend.events, isEmpty);
    expect(r.backend.pythonUpdates, isEmpty);

    // The control is still open, so mounting it again shows its sheet again.
    r.host.value = (views: 1, dialogs: true);
    await tester.pumpAndSettle();

    expect(find.text('Sheet content'), findsOneWidget);
    expect(_sheetColor(tester), Colors.blue);

    await _patch(tester, r.sheet, {'open': false});
    expect(_sheetContentAnywhere, findsNothing);
    expect(r.backend.events, ['dismiss']);
  });

  testWidgets('CupertinoSheet moves to a view pushed while it is open',
      (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true});
    final first = _routeOf(tester, find.text('Sheet content'))!;

    // The page's dialogs move to the new top view.
    r.host.value = (views: 2, dialogs: true);
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.text('View 2 content'), findsOneWidget);
    // One sheet, shown above the new view; none left below it.
    expect(_sheetContentAnywhere, findsOneWidget);
    expect(find.text('Sheet content'), findsOneWidget);
    final second = _routeOf(tester, find.text('Sheet content'))!;
    expect(second, isNot(same(first)));
    expect(second.isCurrent, isTrue);
    expect(first.isActive, isFalse);
    expect(r.sheet.get<bool>('open'), isTrue);
    expect(r.backend.events, isEmpty);

    // Popping the view moves it back.
    r.host.value = (views: 1, dialogs: true);
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(_sheetContentAnywhere, findsOneWidget);
    expect(find.text('Sheet content'), findsOneWidget);
    expect(_routeOf(tester, find.text('Sheet content'))!.isCurrent, isTrue);
    expect(r.backend.events, isEmpty);

    await _patch(tester, r.sheet, {'open': false});
    expect(_sheetContentAnywhere, findsNothing);
    expect(r.backend.events, ['dismiss']);
  });

  for (final duringExit in [false, true]) {
    testWidgets(
        'CupertinoSheet closed '
        '${duringExit ? 'shortly before' : 'in the same frame as'} '
        'a view change still sends dismiss once', (tester) async {
      final r = await _pumpSheet(tester, props: {'open': true});

      if (duringExit) {
        await _startClosing(tester, r.sheet);
      } else {
        r.sheet.update({'open': false}, shouldNotify: true);
      }
      r.host.value = (views: 2, dialogs: true);
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
      expect(_sheetContentAnywhere, findsNothing);
      expect(r.sheet.get<bool>('open'), isFalse);
      expect(r.backend.events, ['dismiss']);
      expect(r.backend.pythonUpdates, [
        {'open': false}
      ]);
    });
  }

  testWidgets(
      'CupertinoSheet reopened on a new view while the sheet it closed before '
      'the view change is still sliding out stays open', (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true});

    await _startClosing(tester, r.sheet);
    r.host.value = (views: 2, dialogs: true);
    await tester.pump();
    // The first sheet is still sliding out, below the new view.
    expect(_sheetContentAnywhere, findsOneWidget);

    // `open` is set again, now handled by the state in the new view.
    await _patch(tester, r.sheet, {'open': true});

    expect(tester.takeException(), isNull);
    expect(find.text('Sheet content'), findsOneWidget);
    expect(_routeOf(tester, find.text('Sheet content'))!.isCurrent, isTrue);
    // The first sheet's completion neither resets `open` nor sends `dismiss`.
    expect(r.sheet.get<bool>('open'), isTrue);
    expect(r.backend.events, isEmpty);
    expect(r.backend.pythonUpdates, isEmpty);

    // The reopened sheet still closes, with a single dismiss.
    await _patch(tester, r.sheet, {'open': false});

    expect(_sheetContentAnywhere, findsNothing);
    expect(r.backend.events, ['dismiss']);
    expect(r.backend.pythonUpdates, [
      {'open': false}
    ]);
  });

  testWidgets('Closing a reopened sheet on a new view sends one dismissal',
      (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true});
    await _startClosing(tester, r.sheet);
    r.host.value = (views: 2, dialogs: true);
    await tester.pump();

    r.sheet.update({'open': true}, shouldNotify: true);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 20));
    expect(
        _routeOf(tester, find.text('Sheet content').last)!.isCurrent, isTrue);

    // Close the new route before the old route finishes its exit animation.
    await _patch(tester, r.sheet, {'open': false});
    expect(_sheetContentAnywhere, findsNothing);
    expect(r.backend.events, ['dismiss']);
    expect(r.backend.pythonUpdates, [
      {'open': false}
    ]);
  });

  testWidgets(
      'CupertinoSheet removed during its exit transition does not rebuild '
      'the sheet from the control', (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true, 'bgcolor': 'red'});

    await _startClosing(tester, r.sheet);
    expect(_sheetColor(tester), Colors.red);

    r.host.value = (views: 1, dialogs: false);
    await tester.pump();
    // A control change and a MediaQuery change while the removed sheet is
    // still sliding out.
    r.sheet.update({'bgcolor': 'blue'}, shouldNotify: true);
    tester.view.viewInsets = const FakeViewPadding(bottom: 300);
    await tester.pump(const Duration(milliseconds: 100));

    expect(tester.takeException(), isNull);
    expect(
        find.byWidgetPredicate(
            (widget) => widget is Material && widget.color == Colors.blue),
        findsNothing);

    await tester.pumpAndSettle();
    expect(_sheetContentAnywhere, findsNothing);
    // It was closed before it was removed, so its dismissal is reported.
    expect(r.backend.events, ['dismiss']);
  });

  testWidgets(
      'CupertinoSheet closes in the frame that opens a SnackBar without errors',
      (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true});

    r.sheet.update({'open': false}, shouldNotify: true);
    r.snackBar.update({'open': true}, shouldNotify: true);
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.text('Sheet content'), findsNothing);
    expect(find.text('Snack bar content'), findsOneWidget);
    expect(r.backend.events, ['dismiss']);
  });

  testWidgets('A second CupertinoSheet stacks on top of the first one',
      (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true});
    final firstBefore = tester.getRect(find.text('Sheet content'));

    await _patch(tester, r.secondSheet, {'open': true});

    expect(tester.takeException(), isNull);
    expect(find.text('Second sheet content'), findsOneWidget);
    // The first sheet shrinks behind the second one.
    final firstBehind = tester.getRect(find.text('Sheet content'));
    expect(firstBehind.width, lessThan(firstBefore.width));

    await _patch(tester, r.secondSheet, {'open': false});

    expect(find.text('Second sheet content'), findsNothing);
    expect(tester.getRect(find.text('Sheet content')), firstBefore);
    expect(r.sheet.get<bool>('open'), isTrue);
    expect(r.backend.events, isEmpty);
  });

  testWidgets('CupertinoSheet closes when dragged down', (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true});

    await tester.drag(find.text('Sheet content'), const Offset(0, 600));
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.text('Sheet content'), findsNothing);
    expect(r.backend.events, ['dismiss']);
    expect(r.sheet.get<bool>('open'), isFalse);
    expect(r.backend.pythonUpdates, [
      {'open': false}
    ]);
  });

  testWidgets('CupertinoSheet stays open when dragged with enable_drag=false',
      (tester) async {
    final r =
        await _pumpSheet(tester, props: {'open': true, 'enable_drag': false});

    await tester.drag(find.text('Sheet content'), const Offset(0, 600));
    await tester.pumpAndSettle();

    expect(find.text('Sheet content'), findsOneWidget);
    expect(r.backend.events, isEmpty);
    expect(r.sheet.get<bool>('open'), isTrue);
  });

  testWidgets('CupertinoSheet closes on a Navigator pop (back button)',
      (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true});

    final navigator = tester.state<NavigatorState>(find.byType(Navigator).last);
    await navigator.maybePop();
    await tester.pumpAndSettle();

    expect(find.text('Sheet content'), findsNothing);
    expect(r.backend.events, ['dismiss']);
    expect(r.sheet.get<bool>('open'), isFalse);
  });

  testWidgets('CupertinoSheet stays open after a short drag that snaps back',
      (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true});
    final route = _routeOf(tester, find.text('Sheet content'))!;

    // A slow drag over a small part of the screen: the sheet moves back up.
    await tester.timedDrag(find.text('Sheet content'), const Offset(0, 100),
        const Duration(seconds: 1));
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.text('Sheet content'), findsOneWidget);
    expect(route.isCurrent, isTrue);
    expect(r.sheet.get<bool>('open'), isTrue);
    expect(r.backend.events, isEmpty);
    expect(r.backend.pythonUpdates, isEmpty);

    // It still closes normally afterwards.
    await _patch(tester, r.sheet, {'open': false});
    expect(find.text('Sheet content'), findsNothing);
    expect(r.backend.events, ['dismiss']);
  });

  testWidgets(
      'CupertinoSheet dragged down shortly before a view change sends '
      'dismiss once and stays closed', (tester) async {
    final r = await _pumpSheet(tester, props: {'open': true});

    // The user drags the sheet down, and a view is pushed while the sheet is
    // still sliding out.
    await tester.drag(find.text('Sheet content'), const Offset(0, 600));
    await tester.pump(const Duration(milliseconds: 50));
    r.host.value = (views: 2, dialogs: true);
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(_sheetContentAnywhere, findsNothing);
    expect(r.sheet.get<bool>('open'), isFalse);
    expect(r.backend.events, ['dismiss']);
    expect(r.backend.pythonUpdates, [
      {'open': false}
    ]);
  });

  for (final showDragHandle in [false, true]) {
    testWidgets(
        'CupertinoSheet with top_gap=0 keeps its content below the status bar '
        '(show_drag_handle=$showDragHandle)', (tester) async {
      const safeArea = FakeViewPadding(top: 47, bottom: 34);
      tester.view.padding = safeArea;
      tester.view.viewPadding = safeArea;
      await _pumpSheet(tester, props: {
        'open': true,
        'top_gap': 0.0,
        'show_drag_handle': showDragHandle,
        'content': {
          '_c': 'SafeArea',
          '_i': 3,
          'content': {
            '_c': 'Column',
            '_i': 8,
            'controls': [
              {'_c': 'Text', '_i': 9, 'value': 'Sheet body'},
            ],
          },
        },
      });
      final body = find
          .ancestor(of: find.text('Sheet body'), matching: find.byType(Column))
          .first;

      expect(tester.takeException(), isNull);
      final sheet = find
          .ancestor(
              of: find.text('Sheet body'), matching: find.byType(Material))
          .first;
      expect(tester.getTopLeft(sheet).dy, 0);
      // The status bar, plus the handle's clearance when it is shown.
      expect(
          tester.getRect(body).top, safeArea.top + (showDragHandle ? 15 : 0));
      expect(
          tester.getRect(body).bottom, _surfaceSize.height - safeArea.bottom);
    });
  }

  for (final topGap in [0.0, 0.004, 0.008, 0.01, 0.08]) {
    testWidgets('CupertinoSheet with top_gap=$topGap can be dragged up',
        (tester) async {
      final r =
          await _pumpSheet(tester, props: {'open': true, 'top_gap': topGap});
      final rest = Rect.fromLTRB(0, topGap * _surfaceSize.height,
          _surfaceSize.width, _surfaceSize.height);
      expect(_sheetMaterialRect(tester), rectMoreOrLessEquals(rest));

      // An upward drag stretches the sheet by 0.008 of the screen height.
      final gesture =
          await tester.startGesture(tester.getCenter(_sheetMaterial));
      for (var i = 0; i < 10; i++) {
        await gesture.moveBy(const Offset(0, -10));
        await tester.pump();
      }
      expect(tester.takeException(), isNull);
      expect(
          _sheetMaterialRect(tester),
          rectMoreOrLessEquals(Rect.fromLTRB(
              0, rest.top - 0.008 * rest.bottom, rest.right, rest.bottom)));

      await gesture.up();
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(_sheetMaterialRect(tester), rectMoreOrLessEquals(rest));
      expect(r.backend.events, isEmpty);

      // It still closes when dragged down.
      await tester.drag(find.text('Sheet content'), const Offset(0, 600));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.text('Sheet content'), findsNothing);
      expect(r.backend.events, ['dismiss']);
    });
  }
}
