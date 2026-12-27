import 'package:flet/src/controls/wavy_progress.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'expressive_backend.dart';

void main() {
  for (final type in ['WavyProgressBar', 'WavyProgressRing']) {
    group(type, () {
      testWidgets('announces its progress, clamped to 100', (tester) async {
        final handle = tester.ensureSemantics();
        final backend = RecordingBackend();
        final control = Control.fromMap(
            {'_c': type, '_i': 1, 'value': 0.6, 'semantics_label': 'Upload'},
            backend);
        await pumpControl(tester, backend, control);
        expect(
            tester.getSemantics(find.bySemanticsLabel('Upload')).value, '60');
        control.update({'value': 1.7}, shouldNotify: true);
        await tester.pump();
        expect(
            tester.getSemantics(find.bySemanticsLabel('Upload')).value, '100');
        handle.dispose();
      });

      testWidgets('stops animating when the progress is complete',
          (tester) async {
        final backend = RecordingBackend();
        final control = Control.fromMap({'_c': type, '_i': 1}, backend);
        await pumpControl(tester, backend, control);
        await tester.pump(const Duration(seconds: 1));
        expect(tester.hasRunningAnimations, isTrue);
        control.update({'value': 1}, shouldNotify: true);
        await tester.pumpAndSettle();
      });

      testWidgets('keeps a still wave when animations are off', (tester) async {
        final backend = RecordingBackend();
        await pumpControl(tester, backend,
            Control.fromMap({'_c': type, '_i': 1, 'value': 0.5}, backend),
            disableAnimations: true);
        await tester.pumpAndSettle();
      });

      for (final size in [0.0, 2.0, 300.0]) {
        testWidgets('paints at a size of $size', (tester) async {
          final backend = RecordingBackend();
          for (final value in [null, 0.0, 0.03, 0.5, 0.99, 1.0]) {
            await pumpControl(
                tester,
                backend,
                Control.fromMap({
                  '_c': type,
                  '_i': 1,
                  'width': size,
                  'height': size,
                  'value': value
                }, backend));
            await tester.pump(const Duration(milliseconds: 700));
            expect(tester.takeException(), isNull);
          }
        });
      }
    });
  }

  testWidgets('an indeterminate bar moves one or two waves along its track',
      (tester) async {
    final backend = RecordingBackend();
    await pumpControl(tester, backend,
        Control.fromMap({'_c': 'WavyProgressBar', '_i': 1}, backend));
    final bar = find.descendant(
        of: find.byType(WavyProgressControl),
        matching: find.byType(CustomPaint));
    // The time that passes before each check, and the waves and the parts of the
    // track that are visible then. A cycle takes 1750 milliseconds.
    for (final (elapsed, waves, tracks) in [
      (0, 0, 1),
      (600, 1, 2),
      (600, 2, 2),
      (550, 0, 1),
    ]) {
      await tester.pump(Duration(milliseconds: elapsed));
      expect(bar, paintsExactlyCountTimes(#drawPath, waves));
      expect(bar, paintsExactlyCountTimes(#drawLine, tracks));
    }
  });

  testWidgets('a bar fits a parent that sizes itself to its content',
      (tester) async {
    final backend = RecordingBackend();
    await pumpControl(
        tester,
        backend,
        Control.fromMap({
          '_c': 'Column',
          '_i': 1,
          'intrinsic_width': true,
          'controls': [
            {'_c': 'Container', '_i': 2, 'width': 200, 'height': 10},
            {'_c': 'WavyProgressBar', '_i': 3, 'value': 1},
          ]
        }, backend));
    expect(tester.takeException(), isNull);
    expect(
        tester
            .getSize(find.descendant(
                of: find.byType(WavyProgressControl),
                matching: find.byType(CustomPaint)))
            .width,
        200);
  });

  testWidgets('a bar in a row takes a default width', (tester) async {
    final backend = RecordingBackend();
    await pumpControl(
        tester,
        backend,
        Control.fromMap({
          '_c': 'Row',
          '_i': 1,
          'controls': [
            {'_c': 'WavyProgressBar', '_i': 2, 'value': 1},
          ]
        }, backend));
    expect(tester.getSize(find.byType(WavyProgressControl)).width, 240);
  });

  testWidgets('the wave grows while the progress changes on every frame',
      (tester) async {
    final backend = RecordingBackend();
    final control = Control.fromMap({
      '_c': 'WavyProgressBar',
      '_i': 1,
      'value': 0.0,
      'wave_speed': 0,
    }, backend);
    await pumpControl(tester, backend, control);
    for (var i = 0; i < 35; i++) {
      control.update({'value': 0.2 + i / 1000}, shouldNotify: true);
      await tester.pump(const Duration(milliseconds: 16));
    }
    // The growth lasts half a second, so it's over.
    expect(tester.hasRunningAnimations, isFalse);
  });
}
