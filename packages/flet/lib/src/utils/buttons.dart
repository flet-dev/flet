import 'package:cupertino_ui/cupertino_ui.dart';
import 'package:material_ui/material_ui.dart';

import '../models/control.dart';
import 'alignment.dart';
import 'borders.dart';
import 'colors.dart';
import 'edge_insets.dart';
import 'enums.dart';
import 'geometry.dart';
import 'mouse.dart';
import 'numbers.dart';
import 'text.dart';
import 'theme.dart';
import 'time.dart';
import 'transforms.dart';
import 'widget_state.dart';

ButtonStyle? parseButtonStyle(dynamic value, ThemeData theme,
    {Color? defaultForegroundColor,
    Color? defaultBackgroundColor,
    Color? defaultOverlayColor,
    Color? defaultShadowColor,
    Color? defaultSurfaceTintColor,
    double? defaultElevation,
    EdgeInsets? defaultPadding,
    BorderSide? defaultBorderSide,
    OutlinedBorder? defaultShape,
    TextStyle? defaultTextStyle,
    ButtonStyle? defaultValue}) {
  if (value == null) return defaultValue;

  WidgetStateProperty<TextStyle?>? parseButtonTextStyle(
      dynamic value, ThemeData theme,
      {TextStyle? defaultTextStyle}) {
    final ts = parseWidgetStateTextStyle(value, theme,
        defaultTextStyle: defaultTextStyle);
    if (ts == null) return null;

    // Match Material button defaults to avoid TextStyle.lerp assertions when
    // animating between states.
    return WidgetStateProperty.resolveWith((Set<WidgetState> states) {
      final resolved = ts.resolve(states);
      return resolved?.copyWith(inherit: false);
    });
  }

  return ButtonStyle(
    foregroundColor: parseWidgetStateColor(value["color"], theme,
        defaultColor: defaultForegroundColor),
    backgroundColor: parseWidgetStateColor(value["bgcolor"], theme,
        defaultColor: defaultBackgroundColor),
    overlayColor: parseWidgetStateColor(value["overlay_color"], theme,
        defaultColor: defaultOverlayColor),
    shadowColor: parseWidgetStateColor(value["shadow_color"], theme,
        defaultColor: defaultShadowColor),
    elevation: parseWidgetStateDouble(value["elevation"],
        defaultDouble: defaultElevation),
    animationDuration: parseDuration(value["animation_duration"]),
    padding: parseWidgetStatePadding(value["padding"],
        defaultPadding: defaultPadding),
    side: getWidgetStateProperty<BorderSide?>(
        value["side"],
        (jv) => parseBorderSide(jv, theme,
            defaultSideColor: theme.colorScheme.outline),
        defaultBorderSide),
    shape: parseWidgetStateOutlinedBorder(value["shape"], theme,
        defaultOutlinedBorder: defaultShape),
    iconColor: parseWidgetStateColor(value["icon_color"], theme,
        defaultColor: defaultForegroundColor),
    alignment: parseAlignment(value["alignment"]),
    enableFeedback: parseBool(value["enable_feedback"]),
    textStyle: parseButtonTextStyle(value["text_style"], theme,
        defaultTextStyle: defaultTextStyle),
    iconSize: parseWidgetStateDouble(value["icon_size"]),
    visualDensity: parseVisualDensity(value["visual_density"]),
    mouseCursor: parseWidgetStateMouseCursor(value["mouse_cursor"]),
    fixedSize: parseWidgetStateSize(value["fixed_size"]),
    maximumSize: parseWidgetStateSize(value["maximum_size"]),
    minimumSize: parseWidgetStateSize(value["minimum_size"]),
    sizeVariant: parseEnum(ButtonSizeVariant.values, value["size_variant"]),
    shapeVariant: parseEnum(ButtonShapeVariant.values, value["shape_variant"]),
    iconButtonWidth:
        parseEnum(IconButtonWidthVariant.values, value["icon_button_width"]),
  );
}

/// Returns [style] with a text style that, in every widget state, starts from
/// [base] (by default the [theme]'s `labelLarge`), applies [themeStyle]'s text
/// style on top, then [style]'s own, so each of them changes only the
/// properties it sets.
///
/// A Material button's default text style is `labelLarge`, and Material uses
/// the first text style it finds (the button's, then its theme's, then the
/// default) as a whole. [theme] is the `Theme.of(context)` of the button, whose
/// text theme is complete and localized. [themeStyle] is the style of the
/// button's component theme, such as `theme.elevatedButtonTheme.style`.
/// When neither [style] nor [themeStyle] has a text style, [style] is returned
/// as is.
ButtonStyle? withInheritedTextStyle(
    ButtonStyle? style, ButtonStyle? themeStyle, ThemeData theme,
    {TextStyle? base}) {
  final local = style?.textStyle;
  final fromTheme = themeStyle?.textStyle;
  if (local == null && fromTheme == null) return style;

  base ??= theme.textTheme.labelLarge;
  final textStyle =
      WidgetStateProperty.resolveWith<TextStyle?>((Set<WidgetState> states) {
    TextStyle? result = base;
    for (final layer in [fromTheme?.resolve(states), local?.resolve(states)]) {
      if (layer == null) continue;
      // `merge()` returns a style with `inherit: false` as is.
      final inheriting = layer.copyWith(inherit: true);
      result = result?.merge(inheriting) ?? inheriting;
    }
    // `inherit: false` matches the Material defaults and avoids TextStyle.lerp
    // assertions when animating between states.
    return result?.copyWith(inherit: false);
  });
  return (style ?? const ButtonStyle()).copyWith(textStyle: textStyle);
}

