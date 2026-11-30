import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/controls/data_table_2/data_table_2.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flet/src/widgets/error.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

class _Backend extends FletBackend {
  _Backend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [FletCoreExtension()],
            multiView: false);

  final events = <(int, String, dynamic)>[];

  @override
  void triggerControlEventById(int controlId, String eventName,
      [dynamic eventData]) {
    events.add((controlId, eventName, eventData));
  }
}

/// Pumps a DataTable in scrolling mode (`scroll` defaults to "auto") inside
/// an 800x600 box, or inside [wrap] when given.
Future<(_Backend, Control)> _pumpTable(
  WidgetTester tester,
  Map<String, dynamic> props, {
  int rows = 1000,
  int columns = 3,
  Map<String, dynamic> Function(int column)? columnProps,
  Map<String, dynamic> rowProps = const {},
  Widget Function(Widget table)? wrap,
}) async {
  final backend = _Backend();
  var id = 1;
  Map<String, dynamic> control(String type, Map<String, dynamic> properties) =>
      {'_c': type, '_i': id++, ...properties};

  final table = Control.fromMap(
      control('DataTable', {
        'scroll': 'auto',
        ...props,
        'columns': [
          for (var c = 0; c < columns; c++)
            control('DataColumn', {'label': 'H$c', ...?columnProps?.call(c)}),
        ],
        'rows': [
          for (var r = 0; r < rows; r++)
            control('DataRow', {
              ...rowProps,
              'cells': [
                for (var c = 0; c < columns; c++)
                  control('DataCell', {
                    'content': control('Text', {'value': 'r$r c$c'}),
                  }),
              ],
            }),
        ],
      }),
      backend);

  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: backend,
      child: MaterialApp(
          home: Scaffold(
              body: (wrap ??
                  (table) => SizedBox(
                      width: 800,
                      height: 600,
                      child: table))(ControlWidget(control: table))))));
  await tester.pump();
  return (backend, table);
}

/// Scrolls the table body, the nearest scrollable above a body cell, to
/// [offset], or to its end if that is past it.
Future<void> _scrollBody(WidgetTester tester, double offset) async {
  final cell = find.textContaining(RegExp(r'^r\d+ c1$')).first;
  final position = tester
      .state<ScrollableState>(
        find.ancestor(of: cell, matching: find.byType(Scrollable)).first,
      )
      .position;
  position.jumpTo(offset.clamp(0, position.maxScrollExtent));
  await tester.pump();
}

