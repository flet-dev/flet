import 'package:flet/flet.dart';
import 'package:flet_shadcn_ui/flet_shadcn_ui.dart' as shadcn;
import 'package:flet_shadcn_ui/src/resizable.dart' show fitSizes;
import 'package:flutter/gestures.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';
import 'package:shadcn_ui/shadcn_ui.dart';

/// Records the sizes the client writes back and the events it fires.
class _Backend extends FletBackend {
  _Backend()
    : super(
        pageUri: Uri.parse('http://localhost'),
        assetsDir: '',
        extensions: [shadcn.Extension(), _ContentExtension()],
        multiView: false,
      );

  /// The sizes of each `resize` event.
  final events = <List<double>>[];

  @override
  void triggerControlEvent(Control control, String eventName, [eventData]) {
    if (eventName == 'resize') {
      events.add(List<double>.from(eventData['sizes']));
    }
  }
}

/// A group 400 wide shown by [_pump].
class _Group {
  _Group(this.tester, this.backend, this.control);

  final WidgetTester tester;
  final _Backend backend;
  final Control control;

  List<Control> get panels => control.children('panels', visibleOnly: false);

  /// The sizes the panel controls hold.
  List<double?> get sizes => [for (final p in panels) p.getDouble('size')];

  /// The width of the panel with [index], as a fraction of the group's.
  double shown(int index) =>
      tester.getSize(find.byKey(ValueKey('content$index'))).width / 400;

  /// The grip of the divider with [index].
  Finder grip(int index) => find.byIcon(LucideIcons.gripVertical).at(index);

  /// Changes properties of one panel as the app does.
  void set(int index, Map<String, dynamic> props) =>
      panels[index].updateProperties(props, python: false, notify: true);

  /// Drags a divider by [share] of the group's width.
  Future<void> drag(int divider, double share) async {
    final gesture = await startDrag(divider);
    await gesture.moveBy(Offset(share * 400, 0));
    await gesture.up();
    await tester.pumpAndSettle();
  }

  /// Presses a divider and moves until the drag starts. The divider moves by
  /// what comes after.
  Future<TestGesture> startDrag(int divider) async {
    final gesture = await tester.startGesture(
      tester.getCenter(grip(divider)),
      kind: PointerDeviceKind.mouse,
    );
    await gesture.moveBy(const Offset(20, 0));
    await tester.pump();
    return gesture;
  }

  Future<void> doubleTap(int divider) async {
    await tester.tap(grip(divider));
    await tester.pump(const Duration(milliseconds: 50));
    await tester.tap(grip(divider));
    await tester.pumpAndSettle();
  }
}

/// Builds the panels' content: a box that fills its panel, found by its index.
class _ContentExtension extends FletExtension {
  @override
  Widget? createWidget(Key? key, Control control) =>
      control.type == 'TestContent'
      ? SizedBox.expand(
          key: key,
          child: SizedBox.expand(
            key: ValueKey('content${control.getInt('index')}'),
          ),
        )
      : null;
}

/// The properties of a panel's content.
Map<String, dynamic> _content(int index) => {
  '_c': 'TestContent',
  '_i': 1000 + index,
  'index': index,
};

Map<String, dynamic> _panel(int index, Map<String, dynamic> props) => {
  '_c': 'ShadResizablePanel',
  '_i': 10 + index,
  'content': _content(index),
  ...props,
};

Matcher _close(List<double> sizes) =>
    pairwiseCompare<double, double?>(sizes, (a, b) {
      return b != null && (a - b).abs() < 0.005;
    }, 'close to');

Future<_Group> _pump(
  WidgetTester tester,
  List<Map<String, dynamic>> panels,
) async {
  final backend = _Backend();
  final control = Control.fromMap({
    '_c': 'ShadResizablePanelGroup',
    '_i': 1,
    'width': 400,
    'height': 100,
    'show_handle': true,
    'on_resize': true,
    'panels': [for (final (i, p) in panels.indexed) _panel(i, p)],
  }, backend);
  await tester.pumpWidget(
    ChangeNotifierProvider<FletBackend>.value(
      value: backend,
      child: MaterialApp(
        home: Scaffold(
          body: Align(child: ControlWidget(control: control)),
        ),
      ),
    ),
  );
  await tester.pumpAndSettle();
  return _Group(tester, backend, control);
}

