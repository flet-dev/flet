import 'package:collection/collection.dart';
import 'package:flet/flet.dart';
import 'package:material_ui/material_ui.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

TemplateType? parseTemplateType(String? value, [TemplateType? defaultValue]) {
  if (value == null) return defaultValue;
  return TemplateType.values.firstWhereOrNull(
        (e) => e.name.toLowerCase() == value.toLowerCase(),
      ) ??
      defaultValue;
}

NativeTemplateFontStyle? parseNativeTemplateFontStyle(
  String? value, [
  NativeTemplateFontStyle? defaultValue,
]) {
  if (value == null) return defaultValue;
  return NativeTemplateFontStyle.values.firstWhereOrNull(
        (e) => e.name.toLowerCase() == value.toLowerCase(),
      ) ??
      defaultValue;
}

NativeTemplateTextStyle? parseNativeTemplateTextStyle(
  dynamic value,
  ThemeData theme, [
  NativeTemplateTextStyle? defaultValue,
]) {
  if (value == null) return defaultValue;

  return NativeTemplateTextStyle(
    size: parseDouble(value["size"]),
    textColor: parseColor(value["text_color"], theme),
    backgroundColor: parseColor(value["bgcolor"], theme),
    style: parseNativeTemplateFontStyle(value["style"]),
  );
}

NativeTemplateStyle? parseNativeTemplateStyle(
  dynamic value,
  ThemeData theme, [
  NativeTemplateStyle? defaultValue,
]) {
  if (value == null) return defaultValue;

  return NativeTemplateStyle(
    templateType: parseTemplateType(
      value["template_type"],
      TemplateType.medium,
    )!,
    mainBackgroundColor: parseColor(value["main_bgcolor"], theme),
    cornerRadius: parseDouble(value["corner_radius"]),
    callToActionTextStyle: parseNativeTemplateTextStyle(
      value["call_to_action_text_style"],
      theme,
    ),
    primaryTextStyle: parseNativeTemplateTextStyle(
      value["primary_text_style"],
      theme,
    ),
    secondaryTextStyle: parseNativeTemplateTextStyle(
      value["secondary_text_style"],
      theme,
    ),
    tertiaryTextStyle: parseNativeTemplateTextStyle(
      value["tertiary_text_style"],
      theme,
    ),
  );
}

NativeAdOptions? parseNativeAdOptions(dynamic value) {
  if (value == null) return null;
  final video = value['video_options'];
  return NativeAdOptions(
    adChoicesPlacement: AdChoicesPlacement.values.firstWhereOrNull(
      (e) => e.name == value['ad_choices_placement'],
    ),
    mediaAspectRatio: MediaAspectRatio.values.firstWhereOrNull(
      (e) => e.name == value['media_aspect_ratio'],
    ),
    videoOptions: video == null
        ? null
        : VideoOptions(
            startMuted: video['start_muted'],
            customControlsRequested: video['custom_controls_requested'],
            clickToExpandRequested: video['click_to_expand_requested'],
          ),
    shouldRequestMultipleImages: value['request_multiple_images'],
  );
}
