import 'package:cupertino_ui/cupertino_ui.dart' show CupertinoColors;
import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flet/src/utils/colors.dart';
import 'package:flet/src/utils/theme.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

final _light = ThemeData(brightness: Brightness.light);
final _dark = ThemeData(brightness: Brightness.dark);

/// Returns the ARGB value of [name] parsed against [theme].
int? _argb(String name, ThemeData? theme) =>
    parseColor(name, theme)?.toARGB32();

/// A backend with the core controls, for widgets that look it up.
FletBackend _backend() => FletBackend(
    pageUri: Uri.parse('http://localhost'),
    assetsDir: '',
    extensions: [FletCoreExtension()],
    multiView: false);

/// Shows a 100 × 100 `Container` with the `systemBackground` color and
/// [themeMode] in an app whose theme has [pageBrightness], and returns the
/// color it paints.
Future<Color?> _containerColor(WidgetTester tester,
    {required Brightness pageBrightness, required String themeMode}) async {
  final backend = _backend();
  final container = Control.fromMap({
    '_c': 'Container',
    '_i': 2,
    'theme_mode': themeMode,
    'bgcolor': 'systembackground',
    'width': 100,
    'height': 100,
  }, backend);
  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: backend,
      child: MaterialApp(
          theme: ThemeData(brightness: pageBrightness),
          home: Center(child: ControlWidget(control: container)))));
  await tester.pumpAndSettle();
  final decorations = tester
      .widgetList<DecoratedBox>(find.descendant(
          of: find.byType(ControlWidget), matching: find.byType(DecoratedBox)))
      .map((box) => box.decoration)
      .whereType<BoxDecoration>()
      .where((decoration) => decoration.color != null);
  return decorations.first.color;
}

/// Builds a theme with [brightness] from [value] under a parent theme of the
/// opposite brightness.
Future<ThemeData> _parseThemeUnderOppositeParent(WidgetTester tester,
    Map<String, dynamic> value, Brightness brightness) async {
  late ThemeData theme;
  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
    value: _backend(),
    child: Theme(
      data: brightness == Brightness.light ? _dark : _light,
      child: Builder(builder: (context) {
        theme = parseTheme(value, context, brightness);
        return const SizedBox();
      }),
    ),
  ));
  return theme;
}

void main() {
  group("Dynamic Cupertino colors", () {
    test("systemBackground follows the theme brightness", () {
      expect(_argb("systembackground", _light), 0xFFFFFFFF);
      expect(_argb("systembackground", _dark), 0xFF000000);
    });

    test("label follows the theme brightness", () {
      expect(_argb("label", _light), CupertinoColors.label.color.toARGB32());
      expect(_argb("label", _dark), CupertinoColors.label.darkColor.toARGB32());
    });

    test("opacity suffix applies to the resolved color", () {
      final color = parseColor("systembackground,0.5", _dark)!;
      expect(color.r, 0.0);
      expect(color.a, closeTo(0.5, 0.01));
    });

    testWidgets("context resolution follows the ambient theme", (tester) async {
      late Color? resolved;
      await tester.pumpWidget(Theme(
        data: _dark,
        child: Builder(builder: (context) {
          resolved = HexColor.fromString(
              Theme.of(context), "systembackground", null, context);
          return const SizedBox();
        }),
      ));
      expect(resolved?.toARGB32(), 0xFF000000);
    });
  });

  group("Dynamic Cupertino colors under an opposite-brightness parent", () {
    for (final (page, mode, expected) in [
      (Brightness.dark, 'light', 0xFFFFFFFF),
      (Brightness.light, 'dark', 0xFF000000),
    ]) {
      testWidgets(
          "a Container with theme_mode $mode on a ${page.name} page "
          "takes its own brightness", (tester) async {
        final color = await _containerColor(tester,
            pageBrightness: page, themeMode: mode);
        expect(color?.toARGB32(), expected);
      });
    }

    for (final brightness in Brightness.values) {
      testWidgets(
          "a ${brightness.name} theme's switch, tooltip and data table "
          "colors, image filters included, take its brightness",
          (tester) async {
        final theme = await _parseThemeUnderOppositeParent(
            tester,
            {
              'switch_theme': {'thumb_color': 'label'},
              'tooltip_theme': {
                'text_style': {'color': 'label'},
                'decoration': {
                  'bgcolor': 'systembackground',
                  'image': {
                    'src': 'https://example.com/image.png',
                    'color_filter': {'color': 'label', 'blend_mode': 'srcIn'},
                  },
                },
              },
              'data_table_theme': {
                'data_row_color': 'systembackground',
                'decoration': {
                  'image': {
                    'src': 'https://example.com/image.png',
                    'color_filter': {'color': 'label', 'blend_mode': 'srcIn'},
                  },
                },
              },
            },
            brightness);
        final dark = brightness == Brightness.dark;
        final label = (dark
                ? CupertinoColors.label.darkColor
                : CupertinoColors.label.color)
            .toARGB32();
        final background = dark ? 0xFF000000 : 0xFFFFFFFF;

        expect(theme.switchTheme.thumbColor?.resolve({})?.toARGB32(), label);
        expect(theme.tooltipTheme.textStyle?.color?.toARGB32(), label);
        expect(
            (theme.tooltipTheme.decoration as BoxDecoration?)
                ?.color
                ?.toARGB32(),
            background);
        expect(theme.dataTableTheme.dataRowColor?.resolve({})?.toARGB32(),
            background);
        for (final decoration in [
          theme.tooltipTheme.decoration,
          theme.dataTableTheme.decoration,
        ]) {
          expect((decoration as BoxDecoration?)?.image?.colorFilter,
              ColorFilter.mode(Color(label), BlendMode.srcIn));
        }
      });
    }
  });

  group("Cupertino colors with digits in their name", () {
    test("systemGrey2 to systemGrey6 resolve to their colors", () {
      final expected = {
        "systemgrey2": CupertinoColors.systemGrey2,
        "systemgrey3": CupertinoColors.systemGrey3,
        "systemgrey4": CupertinoColors.systemGrey4,
        "systemgrey5": CupertinoColors.systemGrey5,
        "systemgrey6": CupertinoColors.systemGrey6,
      };
      expected.forEach((name, color) {
        expect(_argb(name, _light), color.color.toARGB32(), reason: name);
        expect(_argb(name, _dark), color.darkColor.toARGB32(), reason: name);
      });
    });

    test("systemGrey resolves to systemGrey", () {
      expect(_argb("systemgrey", _light),
          CupertinoColors.systemGrey.color.toARGB32());
    });
  });

  group("Material and hex colors", () {
    test("named Material colors and shades resolve to their colors", () {
      expect(_argb("red", _dark), Colors.red.toARGB32());
      expect(_argb("blue200", _dark), Colors.blue[200]!.toARGB32());
      expect(_argb("white54", _dark), Colors.white54.toARGB32());
      expect(_argb("redaccent100", _light), Colors.redAccent[100]!.toARGB32());
    });

    test("scheme colors come from the theme", () {
      expect(_argb("primary", _dark), _dark.colorScheme.primary.toARGB32());
    });

    test("hex colors and opacity suffixes are parsed", () {
      expect(_argb("#ff0000", _dark), 0xFFFF0000);
      expect(_argb("0x80ff0000", _dark), 0x80FF0000);
      expect(parseColor("red,0.5", _light)!.a, closeTo(0.5, 0.01));
    });
  });
}
