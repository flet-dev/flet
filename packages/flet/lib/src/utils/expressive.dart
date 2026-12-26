import 'package:material_ui/material_ui.dart';

import '../models/control.dart';
import 'enums.dart';
import 'numbers.dart';

/// The color roles of a button in an expressive button group or split button.
enum ExpressiveButtonVariant { filled, tonal, outlined, elevated }

/// The Material 3 Expressive measurements of a button size.
extension ExpressiveButtonSize on ButtonSizeVariant {
  T _pick<T>(T xSmall, T small, T medium, T large, T xLarge) => switch (this) {
        ButtonSizeVariant.xSmall => xSmall,
        ButtonSizeVariant.small => small,
        ButtonSizeVariant.medium => medium,
        ButtonSizeVariant.large => large,
        ButtonSizeVariant.xLarge => xLarge,
      };

  /// The height of the button.
  double get height => _pick(32, 40, 56, 96, 136);

  /// The space between an edge of the button and its content.
  double get horizontalPadding => _pick(12, 16, 24, 48, 64);

  /// The size of the button's icon.
  double get iconSize => _pick(20, 20, 24, 32, 40);

  /// The corner radius of a square button.
  double get squareRadius => _pick(12, 12, 16, 28, 28);

  /// The space between the buttons of a standard button group.
  double get groupSpacing => _pick(18, 12, 8, 8, 8);

  /// The radius of the corners between the buttons of a connected group.
  double get connectedInnerRadius => _pick(4, 8, 8, 16, 20);

  /// [connectedInnerRadius] while a button is pressed.
  double get connectedPressedRadius => _pick(4, 4, 4, 12, 16);

  /// The leading and trailing padding of a split button's main button.
  EdgeInsetsDirectional get splitLeadingPadding => _pick(
      const EdgeInsetsDirectional.only(start: 12, end: 10),
      const EdgeInsetsDirectional.only(start: 16, end: 12),
      const EdgeInsetsDirectional.symmetric(horizontal: 24),
      const EdgeInsetsDirectional.symmetric(horizontal: 48),
      const EdgeInsetsDirectional.symmetric(horizontal: 64));

  /// The horizontal padding of a split button's menu button.
  double get splitTrailingPadding => _pick(13, 13, 15, 29, 43);

  /// The size of the arrow of a split button's menu button.
  double get splitTrailingIconSize => _pick(22, 22, 26, 38, 50);

  /// The radius of the corners between the two parts of a split button.
  double get splitInnerRadius => _pick(4, 4, 4, 8, 12);

  /// [splitInnerRadius] while a part is hovered or pressed.
  double get splitPressedRadius => _pick(8, 12, 12, 20, 20);

  /// The default label style of the button.
  TextStyle? labelStyle(TextTheme theme) => _pick(
      theme.labelLarge,
      theme.labelLarge,
      theme.titleMedium,
      theme.headlineSmall,
      theme.headlineLarge);
}

/// Whether buttons under [context] use the Material 3 Expressive style.
bool usesExpressiveStyle(BuildContext context) =>
    Theme.of(context).useMaterial3 &&
    FilledButtonTheme.variantOf(context) == StyleVariant.material3Expressive;

/// Returns [theme] with [variant] as the style of buttons, icon buttons and
/// floating action buttons, or [theme] itself when [variant] is `null`.
ThemeData withStyleVariant(ThemeData theme, StyleVariant? variant) {
  if (variant == null) return theme;
  return theme.copyWith(
    elevatedButtonTheme: ElevatedButtonThemeData(
        style: theme.elevatedButtonTheme.style, variant: variant),
    filledButtonTheme: FilledButtonThemeData(
        style: theme.filledButtonTheme.style, variant: variant),
    outlinedButtonTheme: OutlinedButtonThemeData(
        style: theme.outlinedButtonTheme.style, variant: variant),
    textButtonTheme: TextButtonThemeData(
        style: theme.textButtonTheme.style, variant: variant),
    iconButtonTheme: IconButtonThemeData(
        style: theme.iconButtonTheme.style, variant: variant),
    floatingActionButtonTheme:
        theme.floatingActionButtonTheme.copyWith(variant: variant),
  );
}

