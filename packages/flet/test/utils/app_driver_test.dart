import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flet/src/utils/app_driver.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

/// Records the events controls send to Python.
class _EventBackend extends FletBackend {
  _EventBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [FletCoreExtension()],
            multiView: false);

  final events = <(int, String, dynamic)>[];

  @override
  void triggerControlEvent(Control control, String eventName, [dynamic data]) {
    events.add((control.id, eventName, data));
  }
}

final _appKey = GlobalKey();

/// Shows [control] as the whole app, optionally with [overlay] on top.
Future<_EventBackend> _pump(WidgetTester tester, Map<String, dynamic> control,
    {Widget? overlay}) async {
  final backend = _EventBackend();
  final c = Control.fromMap(control, backend);
  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: backend,
      child: MaterialApp(
          home: Scaffold(
              body: Stack(children: [
        Positioned.fill(
            child:
                KeyedSubtree(key: _appKey, child: ControlWidget(control: c))),
        if (overlay != null) Positioned.fill(child: overlay),
      ])))));
  return backend;
}

AppDriver _driver() => AppDriver(_appKey.currentContext as Element);

/// Runs [future] while pumping frames, as `act` waits for frames and delays.
Future<T> _run<T>(WidgetTester tester, Future<T> future) async {
  T? result;
  var done = false;
  future.then((v) {
    result = v;
    done = true;
  });
  for (var i = 0; i < 100 && !done; i++) {
    await tester.pump(const Duration(milliseconds: 20));
  }
  expect(done, isTrue, reason: "act() didn't finish");
  return result as T;
}

Map<String, dynamic> _form() => {
      '_c': 'Column',
      '_i': 1,
      'controls': [
        {'_c': 'Text', '_i': 2, 'value': 'Count: 0'},
        {
          '_c': 'FilledButton',
          '_i': 3,
          'content': 'Add',
          'on_click': true,
        },
        {
          '_c': 'TextField',
          '_i': 4,
          'key': 'name',
          'label': 'Name',
          'on_change': true,
          'on_submit': true,
        },
        {
          '_c': 'TextField',
          '_i': 5,
          'label': 'Password',
          'password': true,
          'value': 'secret',
        },
        {
          '_c': 'FilledButton',
          '_i': 6,
          'content': 'Off',
          'disabled': true,
          'on_click': true,
        },
      ],
    };

/// A list of [n] buttons, 50 pixels each, built lazily.
Map<String, dynamic> _list(int n,
        {bool reverse = false, bool onScroll = false}) =>
    {
      '_c': 'ListView',
      '_i': 1,
      'item_extent': 50,
      if (reverse) 'reverse': true,
      if (onScroll) 'on_scroll': true,
      'controls': [
        for (var i = 0; i < n; i++)
          {
            '_c': 'FilledButton',
            '_i': 100 + i,
            'content': 'Item $i',
            'on_click': true,
          },
      ],
    };

ScrollPosition _position(WidgetTester tester) =>
    tester.state<ScrollableState>(find.byType(Scrollable).first).position;

Future<Map<String, dynamic>> _step(
        WidgetTester tester, Map<String, dynamic> step,
        {String pointer = 'touch'}) async =>
    ((await _run(tester, _driver().act([step], pointer: pointer)))['steps']
            as List)
        .single as Map<String, dynamic>;