void main() {
  testWidgets('a drag writes the sizes back and fires one event', (
    tester,
  ) async {
    final group = await _pump(tester, [
      {'size': 0.5},
      {'size': 0.5},
    ]);
    final gesture = await group.startDrag(0);
    await gesture.moveBy(const Offset(-60, 0));
    await tester.pump();
    expect(group.shown(0), closeTo(0.35, 0.005));
    expect(group.backend.events, isEmpty);
    await gesture.moveBy(const Offset(-40, 0));
    await gesture.up();
    await tester.pumpAndSettle();
    expect(group.sizes, _close([0.25, 0.75]));
    expect(group.backend.events, [
      _close([0.25, 0.75]),
    ]);
  });

  testWidgets('a trackpad gesture writes the sizes back', (tester) async {
    final group = await _pump(tester, [
      {'size': 0.5},
      {'size': 0.5},
    ]);
    await tester.trackpadFling(group.grip(0), const Offset(-100, 0), 500);
    await tester.pumpAndSettle();
    expect(group.shown(0), lessThan(0.4));
    expect(group.sizes, _close([group.shown(0), group.shown(1)]));
    expect(group.backend.events, hasLength(1));
  });

  testWidgets('a double-tap resets every panel', (tester) async {
    final group = await _pump(tester, [
      {'size': 0.3},
      {'size': 0.4},
      {'size': 0.3},
    ]);
    await group.drag(1, 0.1);
    expect(group.sizes, _close([0.3, 0.5, 0.2]));
    await group.doubleTap(0);
    expect(group.sizes, _close([0.3, 0.4, 0.3]));
    expect(group.shown(2), closeTo(0.3, 0.005));
    expect(group.backend.events.last, _close([0.3, 0.4, 0.3]));
  });

  testWidgets('a double-tap resets to the sizes the app last set', (
    tester,
  ) async {
    final group = await _pump(tester, [
      {'size': 0.5},
      {'size': 0.5},
    ]);
    group.set(0, {'size': 0.8});
    group.set(1, {'size': 0.2});
    await tester.pumpAndSettle();
    expect(group.shown(0), closeTo(0.8, 0.005));
    expect(group.backend.events, isEmpty);
    await group.drag(0, -0.4);
    expect(group.sizes, _close([0.4, 0.6]));
    await group.doubleTap(0);
    expect(group.sizes, _close([0.8, 0.2]));
  });

  testWidgets('a double-tap resets to the whole split the app last set', (
    tester,
  ) async {
    final group = await _pump(tester, [
      {'size': 0.3},
      {'size': 0.4},
      {'size': 0.3},
    ]);
    await group.drag(0, -0.1);
    expect(group.sizes, _close([0.2, 0.5, 0.3]));
    // The first panel keeps the size the user gave it.
    group.set(1, {'size': 0.4});
    group.set(2, {'size': 0.4});
    await tester.pumpAndSettle();
    await group.drag(1, 0.05);
    expect(group.sizes, _close([0.2, 0.45, 0.35]));
    await group.doubleTap(0);
    expect(group.sizes, _close([0.2, 0.4, 0.4]));
    expect(group.backend.events.last, _close([0.2, 0.4, 0.4]));
  });

  testWidgets(
    'a double-tap gives the space a limit frees to the other panels',
    (tester) async {
      final group = await _pump(tester, [
        {'size': 0.3, 'min_size': 0.3},
        {'size': 0.4},
        {'size': 0.3},
      ]);
      await group.drag(1, -0.1);
      expect(group.sizes, _close([0.3, 0.3, 0.4]));
      group.set(2, {'visible': false});
      await tester.pumpAndSettle();
      await group.drag(0, 0.1);
      expect(group.sizes, _close([0.36, 0.24, 0.4]));
      // The app's sizes, 0.3 and 0.4, scaled to the 0.6 the visible panels
      // share, would put the first panel under its limit.
      await group.doubleTap(0);
      expect(group.backend.events.last, _close([0.3, 0.3]));
      expect(group.sizes, _close([0.3, 0.3, 0.4]));
    },
  );

  testWidgets('a tooltip added after a drag keeps the split and the reset', (
    tester,
  ) async {
    final group = await _pump(tester, [
      {'size': 0.5},
      {'size': 0.5},
    ]);
    await group.drag(0, -0.1);
    group.control.updateProperties(
      {'tooltip': 'Panels'},
      python: false,
      notify: true,
    );
    await tester.pumpAndSettle();
    expect(group.shown(0), closeTo(0.4, 0.005));
    await group.doubleTap(0);
    expect(tester.takeException(), isNull);
    expect(group.shown(0), closeTo(0.5, 0.005));
    expect(group.sizes, _close([0.5, 0.5]));
  });

  testWidgets('a double-tap after hiding a panel resets to the app\'s sizes', (
    tester,
  ) async {
    final group = await _pump(tester, [
      {'size': 0.35},
      {'size': 0.65},
    ]);
    await group.drag(0, -0.1);
    expect(group.sizes, _close([0.25, 0.75]));
    group.set(0, {'visible': false});
    await tester.pumpAndSettle();
    group.set(0, {'visible': true});
    await tester.pumpAndSettle();
    expect(group.shown(0), closeTo(0.25, 0.005));
    await group.doubleTap(0);
    expect(group.sizes, _close([0.35, 0.65]));
    expect(group.backend.events.last, _close([0.35, 0.65]));
  });

  testWidgets('a double-tap never breaks limits set after the sizes', (
    tester,
  ) async {
    final group = await _pump(tester, [
      {'size': 0.5},
      {'size': 0.5},
    ]);
    await group.drag(0, -0.2);
    group.set(0, {'max_size': 0.4});
    await tester.pumpAndSettle();
    await group.drag(0, -0.1);
    expect(group.sizes, _close([0.2, 0.8]));
    await group.doubleTap(0);
    expect(group.sizes, _close([0.3, 0.7]));
  });

  testWidgets('new limits apply to the next drag', (tester) async {
    final group = await _pump(tester, [
      {'size': 0.5},
      {'size': 0.5},
    ]);
    group.set(0, {'min_size': 0.4});
    await tester.pumpAndSettle();
    await group.drag(0, -0.25);
    expect(group.sizes, _close([0.4, 0.6]));
  });

  testWidgets('a size at its limit is written back within the limit', (
    tester,
  ) async {
    final group = await _pump(tester, [
      {'size': 0.5, 'min_size': 1 / 3},
      {'size': 0.5},
    ]);
    await group.drag(0, -0.4);
    expect(group.sizes[0], greaterThanOrEqualTo(1 / 3));
    expect(group.sizes, _close([1 / 3, 2 / 3]));
  });

  testWidgets('the sizes the app sets end a drag in progress', (tester) async {
    final group = await _pump(tester, [
      {'size': 0.5},
      {'size': 0.5},
    ]);
    final gesture = await group.startDrag(0);
    await gesture.moveBy(const Offset(-60, 0));
    await tester.pump();
    group.set(0, {'size': 0.8});
    group.set(1, {'size': 0.2});
    await tester.pump();
    await gesture.moveBy(const Offset(-60, 0));
    await gesture.up();
    await tester.pumpAndSettle();
    expect(group.shown(0), closeTo(0.8, 0.005));
    expect(group.sizes, [0.8, 0.2]);
    expect(group.backend.events, isEmpty);
    await group.drag(0, -0.2);
    expect(group.sizes, _close([0.6, 0.4]));
  });

  testWidgets('new content during a drag leaves the drag alone', (
    tester,
  ) async {
    final group = await _pump(tester, [
      {'size': 0.5},
      {'size': 0.5},
    ]);
    final gesture = await group.startDrag(0);
    await gesture.moveBy(const Offset(-60, 0));
    await tester.pump();
    group.set(1, {
      'content': Control.fromMap(
        _content(7),
        group.backend,
        parent: group.panels[1],
      ),
    });
    await tester.pump();
    expect(find.byKey(const ValueKey('content7')), findsOneWidget);
    expect(group.shown(0), closeTo(0.35, 0.005));
    await gesture.up();
    await tester.pumpAndSettle();
    expect(group.sizes, _close([0.35, 0.65]));
  });

  testWidgets('the other panels share the space of a hidden one', (
    tester,
  ) async {
    final group = await _pump(tester, [
      {'size': 0.3, 'min_size': 0.15},
      {'size': 0.3},
      {'size': 0.4},
    ]);
    group.set(2, {'visible': false});
    await tester.pumpAndSettle();
    expect(group.shown(0), closeTo(0.5, 0.005));

    // Half of what's shown is 0.3 of the three panels' total.
    await group.drag(0, -0.4);
    expect(group.shown(0), closeTo(0.25, 0.005));
    expect(group.sizes, _close([0.15, 0.45, 0.4]));
    expect(group.backend.events, [
      _close([0.15, 0.45]),
    ]);

    group.set(2, {'visible': true});
    await tester.pumpAndSettle();
    expect(group.shown(0), closeTo(0.15, 0.005));
    expect(group.shown(2), closeTo(0.4, 0.005));
  });

  testWidgets('a drag works when a hidden panel holds 1%', (tester) async {
    final group = await _pump(tester, [
      {'size': 0.5},
      {'size': 0.49},
      {'size': 0.01},
    ]);
    group.set(2, {'visible': false});
    await tester.pumpAndSettle();
    await group.drag(0, 0.1);
    expect(group.sizes, _close([0.6, 0.39, 0.01]));
    expect(group.backend.events, [
      _close([0.6, 0.39]),
    ]);
  });

  testWidgets('a double-tap keeps the share of a hidden panel holding 1%', (
    tester,
  ) async {
    final group = await _pump(tester, [
      {'size': 0.3},
      {'size': 0.4},
      {'size': 0.3},
    ]);
    await group.drag(1, 0.29);
    expect(group.sizes, _close([0.3, 0.69, 0.01]));
    group.set(2, {'visible': false});
    await tester.pumpAndSettle();

    // The app's 0.3 and 0.4 share the 0.99 that the hidden panel leaves.
    await group.doubleTap(0);
    expect(group.sizes, _close([0.4243, 0.5657, 0.01]));
    expect(group.backend.events.last, _close([0.4243, 0.5657]));
  });

  testWidgets('a new list of panels shows the sizes it declares', (
    tester,
  ) async {
    final group = await _pump(tester, [
      {'size': 0.5},
      {'size': 0.5},
    ]);
    // An uneven split, whose sizes add up to a little over 1 once rounded.
    await group.drag(0, 0.123);
    for (final sizes in [
      [0.2, 0.3, 0.5],
      [0.7, 0.3],
      [0.1, 0.2, 0.7],
      [0.4, 0.6],
    ]) {
      final first = 100 * sizes.length + (sizes[0] * 10).round();
      group.control.update({
        'panels': [
          for (final (i, size) in sizes.indexed)
            Control.fromMap(
              {
                ..._panel(i, {'size': size}),
                '_i': first + 10 * i,
              },
              group.backend,
              parent: group.control,
            ),
        ],
      }, shouldNotify: true);
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      for (final (i, size) in sizes.indexed) {
        expect(group.shown(i), closeTo(size, 0.005));
      }
    }
    await group.drag(0, 0.1);
    expect(group.sizes, _close([0.5, 0.5]));
  });

  testWidgets('default_size sets the sizes until size is written', (
    tester,
  ) async {
    final group = await _pump(tester, [
      {'default_size': 0.8},
      {'default_size': 0.2},
    ]);
    expect(group.shown(0), closeTo(0.8, 0.005));
    expect(group.sizes, [null, null]);
    await group.drag(0, -0.2);
    expect(group.sizes, _close([0.6, 0.4]));
  });

  group('fitSizes', () {
    test('scales the weights to the total', () {
      final sizes = fitSizes(
        [0.3, 0.4, 0.3],
        0.5,
        minSizes: [0, 0, 0],
        maxSizes: [1, 1, 1],
      );
      expect(sizes, _close([0.15, 0.2, 0.15]));
    });

    test('gives the space a minimum takes from the other sizes', () {
      final sizes = fitSizes(
        [0.3, 0.4],
        0.6,
        minSizes: [0.3, 0],
        maxSizes: [1, 1],
      );
      expect(sizes, _close([0.3, 0.3]));
    });

    test('shares the space a maximum frees in the weights\' ratio', () {
      final sizes = fitSizes(
        [0.6, 0.1, 0.3],
        1,
        minSizes: [0, 0, 0],
        maxSizes: [0.4, 1, 1],
      );
      expect(sizes, _close([0.4, 0.15, 0.45]));
    });

    test('keeps every size within its limits when both bind', () {
      final sizes = fitSizes(
        [0.05, 0.9, 0.05],
        1,
        minSizes: [0.2, 0, 0.1],
        maxSizes: [1, 0.6, 1],
      )!;
      expect(sizes.reduce((a, b) => a + b), closeTo(1, 1e-9));
      expect(sizes[0], greaterThanOrEqualTo(0.2));
      expect(sizes[1], lessThanOrEqualTo(0.6));
      expect(sizes[2], greaterThanOrEqualTo(0.1));
    });

    test('returns null when the limits can\'t fill the total', () {
      expect(
        fitSizes([0.5, 0.5], 1, minSizes: [0, 0], maxSizes: [0.3, 0.3]),
        isNull,
      );
      expect(
        fitSizes([0.5, 0.5], 0.5, minSizes: [0.3, 0.3], maxSizes: [1, 1]),
        isNull,
      );
    });
  });
}