FloatingActionButtonLocation? parseFloatingActionButtonLocation(dynamic value,
    [FloatingActionButtonLocation? defaultValue]) {
  const Map<String, FloatingActionButtonLocation> fabLocations = {
    "centerdocked": FloatingActionButtonLocation.centerDocked,
    "centerfloat": FloatingActionButtonLocation.centerFloat,
    "centertop": FloatingActionButtonLocation.centerTop,
    "endcontained": FloatingActionButtonLocation.endContained,
    "enddocked": FloatingActionButtonLocation.endDocked,
    "endfloat": FloatingActionButtonLocation.endFloat,
    "endtop": FloatingActionButtonLocation.endTop,
    "minicenterdocked": FloatingActionButtonLocation.miniCenterDocked,
    "minicenterfloat": FloatingActionButtonLocation.miniCenterFloat,
    "minicentertop": FloatingActionButtonLocation.miniCenterTop,
    "miniendfloat": FloatingActionButtonLocation.miniEndFloat,
    "miniendtop": FloatingActionButtonLocation.miniEndTop,
    "ministartdocked": FloatingActionButtonLocation.miniStartDocked,
    "ministartfloat": FloatingActionButtonLocation.miniStartFloat,
    "ministarttop": FloatingActionButtonLocation.miniStartTop,
    "startdocked": FloatingActionButtonLocation.startDocked,
    "startfloat": FloatingActionButtonLocation.startFloat,
    "starttop": FloatingActionButtonLocation.startTop
  };

  try {
    var fabLocationOffset = parseOffset(value);

    return fabLocationOffset != null
        ? CustomFloatingActionButtonLocation(
            dx: fabLocationOffset.dx, dy: fabLocationOffset.dy)
        : defaultValue;
  } catch (e) {
    var key = value.toLowerCase();
    return fabLocations.containsKey(key) ? fabLocations[key]! : defaultValue;
  }
}

class CustomFloatingActionButtonLocation extends FloatingActionButtonLocation {
  final double dx;
  final double dy;

  CustomFloatingActionButtonLocation({required this.dx, required this.dy});

  @override
  Offset getOffset(ScaffoldPrelayoutGeometry scaffoldGeometry) {
    return Offset(scaffoldGeometry.scaffoldSize.width - dx,
        scaffoldGeometry.scaffoldSize.height - dy);
  }

  @override
  bool operator ==(Object other) =>
      other is CustomFloatingActionButtonLocation &&
      other.dx == dx &&
      other.dy == dy;

  @override
  int get hashCode => dx.hashCode + dy.hashCode;

  @override
  String toString() => 'CustomFloatingActionButtonLocation(dx: $dx, dy: $dy)';
}

CupertinoButtonSize? parseCupertinoButtonSize(String? value,
    [CupertinoButtonSize? defaultValue]) {
  return parseEnum(CupertinoButtonSize.values, value, defaultValue);
}

extension ButtonParsers on Control {
  ButtonStyle? getButtonStyle(String propertyName, ThemeData theme,
      {Color? defaultForegroundColor,
      Color? defaultBackgroundColor,
      Color? defaultOverlayColor,
      Color? defaultShadowColor,
      Color? defaultSurfaceTintColor,
      double? defaultElevation,
      EdgeInsets? defaultPadding,
      BorderSide? defaultBorderSide,
      OutlinedBorder? defaultShape,
      ButtonStyle? defaultValue}) {
    return parseButtonStyle(get(propertyName), theme,
        defaultForegroundColor: defaultForegroundColor,
        defaultBackgroundColor: defaultBackgroundColor,
        defaultOverlayColor: defaultOverlayColor,
        defaultShadowColor: defaultShadowColor,
        defaultSurfaceTintColor: defaultSurfaceTintColor,
        defaultElevation: defaultElevation,
        defaultPadding: defaultPadding,
        defaultBorderSide: defaultBorderSide,
        defaultShape: defaultShape,
        defaultValue: defaultValue);
  }

  FloatingActionButtonLocation? getFloatingActionButtonLocation(
      String propertyName,
      [FloatingActionButtonLocation? defaultValue]) {
    return parseFloatingActionButtonLocation(get(propertyName), defaultValue);
  }

  CupertinoButtonSize? getCupertinoButtonSize(String propertyName,
      [CupertinoButtonSize? defaultValue]) {
    return parseCupertinoButtonSize(get(propertyName), defaultValue);
  }
}
