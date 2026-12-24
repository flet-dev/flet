import 'dart:math';

import 'package:flutter/gestures.dart';
import 'package:material_ui/material_ui.dart';

import '../models/control.dart';
import '../utils/box.dart';
import '../utils/drawing.dart';
import '../utils/numbers.dart';
import 'client_actions.dart';
import 'colors.dart';
import 'enums.dart';
import 'launch_url.dart';
import 'widget_state.dart';

TextStyle? parseTextThemeStyle(String? styleName, BuildContext context) {
  var textTheme = Theme.of(context).textTheme;
  final styles = <String, TextStyle?>{
    "displaylarge": textTheme.displayLarge,
    "displaymedium": textTheme.displayMedium,
    "displaysmall": textTheme.displaySmall,
    "headlinelarge": textTheme.headlineLarge,
    "headlinemedium": textTheme.headlineMedium,
    "headlinesmall": textTheme.headlineSmall,
    "titlelarge": textTheme.titleLarge,
    "titlemedium": textTheme.titleMedium,
    "titlesmall": textTheme.titleSmall,
    "labellarge": textTheme.labelLarge,
    "labelmedium": textTheme.labelMedium,
    "labelsmall": textTheme.labelSmall,
    "bodylarge": textTheme.bodyLarge,
    "bodymedium": textTheme.bodyMedium,
    "bodysmall": textTheme.bodySmall,
  };
  return styles[styleName?.toLowerCase()];
}

FontWeight? parseFontWeight(String? weightName, [FontWeight? defaultWeight]) {
  if (weightName == null) return defaultWeight;
  final weights = <String, FontWeight>{
    "normal": FontWeight.normal,
    "bold": FontWeight.bold,
    "w100": FontWeight.w100,
    "w200": FontWeight.w200,
    "w300": FontWeight.w300,
    "w400": FontWeight.w400,
    "w500": FontWeight.w500,
    "w600": FontWeight.w600,
    "w700": FontWeight.w700,
    "w800": FontWeight.w800,
    "w900": FontWeight.w900,
  };
  return weights[weightName.toLowerCase()] ?? defaultWeight;
}

List<TextSpan> parseTextSpans(List<Control> spans, ThemeData theme,
    [void Function(Control, String, [dynamic eventData])? sendControlEvent,
    BuildContext? context]) {
  return spans
      .map((span) => parseInlineSpan(span, theme, sendControlEvent, context))
      .nonNulls
      .toList();
}

TextSpan? parseInlineSpan(Control span, ThemeData theme,
    [void Function(Control, String, [dynamic eventData])? sendControlEvent,
    BuildContext? context]) {
  span.notifyParent = true;
  var onClick = span.hasEventHandler("click");
  var url = span.getUrl("url");

  return TextSpan(
    text: span.getString("text"),
    style: span.getTextStyle("style", theme),
    spellOut: span.getBool("spell_out"),
    semanticsLabel: span.getString("semantics_label"),
    children: parseTextSpans(
        span.children("spans"), theme, sendControlEvent, context),
    mouseCursor: onClick && !span.disabled && sendControlEvent != null
        ? SystemMouseCursors.click
        : null,
    recognizer: (onClick || span.hasControlActions) &&
            !span.disabled &&
            sendControlEvent != null
        ? (TapGestureRecognizer()
          ..onTap = () {
            if (url != null) {
              openWebBrowser(url, embedded: span.backend.isEmbedded);
            }
            // Spans rendered outside a widget tree (e.g. on a Canvas) have no
            // context to resolve the target service from; only `url` works there.
            if (context != null) {
              runClientActions(context, span.get("action"));
            }
            if (onClick) sendControlEvent(span, "click");
          })
        : null,
    onEnter: span.hasEventHandler("enter") &&
            !span.disabled &&
            sendControlEvent != null
        ? (event) => sendControlEvent(span, "enter")
        : null,
    onExit: span.hasEventHandler("exit") &&
            !span.disabled &&
            sendControlEvent != null
        ? (event) => sendControlEvent(span, "exit")
        : null,
  );
}

TextAlign? parseTextAlign(String? value, [TextAlign? defaultValue]) {
  return parseEnum(TextAlign.values, value, defaultValue);
}

TextOverflow? parseTextOverflow(String? value, [TextOverflow? defaultValue]) {
  return parseEnum(TextOverflow.values, value, defaultValue);
}

TextDecorationStyle? parseTextDecorationStyle(String? value,
    [TextDecorationStyle? defaultValue]) {
  return parseEnum(TextDecorationStyle.values, value, defaultValue);
}

TextCapitalization? parseTextCapitalization(String? value,
    [TextCapitalization? defaultValue]) {
  return parseEnum(TextCapitalization.values, value, defaultValue);
}

TextBaseline? parseTextBaseline(String? value, [TextBaseline? defaultValue]) {
  return parseEnum(TextBaseline.values, value, defaultValue);
}

TextAffinity? parseTextAffinity(String? value, [TextAffinity? defaultValue]) {
  return parseEnum(TextAffinity.values, value, defaultValue);
}

/// Returns the `wght` axis of a variable font for a Flet font weight name, such
/// as `w500`, `normal` (400) or `bold` (700), or [defaultValue] for any other
/// value.
///
/// Every weight gets the axis, so a style that sets one replaces the axis of a
/// style it's merged onto, as it replaces its `fontWeight`.
List<FontVariation>? parseFontVariations(dynamic fontWeight,
    [List<FontVariation>? defaultValue]) {
  final weight = fontWeight is String ? parseFontWeight(fontWeight) : null;
  if (weight == null) return defaultValue;
  return [FontVariation('wght', weight.value.toDouble())];
}

