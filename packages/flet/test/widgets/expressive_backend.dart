import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

/// Records the events and property changes controls send to Python.
class RecordingBackend extends FletBackend {
  RecordingBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [FletCoreExtension()],
            multiView: false);

  /// The id of the control, the event's name and its data.
  final events = <(int, String, dynamic)>[];

  @override
  void triggerControlEvent(Control control, String eventName, [dynamic data]) {
    events.add((control.id, eventName, data));
  }

  @override
  void updateControl(int id, Map<String, dynamic> props,
      {bool dart = true, bool python = true, bool notify = false}) {
    super.updateControl(id, props, dart: dart, python: false, notify: notify);
  }
}

/// Shows [control] at [alignment] of the page.
Future<void> pumpControl(
        WidgetTester tester, FletBackend backend, Control control,
        {Alignment alignment = Alignment.center,
        TextDirection textDirection = TextDirection.ltr,
        bool disableAnimations = false}) =>
    tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
        value: backend,
        child: MaterialApp(
            home: Builder(
                builder: (context) => MediaQuery(
                    data: MediaQuery.of(context)
                        .copyWith(disableAnimations: disableAnimations),
                    child: Directionality(
                        textDirection: textDirection,
                        child: Scaffold(
                            body:
                                Align(alignment: alignment, child: ControlWidget(control: control)))))))));
