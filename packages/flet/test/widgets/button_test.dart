import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flet/src/utils/theme.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

/// Shows a `Button` with [style] and the label `Label` in an app whose theme
/// is parsed by Flet from [theme], and returns the label's text style.
///
/// The default [theme] only sets the `Consolas` font.
Future<TextStyle> _labelStyle(WidgetTester tester,
    {Map<String, dynamic>? style,
    Map<String, dynamic> theme = const {'font_family': 'Consolas'}}) async {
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
          home: Builder(
              builder: (context) => Theme(
                  data: parseTheme(theme, context, Brightness.light),
                  child: Scaffold(
                      body: Center(child: ControlWidget(control: button))))))));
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

    testWidgets('an explicit NONE decoration removes the theme underline',
        (tester) async {
      const theme = {
        'text_theme': {
          'label_large': {'decoration': 1}
        }
      };
      final underlined = await _labelStyle(tester, theme: theme, style: {
        'text_style': {'size': 20}
      });
      expect(underlined.decoration, TextDecoration.underline);

      final plain = await _labelStyle(tester, theme: theme, style: {
        'text_style': {'size': 20, 'decoration': 0}
      });
      expect(plain.decoration, TextDecoration.none);
    });
  });

  group('Button theme text_style', () {
    testWidgets('keeps the theme label font when only the size is set',
        (tester) async {
      final style = await _labelStyle(tester, theme: {
        'font_family': 'PageFont',
        'text_theme': {
          'label_large': {'font_family': 'LabelFont'}
        },
        'button_theme': {
          'style': {
            'text_style': {'size': 20}
          }
        },
      });
      expect(style.fontFamily, 'LabelFont');
      expect(style.fontSize, 20);
    });

    testWidgets('keeps the default label weight and letter spacing',
        (tester) async {
      final style = await _labelStyle(tester, theme: {
        'button_theme': {
          'style': {
            'text_style': {'size': 20}
          }
        },
      });
      expect(style.fontSize, 20);
      expect(style.fontWeight, FontWeight.w500);
      expect(style.letterSpacing, 0.1);
    });

    testWidgets('a button style changes only what it sets', (tester) async {
      final style = await _labelStyle(tester, theme: {
        'font_family': 'PageFont',
        'button_theme': {
          'style': {
            'text_style': {'font_family': 'ButtonFont'}
          }
        },
      }, style: {
        'text_style': {'size': 20}
      });
      expect(style.fontFamily, 'ButtonFont');
      expect(style.fontSize, 20);
    });

    for (final (weight, value) in [('normal', 400.0), ('bold', 700.0)]) {
      testWidgets(
          'a button weight $weight replaces the theme weight of a '
          'variable font', (tester) async {
        final themeW900 = {
          'text_style': {'weight': 'w900'}
        };
        for (final theme in [
          {
            'button_theme': {'style': themeW900}
          },
          {
            'text_theme': {'label_large': themeW900['text_style']}
          },
        ]) {
          final style = await _labelStyle(tester, theme: theme, style: {
            'text_style': {'weight': weight}
          });
          expect(style.fontVariations, [FontVariation('wght', value)],
              reason: '$theme');
        }
      });
    }
  });
}
