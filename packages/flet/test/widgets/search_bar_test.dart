import 'package:flet/src/controls/search_bar.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

class _TestBackend extends FletBackend {
  _TestBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [],
            multiView: false);
}

Future<void> _pumpSearchBar(WidgetTester tester, FletBackend backend,
    Map<String, dynamic> properties) async {
  final control = Control(
      id: 1, type: 'SearchBar', properties: properties, backend: backend);
  await tester.pumpWidget(
      MaterialApp(home: Scaffold(body: SearchBarControl(control: control))));
}

void main() {
  late _TestBackend backend;
  setUp(() => backend = _TestBackend());

  group('SearchBar.text_input_action', () {
    testWidgets('is passed to the search bar and the search view',
        (tester) async {
      await _pumpSearchBar(tester, backend, {'text_input_action': 'search'});

      expect(tester.widget<SearchBar>(find.byType(SearchBar)).textInputAction,
          TextInputAction.search);
      expect(
          tester
              .widget<SearchAnchor>(find.byType(SearchAnchor))
              .textInputAction,
          TextInputAction.search);
    });

    testWidgets('is unset by default', (tester) async {
      await _pumpSearchBar(tester, backend, {});

      expect(tester.widget<SearchBar>(find.byType(SearchBar)).textInputAction,
          isNull);
    });
  });
}
