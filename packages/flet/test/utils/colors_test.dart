import 'package:cupertino_ui/cupertino_ui.dart' show CupertinoColors;
import 'package:flet/src/utils/colors.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

final _light = ThemeData(brightness: Brightness.light);
final _dark = ThemeData(brightness: Brightness.dark);

/// Returns the ARGB value of [name] parsed against [theme].
int? _argb(String name, ThemeData? theme) =>
    parseColor(name, theme)?.toARGB32();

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

  group("Digit-suffixed Cupertino colors", () {
    test("systemGrey2 to systemGrey6 resolve to their own colors", () {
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

    test("systemGrey without a digit keeps resolving to systemGrey", () {
      expect(_argb("systemgrey", _light),
          CupertinoColors.systemGrey.color.toARGB32());
    });
  });

  group("Material and hex colors", () {
    test("named Material colors and shades are unchanged", () {
      expect(_argb("red", _dark), Colors.red.toARGB32());
      expect(_argb("blue200", _dark), Colors.blue[200]!.toARGB32());
      expect(_argb("white54", _dark), Colors.white54.toARGB32());
      expect(_argb("redaccent100", _light), Colors.redAccent[100]!.toARGB32());
    });

    test("scheme colors come from the theme", () {
      expect(_argb("primary", _dark), _dark.colorScheme.primary.toARGB32());
    });

    test("hex colors and opacity suffixes are unchanged", () {
      expect(_argb("#ff0000", _dark), 0xFFFF0000);
      expect(_argb("0x80ff0000", _dark), 0x80FF0000);
      expect(parseColor("red,0.5", _light)!.a, closeTo(0.5, 0.01));
    });
  });
}
