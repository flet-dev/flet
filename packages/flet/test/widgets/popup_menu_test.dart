import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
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
}

void main() {
  testWidgets(
      'an open popup menu shows changes to its items\' content, disabled, '
      'checked and divider state', (tester) async {
    final backend = _Backend();
    final button = Control.fromMap({
      '_c': 'PopupMenuButton',
      '_i': 1,
      'items': [
        {'_c': 'PopupMenuItem', '_i': 2, 'content': 'One', 'disabled': true},
        {'_c': 'PopupMenuItem', '_i': 3, 'content': 'Two', 'checked': false},
        {'_c': 'PopupMenuItem', '_i': 4, 'content': 'Three'},
      ],
    }, backend);
    Control item(int index) => button.children('items')[index];
    PopupMenuItem<String> menuItem(String text) =>
        tester.widget<PopupMenuItem<String>>(find.ancestor(
            of: find.text(text), matching: find.byType(PopupMenuItem<String>)));

    await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: backend,
      child: MaterialApp(
        home: Scaffold(body: Center(child: ControlWidget(control: button))),
      ),
    ));
    await tester.tap(find.byType(PopupMenuButton<String>));
    await tester.pumpAndSettle();
    expect(menuItem('One').enabled, isFalse);
    expect(find.byIcon(Icons.done), findsNothing);

    item(0).update({'content': 'Uno', 'disabled': false}, shouldNotify: true);
    item(1).update({'checked': true}, shouldNotify: true);
    item(2).update({'content': null}, shouldNotify: true);
    await tester.pumpAndSettle();

    expect(find.text('One'), findsNothing);
    expect(menuItem('Uno').enabled, isTrue);
    expect(find.byIcon(Icons.done), findsOneWidget);
    expect(find.text('Three'), findsNothing);
    expect(find.byType(PopupMenuDivider), findsOneWidget);
  });
}
