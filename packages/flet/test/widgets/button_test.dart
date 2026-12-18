import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

/// Shows a `Button` with [style] and the label `Label` in an app whose theme
/// uses the `Consolas` font, and returns the label's text style.
Future<TextStyle> _labelStyle(WidgetTester tester,
    {Map<String, dynamic>? style}) async {
  final backend = FletBackend(
      pageUri: Uri.parse('http://localhost'),
      assetsDir: '',
      extensions: [FletCoreExtension()],
      multiView: false);
  final button = Control.fromMap({
    '_c': 'Button',
    '_i': 1,
    'content': 'Label',
    if (style != null) 'style': style,
  }, backend);
  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: backend,
      child: MaterialApp(
          theme: ThemeData(fontFamily: 'Consolas'),
          home:
              Scaffold(body: Center(child: ControlWidget(control: button))))));
  await tester.pumpAndSettle();
  final paragraph = tester.renderObject<RenderParagraph>(find.text('Label'));
  return paragraph.text.style!;
}

void main() {
  group('Button text_style', () {
    testWidgets('keeps the theme font when only the size is set',
        (tester) async {
      final style = await _labelStyle(tester, style: {
        'text_style': {'size': 20}
      });
      expect(style.fontFamily, 'Consolas');
      expect(style.fontSize, 20);
    });

    testWidgets('uses the font family it sets', (tester) async {
      final style = await _labelStyle(tester, style: {
        'text_style': {'size': 20, 'font_family': 'Courier'}
      });
      expect(style.fontFamily, 'Courier');
      expect(style.fontSize, 20);
    });

    testWidgets('keeps the default label style without text_style',
        (tester) async {
      final style = await _labelStyle(tester);
      expect(style.fontFamily, 'Consolas');
      expect(style.fontSize, 14);
    });
  });
}