List<TextDecoration> parseTextDecorations(dynamic decorationValue) {
  List<TextDecoration> decorations = [];
  var decor = parseInt(decorationValue, 0)!;
  if (decor & 0x1 > 0) {
    decorations.add(TextDecoration.underline);
  }
  if (decor & 0x2 > 0) {
    decorations.add(TextDecoration.overline);
  }
  if (decor & 0x4 > 0) {
    decorations.add(TextDecoration.lineThrough);
  }
  return decorations;
}

TextStyle? parseTextStyle(dynamic value, ThemeData theme,
    [TextStyle? defaultValue]) {
  if (value == null) return defaultValue;

  var fontWeight = value["weight"];
  List<FontVariation>? variations = parseFontVariations(fontWeight);
  List<TextDecoration> decorations = parseTextDecorations(value["decoration"]);

  return TextStyle(
    fontSize: parseDouble(value["size"]),
    fontWeight: parseFontWeight(fontWeight),
    fontStyle: parseBool(value["italic"], false)! ? FontStyle.italic : null,
    fontFamily: value["font_family"],
    fontFamilyFallback:
        parseList(value["font_family_fallback"], (e) => e.toString()),
    fontVariations: variations,
    height: parseDouble(value["height"]),
    decoration: value["decoration"] == null
        ? null
        : TextDecoration.combine(decorations),
    decorationStyle: parseTextDecorationStyle(value["decoration_style"]),
    decorationColor: parseColor(value["decoration_color"], theme),
    decorationThickness: parseDouble(value["decoration_thickness"]),
    color: parseColor(value["color"], theme),
    backgroundColor: parseColor(value["bgcolor"], theme),
    shadows: parseBoxShadows(value["shadow"], theme),
    foreground: parsePaint(value["foreground"], theme),
    letterSpacing: parseDouble(value['letter_spacing']),
    overflow: parseTextOverflow(value['overflow']),
    wordSpacing: parseDouble(value['word_spacing']),
    textBaseline: parseTextBaseline(value['text_baseline']),
  );
}

WidgetStateProperty<TextStyle?>? parseWidgetStateTextStyle(
    dynamic value, ThemeData theme,
    {TextStyle? defaultTextStyle,
    WidgetStateProperty<TextStyle?>? defaultValue}) {
  if (value == null) return defaultValue;
  return getWidgetStateProperty<TextStyle?>(
      value, (jv) => parseTextStyle(jv, theme), defaultTextStyle);
}

TextSelection? parseTextSelection(
  dynamic value, {
  int? minOffset,
  int? maxOffset,
  TextSelection? defaultValue,
}) {
  if (value == null) return defaultValue;

  int baseOffset = parseInt(value['base_offset'], 0)!;
  int extentOffset = parseInt(value['extent_offset'], 0)!;

  // Clamp values if limits are provided
  if (minOffset != null) {
    baseOffset = max(baseOffset, minOffset);
    extentOffset = max(extentOffset, minOffset);
  }
  if (maxOffset != null) {
    baseOffset = min(baseOffset, maxOffset);
    extentOffset = min(extentOffset, maxOffset);
  }

  return TextSelection(
    baseOffset: baseOffset,
    extentOffset: extentOffset,
    affinity: parseTextAffinity(value['affinity'], TextAffinity.downstream)!,
    isDirectional: parseBool(value['directional'], false)!,
  );
}

extension TextParsers on Control {
  TextStyle? getTextStyle(String propertyName, ThemeData theme,
      [TextStyle? defaultValue]) {
    return parseTextStyle(get(propertyName), theme, defaultValue);
  }

  TextAlign? getTextAlign(String propertyName, [TextAlign? defaultValue]) {
    return parseTextAlign(get(propertyName), defaultValue);
  }

  TextOverflow? getTextOverflow(String propertyName,
      [TextOverflow? defaultValue]) {
    return parseTextOverflow(get(propertyName), defaultValue);
  }

  TextDecorationStyle? getTextDecorationStyle(String propertyName,
      [TextDecorationStyle? defaultValue]) {
    return parseTextDecorationStyle(get(propertyName), defaultValue);
  }

  TextCapitalization? getTextCapitalization(String propertyName,
      [TextCapitalization? defaultValue]) {
    return parseTextCapitalization(get(propertyName), defaultValue);
  }

  TextBaseline? getTextBaseline(String propertyName,
      [TextBaseline? defaultValue]) {
    return parseTextBaseline(get(propertyName), defaultValue);
  }

  TextAffinity? getTextAffinity(String propertyName,
      [TextAffinity? defaultValue]) {
    return parseTextAffinity(get(propertyName), defaultValue);
  }

  TextSelection? getTextSelection(
    String propertyName, {
    int? minOffset,
    int? maxOffset,
    TextSelection? defaultValue,
  }) {
    return parseTextSelection(get(propertyName),
        minOffset: minOffset, maxOffset: maxOffset, defaultValue: defaultValue);
  }

  WidgetStateProperty<TextStyle?>? getWidgetStateTextStyle(
      String propertyName, ThemeData theme,
      {TextStyle? defaultTextStyle,
      WidgetStateProperty<TextStyle?>? defaultValue}) {
    return parseWidgetStateTextStyle(get(propertyName), theme,
        defaultTextStyle: defaultTextStyle, defaultValue: defaultValue);
  }
}

extension TextSelectionExtension on TextSelection {
  Map<String, dynamic> toMap() => {
        "base_offset": baseOffset,
        "extent_offset": extentOffset,
        "affinity": affinity.name,
        "directional": isDirectional,
      };
}