void main() {
  testWidgets('scroll renders the table with the DataTable2 engine',
      (tester) async {
    await _pumpTable(tester, {}, rows: 5);
    expect(find.byType(DataTable2), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('without scroll, the table is not a DataTable2', (tester) async {
    await _pumpTable(tester, {'scroll': null},
        rows: 5, wrap: (table) => SingleChildScrollView(child: table));
    expect(find.byType(DataTable2), findsNothing);
    expect(find.text('r4 c2'), findsOneWidget);
  });

  testWidgets('a long scrolling table builds only the rows near the viewport',
      (tester) async {
    await _pumpTable(tester, {});

    expect(find.text('H0'), findsOneWidget);
    expect(find.text('r0 c0'), findsOneWidget);
    expect(find.text('r500 c0'), findsNothing);
    expect(find.text('r999 c2'), findsNothing);
    // Rows sit where one table would put them: 56 heading, then 48 a row.
    expect(
      tester.getTopLeft(find.text('r10 c0')).dy,
      moreOrLessEquals(tester.getTopLeft(find.text('r0 c0')).dy + 480),
    );

    await _scrollBody(tester, 500 * 48);
    expect(find.text('r500 c0'), findsOneWidget);
    expect(find.text('r0 c0'), findsNothing);

    await _scrollBody(tester, 1000 * 48);
    expect(find.text('r999 c2'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('a long scrolling table keeps fixed left columns in line',
      (tester) async {
    await _pumpTable(tester, {'fixed_left_columns': 1});

    await _scrollBody(tester, 300 * 48);
    await tester.pump();
    for (final r in [300, 305, 311]) {
      expect(
        tester.getTopLeft(find.text('r$r c0')).dy,
        tester.getTopLeft(find.text('r$r c1')).dy,
        reason: 'row $r',
      );
    }
    expect(tester.takeException(), isNull);
  });

  testWidgets('a short scrolling table is one table of every row',
      (tester) async {
    await _pumpTable(tester, {}, rows: 20);
    expect(find.text('r19 c2', skipOffstage: false), findsOneWidget);
    expect(find.byType(ListView), findsNothing);
  });

  testWidgets('build_rows_on_demand false builds every row', (tester) async {
    await _pumpTable(tester, {'build_rows_on_demand': false});
    expect(find.text('r999 c2', skipOffstage: false), findsOneWidget);
    expect(find.byType(ListView), findsNothing);
  });

  testWidgets('a long table scrolls with every column fixed', (tester) async {
    // The optional checkbox column has no selectable rows and is hidden.
    await _pumpTable(
        tester,
        {
          'fixed_left_columns': 4,
          'show_checkbox_column': true,
        },
        rows: 120);
    expect(find.text('r0 c0'), findsOneWidget);
    expect(find.text('r119 c2'), findsNothing);
    await _scrollBody(tester, 120 * 48);
    await tester.pumpAndSettle();
    expect(find.text('r119 c2'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  group('scroll mode sets the scroll bars on desktop', () {
    final desktop = TargetPlatformVariant.only(TargetPlatform.macOS);

    Future<List<Scrollbar>> scrollbars(WidgetTester tester, String mode) async {
      await _pumpTable(tester, {'scroll': mode}, rows: 50);
      return tester.widgetList<Scrollbar>(find.byType(Scrollbar)).toList();
    }

    testWidgets('auto', (tester) async {
      var bars = await scrollbars(tester, 'auto');
      expect(bars, hasLength(2));
      for (var bar in bars) {
        expect(bar.thumbVisibility, isNull);
        expect(bar.thickness, isNull);
      }
    }, variant: desktop);

    testWidgets('always', (tester) async {
      for (var bar in await scrollbars(tester, 'always')) {
        expect(bar.thumbVisibility, isTrue);
      }
    }, variant: desktop);

    testWidgets('adaptive shows the thumb', (tester) async {
      for (var bar in await scrollbars(tester, 'adaptive')) {
        expect(bar.thumbVisibility, isTrue);
      }
    }, variant: desktop);

    testWidgets('hidden', (tester) async {
      for (var bar in await scrollbars(tester, 'hidden')) {
        expect(bar.thickness, 0);
      }
    }, variant: desktop);
  });

  testWidgets('an unbounded height shows an error, not a Flutter exception',
      (tester) async {
    await _pumpTable(tester, {},
        rows: 5, wrap: (table) => SingleChildScrollView(child: table));
    expect(tester.takeException(), isNull);
    expect(find.byType(ErrorControl), findsOneWidget);
    expect(find.textContaining('bounded height'), findsOneWidget);
    expect(find.byType(DataTable2), findsNothing);
  });

  testWidgets('a column width is fixed, other columns share the rest',
      (tester) async {
    Future<double> secondColumnX(double width) async {
      await _pumpTable(tester, {},
          rows: 3, columnProps: (c) => {if (c == 0) 'width': width});
      return tester.getTopLeft(find.text('H1')).dx;
    }

    var narrow = await secondColumnX(100);
    var wide = await secondColumnX(200);
    expect(wide - narrow, moreOrLessEquals(100));
  });

  testWidgets('fixed columns can scroll past the viewport', (tester) async {
    await _pumpTable(tester, {}, rows: 3, columnProps: (_) => {'width': 300});
    final scrollable = tester
        .stateList<ScrollableState>(find.byType(Scrollable))
        .firstWhere((s) => s.axisDirection == AxisDirection.right);
    expect(scrollable.position.maxScrollExtent, 100);
    final before = tester.getTopLeft(find.text('H2'));
    scrollable.position.jumpTo(100);
    await tester.pumpAndSettle();
    expect(tester.getTopLeft(find.text('H2')), before - const Offset(100, 0));
    expect(tester.takeException(), isNull);
  });

  testWidgets('exact column widths include margins and can be below 50',
      (tester) async {
    await _pumpTable(tester, {},
        rows: 3,
        columnProps: (c) => {
              'width': [100, 30, 80][c]
            });
    final table = tester.widget<Table>(find.byType(Table).first);
    expect(table.columnWidths!.values.map((w) => (w as FixedColumnWidth).value),
        [100.0, 30.0, 80.0]);
  });

  testWidgets('an infinite row maximum uses the default row height',
      (tester) async {
    await _pumpTable(tester, {'data_row_max_height': double.infinity}, rows: 3);
    expect(
        tester.getTopLeft(find.text('r1 c0')).dy -
            tester.getTopLeft(find.text('r0 c0')).dy,
        kMinInteractiveDimension);
    expect(tester.takeException(), isNull);
  });

  testWidgets('legacy scrollbar overrides update independently',
      (tester) async {
    final (_, control) = await _pumpTable(
        tester,
        {
          'visible_horizontal_scroll_bar': false,
          'visible_vertical_scroll_bar': true,
          'min_content_width': 1000,
        },
        rows: 50);
    Iterable<bool?> visibility() => tester
        .widgetList<Scrollbar>(find.byType(Scrollbar))
        .map((bar) => bar.thumbVisibility);
    expect(visibility(), [false, true]);
    control.update({'visible_vertical_scroll_bar': false}, shouldNotify: true);
    await tester.pumpAndSettle();
    expect(visibility(), [false, false]);
    control.update({'visible_horizontal_scroll_bar': null}, shouldNotify: true);
    await tester.pumpAndSettle();
    expect(visibility(), [null, false]);
  });

  testWidgets('clearing legacy dimensions restores renderer defaults',
      (tester) async {
    final (_, control) = await _pumpTable(
        tester,
        {
          '_internals': {
            'skip_properties': ['min_width']
          },
          'min_width': 900,
          'bottom_margin': 8,
          'data_row_height': 40,
        },
        rows: 3,
        columnProps: (c) => {if (c == 0) 'fixed_width': 120},
        rowProps: {'specific_row_height': 30});

    DataTable2 table() => tester.widget<DataTable2>(find.byType(DataTable2));
    expect(table().minWidth, 900);
    expect(table().bottomMargin, 8);
    expect(table().dataRowHeight, 40);
    expect((table().columns.first as DataColumn2).fixedWidth, 120);
    expect((table().rows.first as DataRow2).specificRowHeight, 30);
    final header = tester.widget<Table>(find.byType(Table).first);
    expect((header.columnWidths![0] as FixedColumnWidth).value, 144);

    control
        .children('columns')
        .first
        .update({'fixed_width': null}, shouldNotify: true);
    control
        .children('rows')
        .first
        .update({'specific_row_height': null}, shouldNotify: true);
    control.update(
        {'min_width': null, 'bottom_margin': null, 'data_row_height': null},
        shouldNotify: true);
    await tester.pumpAndSettle();
    expect(table().minWidth, isNull);
    expect(table().bottomMargin, isNull);
    expect(table().dataRowHeight, isNull);
    expect((table().columns.first as DataColumn2).fixedWidth, isNull);
    expect((table().rows.first as DataRow2).specificRowHeight, isNull);
  });

  testWidgets('a row height overrides the table row height', (tester) async {
    await _pumpTable(tester, {'data_row_min_height': 30},
        rows: 3, rowProps: {'height': 70});
    expect(
      tester.getTopLeft(find.text('r1 c0')).dy -
          tester.getTopLeft(find.text('r0 c0')).dy,
      moreOrLessEquals(70),
    );
  });

  testWidgets('data_row_min_height sets the row height', (tester) async {
    await _pumpTable(tester, {'data_row_min_height': 30}, rows: 3);
    expect(
      tester.getTopLeft(find.text('r1 c0')).dy -
          tester.getTopLeft(find.text('r0 c0')).dy,
      moreOrLessEquals(30),
    );
  });

  testWidgets('row tap events fire', (tester) async {
    var (backend, table) = await _pumpTable(tester, {},
        rows: 3,
        rowProps: {
          'on_tap': true,
          'on_double_tap': true,
          'on_secondary_tap': true,
          'on_secondary_tap_down': true,
        });
    var rowId = table.children('rows')[1].id;

    await tester.tap(find.text('r1 c1'));
    await tester.pump(kDoubleTapTimeout);
    await tester.tap(find.text('r1 c1'), buttons: kSecondaryButton);
    await tester.pump();

    var names = [
      for (var (id, name, _) in backend.events)
        if (id == rowId) name
    ];
    expect(names, containsAll(['tap', 'secondary_tap_down', 'secondary_tap']));
    var (_, _, details) = backend.events
        .firstWhere((e) => e.$1 == rowId && e.$2 == 'secondary_tap_down');
    expect(details, isA<Map>());
  });

  testWidgets('empty shows under the header when there are no rows',
      (tester) async {
    final backend = _Backend();
    final table = Control.fromMap({
      '_c': 'DataTable',
      '_i': 1,
      'scroll': 'auto',
      'columns': [
        {'_c': 'DataColumn', '_i': 2, 'label': 'H0'}
      ],
      'empty': {'_c': 'Text', '_i': 3, 'value': 'No data'},
    }, backend);
    await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
        value: backend,
        child: MaterialApp(
            home: Scaffold(
                body: SizedBox(
                    width: 800,
                    height: 600,
                    child: ControlWidget(control: table))))));
    await tester.pump();
    expect(find.text('No data'), findsOneWidget);
    expect(tester.getTopLeft(find.text('No data')).dy,
        greaterThan(tester.getTopLeft(find.text('H0')).dy));
  });
}
