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

/// Shows a control of [type] with [props] under a Flet theme with the
/// expressive style, and returns the size it takes.
Future<Size> _expressiveSize(WidgetTester tester, String type,
    [Map<String, dynamic> props = const {},
    Map<String, dynamic> theme = const {}]) async {
  final backend = FletBackend(
      pageUri: Uri.parse('http://localhost'),
      assetsDir: '',
      extensions: [FletCoreExtension()],
      multiView: false);
  final button = Control.fromMap(
      {'_c': type, '_i': 1, 'content': 'Label', ...props}, backend);
  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: backend,
      child: MaterialApp(
          home: Builder(
              builder: (context) => Theme(
                  data: parseTheme({
                    'style_variant': 'material3Expressive',
                    ...theme,
                  }, context, Brightness.light),
                  child: Scaffold(
                      body: Center(child: ControlWidget(control: button))))))));
  await tester.pumpAndSettle();
  return tester.getSize(find
      .descendant(
          of: find.byType(ControlWidget), matching: find.byType(Material))
      .first);
}

/// The background of the only button shown.
Color? _background(WidgetTester tester) => tester
    .widget<Material>(find
        .descendant(
            of: find.byType(ControlWidget), matching: find.byType(Material))
        .first)
    .color;

void main() {
  group('An expressive button', () {
    for (final type in [
      'Button',
      'FilledButton',
      'FilledTonalButton',
      'OutlinedButton',
      'TextButton'
    ]) {
      testWidgets('$type has the height of its size', (tester) async {
        for (final (size, height) in [
          ('xSmall', 32.0),
          ('small', 40.0),
          ('medium', 56.0),
          ('large', 96.0),
          ('xLarge', 136.0),
        ]) {
          final result = await _expressiveSize(tester, type, {
            'style': {'size_variant': size}
          });
          expect(result.height, height, reason: size);
        }
      });
    }

    testWidgets('keeps its own colors when only its size is set',
        (tester) async {
      await _expressiveSize(tester, 'FilledButton');
      final color = _background(tester);
      await _expressiveSize(tester, 'FilledButton', {
        'style': {'size_variant': 'medium'}
      });
      expect(_background(tester), color);
      expect(
          tester
              .widget<Material>(find
                  .descendant(
                      of: find.byType(FilledButton),
                      matching: find.byType(Material))
                  .first)
              .elevation,
          0);
    });

    testWidgets('changes color when it is selected', (tester) async {
      await _expressiveSize(tester, 'FilledButton', {'selected': false});
      final unselected = _background(tester);
      await _expressiveSize(tester, 'FilledButton', {'selected': true});
      expect(_background(tester), isNot(unselected));
    });

    testWidgets('keeps the font size of its size when a font is set',
        (tester) async {
      await _expressiveSize(tester, 'FilledButton', {
        'style': {
          'size_variant': 'xLarge',
          'text_style': {'font_family': 'Courier'}
        }
      });
      final style =
          tester.renderObject<RenderParagraph>(find.text('Label')).text.style!;
      expect(style.fontSize, 32);
      expect(style.fontFamily, 'Courier');
    });

    testWidgets('uses the size of its theme', (tester) async {
      final size = await _expressiveSize(tester, 'FilledButton', {}, {
        'filled_button_theme': {
          'style': {'size_variant': 'large'}
        }
      });
      expect(size.height, 96);
    });
  });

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