void main() {
  testWidgets('describe lists what is on screen, not layout', (tester) async {
    await _pump(tester, _form());
    final result = _driver().describe();
    final controls = result['controls'] as List;
    final byId = {for (final c in controls) c['id']: c};

    expect(byId.containsKey(1), isFalse, reason: 'a Column is layout');
    expect(byId[2]['text'], 'Count: 0');
    expect(byId[3]['type'], 'FilledButton');
    expect(byId[3]['text'], 'Add');
    expect(byId[3]['events'], ['click']);
    expect(byId[4]['key'], 'name');
    expect(byId[4]['text'], 'Name');
    expect(byId[5].containsKey('value'), isFalse, reason: 'never a password');
    expect(byId[6]['disabled'], isTrue);
    // The button's label isn't listed again as a separate label.
    expect(controls.where((c) => c['text'] == 'Add'), hasLength(1));
    final rect = byId[3]['rect'] as List;
    expect(rect[2], greaterThan(0));
    expect(result['truncated'], isFalse);
  });

  testWidgets('tap by text fires on_click', (tester) async {
    final backend = await _pump(tester, _form());
    final result = await _run(
        tester,
        _driver().act([
          {
            'action': 'tap',
            'target': {'text': 'Add'}
          }
        ]));
    final step = (result['steps'] as List).single;
    expect(step['status'], 'ok');
    expect(step['target']['id'], 3);
    expect(backend.events.map((e) => (e.$1, e.$2)), contains((3, 'click')));
  });

  testWidgets('enter_text fires on_change, submit fires on_submit',
      (tester) async {
    final backend = await _pump(tester, _form());
    final result = await _run(
        tester,
        _driver().act([
          {
            'action': 'enter_text',
            'target': {'key': 'name'},
            'text': 'Ada',
            'submit': true,
          }
        ]));
    expect((result['steps'] as List).single['status'], 'ok');
    expect(backend.events, contains((4, 'change', 'Ada')));
    expect(backend.events.map((e) => (e.$1, e.$2)), contains((4, 'submit')));
  });

  testWidgets('a disabled or missing target fails and stops the steps',
      (tester) async {
    final backend = await _pump(tester, _form());
    final result = await _run(
        tester,
        _driver().act([
          {
            'action': 'tap',
            'target': {'text': 'Off'}
          },
          {
            'action': 'tap',
            'target': {'text': 'Add'}
          },
        ]));
    final steps = result['steps'] as List;
    expect(steps, hasLength(1));
    expect(steps.single['status'], 'disabled');
    expect(backend.events, isEmpty);

    final missing = await _run(
        tester,
        _driver().act([
          {
            'action': 'tap',
            'target': {'text': 'Count: 99'}
          }
        ]));
    final step = (missing['steps'] as List).single;
    expect(step['status'], 'not_found');
    expect((step['candidates'] as List).first['text'], 'Count: 0');
  });

  testWidgets('a control under something else is covered, not tapped',
      (tester) async {
    final backend = await _pump(tester, _form(),
        overlay: const ModalBarrier(color: Color(0x80000000)));
    final described = _driver().describe()['controls'] as List;
    expect(described.firstWhere((c) => c['id'] == 3)['covered'], isTrue);

    final result = await _run(
        tester,
        _driver().act([
          {
            'action': 'tap',
            'target': {'id': 3}
          }
        ]));
    expect((result['steps'] as List).single['status'], 'covered');
    expect(backend.events, isEmpty);
  });

  testWidgets('tap_at taps a point in app pixels', (tester) async {
    final backend = await _pump(tester, _form());
    final button = (_driver().describe()['controls'] as List)
        .firstWhere((c) => c['id'] == 3);
    final r = button['rect'] as List;
    final result = await _run(
        tester,
        _driver().act([
          {'action': 'tap_at', 'x': r[0] + r[2] / 2, 'y': r[1] + r[3] / 2},
          {'action': 'tap_at', 'x': -5, 'y': 10},
        ], pointer: 'mouse'));
    final steps = result['steps'] as List;
    expect(steps.first['status'], 'ok');
    expect(steps.last['status'], 'error');
    expect(backend.events.map((e) => (e.$1, e.$2)), contains((3, 'click')));
  });

  for (final behavior in [
    HitTestBehavior.opaque,
    HitTestBehavior.translucent
  ]) {
    testWidgets('tap_at refuses a point under a $behavior host overlay',
        (tester) async {
      var hostReceivedPointer = false;
      final backend = await _pump(tester, _form(),
          overlay: Listener(
              behavior: behavior,
              onPointerDown: (_) => hostReceivedPointer = true));
      final center = tester.getCenter(find.text('Add'));
      final point = center - tester.getTopLeft(find.byKey(_appKey));
      final result = await _run(
          tester,
          _driver().act([
            {'action': 'tap_at', 'x': point.dx, 'y': point.dy}
          ]));
      expect((result['steps'] as List).single['status'], 'covered');
      expect(hostReceivedPointer, isFalse);
      expect(backend.events, isEmpty);
    });
  }

  for (final status in ['covered', 'read_only']) {
    testWidgets('enter_text leaves a $status field untouched', (tester) async {
      final backend = await _pump(
          tester,
          {
            '_c': 'TextField',
            '_i': 1,
            'value': 'Original',
            'read_only': status == 'read_only',
            'on_change': true,
            'on_submit': true,
          },
          overlay: status == 'covered' ? const ModalBarrier() : null);
      final result = await _run(
          tester,
          _driver().act([
            {
              'action': 'enter_text',
              'target': {'id': 1},
              'text': 'Changed',
              'submit': true,
            }
          ]));
      expect((result['steps'] as List).single['status'], status);
      final editable = tester.widget<EditableText>(find.byType(EditableText));
      expect(editable.controller.text, 'Original');
      expect(editable.focusNode.hasFocus, isFalse);
      expect(backend.events, isEmpty);
    });
  }

  testWidgets('a dependent tap waits for the guest to update', (tester) async {
    final backend = await _pump(tester, _form());
    final batch = _driver().act([
      {
        'action': 'tap',
        'target': {'text': 'Add'}
      },
      {
        'action': 'tap',
        'target': {'text': 'Continue'}
      },
    ]);
    await tester.pump(const Duration(milliseconds: 50));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 200));
    expect(backend.events.where((e) => e.$2 == 'click'), hasLength(1));
    backend.updateControl(6, {'content': 'Continue', 'disabled': false},
        python: false, notify: true);
    final result = await _run(tester, batch);
    expect((result['steps'] as List).map((s) => s['status']), ['ok', 'ok']);
    expect(
        backend.events.where((e) => e.$2 == 'click').map((e) => e.$1), [3, 6]);
  });

  testWidgets('a missing dependent target times out and stops the batch',
      (tester) async {
    final backend = await _pump(tester, _form());
    final result = await _run(
        tester,
        _driver().act([
          {
            'action': 'tap',
            'target': {'text': 'Add'}
          },
          {
            'action': 'tap',
            'target': {'text': 'Count: 99'}
          },
          {
            'action': 'tap',
            'target': {'text': 'Add'}
          },
        ], targetTimeout: const Duration(milliseconds: 100)));
    final steps = result['steps'] as List;
    expect(steps.map((s) => s['status']), ['ok', 'not_found']);
    expect(steps.last['candidates'].first['text'], 'Count: 0');
    expect(backend.events.where((e) => e.$2 == 'click'), hasLength(1));
  });

  testWidgets('text drawn without its own control is listed as a label',
      (tester) async {
    await _pump(tester, {
      '_c': 'ListTile',
      '_i': 1,
      'title': 'Groceries',
      'subtitle': 'Nov 21',
      'on_click': true,
    });
    final controls = _driver().describe()['controls'] as List;
    expect(controls.first['type'], 'ListTile');
    expect(controls.first['text'], 'Groceries');
    final label = controls.firstWhere((c) => c['text'] == 'Nov 21');
    expect(label['type'], 'label');
    expect(label['in'], 1);
    expect(controls.where((c) => c['text'] == 'Groceries'), hasLength(1));
  });

  testWidgets('icons and labels repeated by an inner Text are left out',
      (tester) async {
    await _pump(tester, {
      '_c': 'Column',
      '_i': 1,
      'controls': [
        {
          '_c': 'IconButton',
          '_i': 2,
          'icon': 65604, // ft.Icons.ADD
          'tooltip': 'Increment',
          'on_click': true,
        },
        {
          '_c': 'ListTile',
          '_i': 3,
          'title': {'_c': 'Text', '_i': 4, 'value': 'Row 0'},
          'on_click': true,
        },
      ],
    });
    final controls = _driver().describe()['controls'] as List;
    expect(controls.map((c) => c['id']), [2, 3]);
    expect(controls.last['text'], 'Row 0');
  });

  testWidgets('a hint inside a field is covered only when the field is',
      (tester) async {
    await _pump(tester, {
      '_c': 'TextField',
      '_i': 1,
      'label': 'Amount',
      'hint_text': '0.00',
      'on_change': true,
    });
    final controls = _driver().describe()['controls'] as List;
    final hint = controls.where((c) => c['text'] == '0.00');
    for (final c in hint) {
      expect(c['covered'], isNull);
    }
  });

  testWidgets('describe lists scrolling areas with content to show',
      (tester) async {
    await _pump(tester, _list(100));
    final areas = _driver().describe()['scrollables'] as List;
    expect(areas, [
      {
        'id': 1,
        'type': 'ListView',
        'axis': 'vertical',
        'rect': [0, 0, 800, 600],
        'before': 0,
        'after': 4400,
      }
    ]);
    // Nothing to scroll: nothing listed.
    await _pump(tester, _form());
    expect(_driver().describe()['scrollables'], isEmpty);
  });

  testWidgets('scroll by dy moves the list, up to its ends', (tester) async {
    await _pump(tester, _list(100));
    var step = await _step(tester, {'action': 'scroll', 'dy': 300});
    expect(step['status'], 'ok');
    expect(step['target'], {'id': 1, 'type': 'ListView'});
    expect(step['scrolled'], 300);
    expect(step['before'], 300);
    expect(_position(tester).pixels, 300);

    step = await _step(tester, {'action': 'scroll', 'dy': -1000});
    expect(step['scrolled'], -300);
    expect(step['before'], 0);
  });

  testWidgets(
      'scroll on a reversed list: positive dy still shows what is below',
      (tester) async {
    await _pump(tester, _list(100, reverse: true));
    var areas = _driver().describe()['scrollables'] as List;
    expect(areas.single['before'], 4400);
    expect(areas.single['after'], 0);
    final step = await _step(tester, {'action': 'scroll', 'dy': -300});
    expect(step['scrolled'], -300);
    expect(step['before'], 4100);
    expect(step['after'], 300);
  });

  testWidgets('scroll to pages a lazy list until the target is built',
      (tester) async {
    final backend = await _pump(tester, _list(100));
    final result = await _run(
        tester,
        _driver().act([
          {
            'action': 'scroll',
            'to': {'text': 'Item 80'}
          },
          {
            'action': 'tap',
            'target': {'text': 'Item 80'}
          },
        ]));
    final steps = result['steps'] as List;
    expect(steps[0]['status'], 'ok');
    expect(steps[0]['target']['id'], 180);
    expect(steps[1]['status'], 'ok');
    expect(backend.events.map((e) => (e.$1, e.$2)), contains((180, 'click')));
    // In the middle of the list's viewport.
    final item = (_driver().describe()['controls'] as List)
        .firstWhere((c) => c['id'] == 180);
    expect((item['rect'][1] as num) + 25, closeTo(300, 1));
  });

  testWidgets('scroll to a missing target leaves the list where it was',
      (tester) async {
    await _pump(tester, _list(100));
    await _step(tester, {'action': 'scroll', 'dy': 500});
    final step = await _step(tester, {
      'action': 'scroll',
      'to': {'text': 'Nope'}
    });
    expect(step['status'], 'not_found');
    expect(step['searched'], {'id': 1, 'type': 'ListView'});
    expect(_position(tester).pixels, 500);
  });

  testWidgets('scroll to a control a scrolling column has built',
      (tester) async {
    await _pump(tester, {
      '_c': 'Column',
      '_i': 1,
      'scroll': 'auto',
      'controls': [
        for (var i = 0; i < 40; i++)
          {
            '_c': 'FilledButton',
            '_i': 100 + i,
            'content': 'Item $i',
            'on_click': true,
          },
      ],
    });
    List ids() =>
        (_driver().describe()['controls'] as List).map((c) => c['id']).toList();
    expect(ids(), isNot(contains(135)));
    final step = await _step(tester, {
      'action': 'scroll',
      'to': {'text': 'Item 35'}
    });
    expect(step['status'], 'ok');
    expect(ids(), contains(135));
  });

  testWidgets('scroll to pages for an exact match before a containing one',
      (tester) async {
    await _pump(tester, _list(100));
    await _step(tester, {'action': 'scroll', 'dy': 3900});
    // "Item 80" is built, contains "Item 8" and mustn't stop the search.
    var step = await _step(tester, {
      'action': 'scroll',
      'to': {'text': 'Item 8'}
    });
    expect(step['status'], 'ok');
    expect(step['target']['id'], 108);
    expect(_position(tester).pixels, lessThan(500));
    // With no exact match anywhere, a containing one is taken.
    step = await _step(tester, {
      'action': 'scroll',
      'to': {'text': 'item 99'}
    });
    expect(step['status'], 'ok');
    expect(step['target']['id'], 199);
  });

  testWidgets('scroll to sends on_scroll for one scroll, not for paging',
      (tester) async {
    final backend = await _pump(tester, _list(100, onScroll: true));
    List scrolls(String type) => backend.events
        .where((e) => e.$2 == 'scroll' && e.$3['event_type'] == type)
        .toList();
    await _step(tester, {
      'action': 'scroll',
      'to': {'text': 'Nope'}
    });
    expect(backend.events.where((e) => e.$2 == 'scroll'), isEmpty);
    final step = await _step(tester, {
      'action': 'scroll',
      'to': {'text': 'Item 80'}
    });
    expect(step['status'], 'ok');
    expect(scrolls('start'), isNotEmpty);
    expect(scrolls('start').length, lessThanOrEqualTo(2));
    expect(scrolls('end').length, scrolls('start').length);
    expect(scrolls('end').last.$3['pixels'], _position(tester).pixels);
  });

  testWidgets('scroll under a modal barrier is covered, as a tap is',
      (tester) async {
    await _pump(tester, _list(100), overlay: const ModalBarrier());
    final areas = _driver().describe()['scrollables'] as List;
    expect(areas.single['covered'], true);
    var step = await _step(tester, {'action': 'scroll', 'dy': 300});
    expect(step['status'], 'covered');
    expect(step['target'], {'id': 1, 'type': 'ListView'});
    step = await _step(tester, {
      'action': 'scroll',
      'to': {'text': 'Item 80'}
    });
    expect(step['status'], 'covered');
    expect(_position(tester).pixels, 0);
  });

  testWidgets('a target that waits uses the app root as it is then',
      (tester) async {
    final backend = _EventBackend();
    Widget host(Widget child) => ChangeNotifierProvider<FletBackend>.value(
        value: backend,
        child: MaterialApp(
            home: Scaffold(body: KeyedSubtree(key: _appKey, child: child))));
    Widget button(String text) => ControlWidget(
            control: Control.fromMap({
          '_c': 'FilledButton',
          '_i': 3,
          'content': text,
          'on_click': true,
        }, backend));
    await tester.pumpWidget(host(SizedBox.expand(child: button('Wait'))));
    final future = _driver().act([
      {'action': 'wait', 'ms': 0},
      {
        'action': 'tap',
        'target': {'text': 'Go'}
      },
    ]);
    // The tap is waiting for "Go" when the root's render box is replaced.
    for (var i = 0; i < 3; i++) {
      await tester.pump(const Duration(milliseconds: 20));
    }
    await tester.pumpWidget(
        host(Padding(padding: const EdgeInsets.all(8), child: button('Go'))));
    final steps = (await _run(tester, future))['steps'] as List;
    expect(steps.last['status'], 'ok');
    expect(backend.events.map((e) => (e.$1, e.$2)), contains((3, 'click')));
  });

  testWidgets('scroll takes one of dy and dx', (tester) async {
    await _pump(tester, _list(10));
    expect(
        (await _step(
            tester, {'action': 'scroll', 'dx': 10, 'dy': 10}))['error'],
        'scroll takes dy or dx, not both.');
    expect((await _step(tester, {'action': 'scroll'}))['error'],
        'scroll needs to (a target), dy or dx.');
  });

  testWidgets('scroll with nothing to scroll fails', (tester) async {
    await _pump(tester, _form());
    final step = await _step(tester, {'action': 'scroll', 'dy': 100});
    expect(step['status'], 'not_found');
    expect(step['error'], 'Nothing on screen scrolls vertically.');
  });

  testWidgets('a touch drag scrolls a list and does not fling', (tester) async {
    await _pump(tester, _list(100));
    final step = await _step(tester, {
      'action': 'drag',
      'target': {'text': 'Item 5'},
      'dy': -200,
    });
    expect(step['status'], 'ok');
    expect(step['point'], [400, 275]);
    expect(step['to'], [400, 75]);
    final after = _position(tester).pixels;
    // The touch slop is taken before the list moves.
    expect(after, inInclusiveRange(150, 200));
    await tester.pump(const Duration(seconds: 1));
    expect(_position(tester).pixels, after);
  });

  testWidgets('drag moves a slider', (tester) async {
    final backend = await _pump(tester, {
      '_c': 'Slider',
      '_i': 1,
      'min': 0,
      'max': 100,
      'value': 0,
      'on_change': true,
    });
    final step = await _step(tester, {
      'action': 'drag',
      'target': {'type': 'Slider'},
      'dx': 200,
    });
    expect(step['status'], 'ok');
    final changes =
        backend.events.where((e) => e.$1 == 1 && e.$2 == 'change').toList();
    expect(changes, isNotEmpty);
    expect(changes.last.$3 as num, greaterThan(50));
  });

  testWidgets('drag needs a target or a point, and a distance', (tester) async {
    await _pump(tester, _list(10));
    expect((await _step(tester, {'action': 'drag', 'dy': 10}))['error'],
        'drag needs a target, or x and y.');
    expect(
        (await _step(tester, {
          'action': 'drag',
          'x': 10,
          'y': 10,
        }))['error'],
        'drag needs dx or dy.');
  });
}
