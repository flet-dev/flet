import 'package:flet/src/utils/borders.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  test("A material shape border has the shape it names", () {
    expect(parseOutlinedBorder({"_type": "material", "shape": "heart"}, null),
        MaterialShapeBorder(shape: MaterialShapes.heart));
  });

  test("A material shape border is a circle when Python omits the default", () {
    expect(parseOutlinedBorder({"_type": "material"}, null),
        MaterialShapeBorder(shape: MaterialShapes.circle));
  });

  test("Every predefined shape has a name", () {
    // The names of `MaterialShape` in Python.
    const names = [
      "circle", "square", "slanted", "arch", "semiCircle", "oval", "pill", //
      "triangle", "arrow", "fan", "diamond", "clamShell", "pentagon", "gem",
      "sunny", "verySunny", "cookie4Sided", "cookie6Sided", "cookie7Sided",
      "cookie9Sided", "cookie12Sided", "clover4Leaf", "clover8Leaf", "burst",
      "softBurst", "boom", "softBoom", "flower", "puffy", "puffyDiamond",
      "ghostish", "pixelCircle", "pixelTriangle", "bun", "heart",
    ];
    expect([
      for (final name in names)
        (parseOutlinedBorder({"_type": "material", "shape": name}, null)
                as MaterialShapeBorder)
            .shape
    ], unorderedEquals(MaterialShapes.all));
  });
}