/// Builds a Material 3 Expressive button with the color roles of [variant].
///
/// It must have a [Theme] with [StyleVariant.material3Expressive] above it.
Widget buildExpressiveButton({
  required ExpressiveButtonVariant variant,
  required VoidCallback? onPressed,
  required ButtonStyle style,
  Widget? icon,
  Widget? label,
  bool? isSelected,
  WidgetStatesController? statesController,
}) {
  // The `.icon` constructors only add the icon when there is one.
  final leading = label != null ? icon : null;
  final content = label ?? icon ?? const SizedBox.shrink();
  return switch (variant) {
    ExpressiveButtonVariant.filled => FilledButton.icon(
        onPressed: onPressed,
        style: style,
        isSelected: isSelected,
        statesController: statesController,
        icon: leading,
        label: content),
    ExpressiveButtonVariant.tonal => FilledButton.tonalIcon(
        onPressed: onPressed,
        style: style,
        isSelected: isSelected,
        statesController: statesController,
        icon: leading,
        label: content),
    ExpressiveButtonVariant.outlined => OutlinedButton.icon(
        onPressed: onPressed,
        style: style,
        isSelected: isSelected,
        statesController: statesController,
        icon: leading,
        label: content),
    ExpressiveButtonVariant.elevated => ElevatedButton.icon(
        onPressed: onPressed,
        style: style,
        isSelected: isSelected,
        statesController: statesController,
        icon: leading,
        label: content),
  };
}

/// The shapes of `MaterialShapes` by their lowercase names.
final Map<String, RoundedPolygon> _materialShapes = {
  "circle": MaterialShapes.circle,
  "square": MaterialShapes.square,
  "slanted": MaterialShapes.slanted,
  "arch": MaterialShapes.arch,
  "semicircle": MaterialShapes.semiCircle,
  "oval": MaterialShapes.oval,
  "pill": MaterialShapes.pill,
  "triangle": MaterialShapes.triangle,
  "arrow": MaterialShapes.arrow,
  "fan": MaterialShapes.fan,
  "diamond": MaterialShapes.diamond,
  "clamshell": MaterialShapes.clamShell,
  "pentagon": MaterialShapes.pentagon,
  "gem": MaterialShapes.gem,
  "sunny": MaterialShapes.sunny,
  "verysunny": MaterialShapes.verySunny,
  "cookie4sided": MaterialShapes.cookie4Sided,
  "cookie6sided": MaterialShapes.cookie6Sided,
  "cookie7sided": MaterialShapes.cookie7Sided,
  "cookie9sided": MaterialShapes.cookie9Sided,
  "cookie12sided": MaterialShapes.cookie12Sided,
  "clover4leaf": MaterialShapes.clover4Leaf,
  "clover8leaf": MaterialShapes.clover8Leaf,
  "burst": MaterialShapes.burst,
  "softburst": MaterialShapes.softBurst,
  "boom": MaterialShapes.boom,
  "softboom": MaterialShapes.softBoom,
  "flower": MaterialShapes.flower,
  "puffy": MaterialShapes.puffy,
  "puffydiamond": MaterialShapes.puffyDiamond,
  "ghostish": MaterialShapes.ghostish,
  "pixelcircle": MaterialShapes.pixelCircle,
  "pixeltriangle": MaterialShapes.pixelTriangle,
  "bun": MaterialShapes.bun,
  "heart": MaterialShapes.heart,
};

/// Parses the name of a predefined Material shape, such as `cookie9Sided`.
RoundedPolygon? parseMaterialShape(String? value,
        [RoundedPolygon? defaultValue]) =>
    _materialShapes[value?.toLowerCase()] ?? defaultValue;

/// Parses a [StyleVariant] name.
StyleVariant? parseStyleVariant(String? value, [StyleVariant? defaultValue]) =>
    parseEnum(StyleVariant.values, value, defaultValue);

/// Reads Material 3 Expressive values from a control's properties.
extension ExpressiveParsers on Control {
  ButtonSizeVariant getButtonSizeVariant(String propertyName) => parseEnum(
      ButtonSizeVariant.values,
      getString(propertyName),
      ButtonSizeVariant.small)!;

  ButtonShapeVariant getButtonShapeVariant(String propertyName) => parseEnum(
      ButtonShapeVariant.values,
      getString(propertyName),
      ButtonShapeVariant.round)!;

  ExpressiveButtonVariant getExpressiveButtonVariant(
          String propertyName, ExpressiveButtonVariant defaultValue) =>
      parseEnum(ExpressiveButtonVariant.values, getString(propertyName),
          defaultValue)!;
}
