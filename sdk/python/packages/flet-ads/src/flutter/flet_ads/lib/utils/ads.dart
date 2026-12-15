import 'package:google_mobile_ads/google_mobile_ads.dart';

List<String>? _strings(dynamic value) => (value as List?)?.cast<String>();

/// Converts a Python `AdRequest`, adding [extras] to its own ones.
AdRequest parseAdRequest(dynamic value, {Map<String, String>? extras}) {
  final requestExtras = {
    ...?(value?["extras"] as Map?)?.cast<String, String>(),
    ...?extras,
  };
  return AdRequest(
    keywords: _strings(value?["keywords"]),
    contentUrl: value?["content_url"],
    neighboringContentUrls: _strings(value?["neighboring_content_urls"]),
    nonPersonalizedAds: value?["non_personalized_ads"],
    httpTimeoutMillis: value?["http_timeout"],
    extras: requestExtras.isEmpty ? null : requestExtras,
  );
}

/// Converts a Python `AdManagerAdRequest`.
AdManagerAdRequest parseAdManagerAdRequest(dynamic value) {
  final request = parseAdRequest(value);
  final targeting =
      (value?["custom_targeting"] as Map?)?.cast<String, dynamic>();
  return AdManagerAdRequest(
    keywords: request.keywords,
    contentUrl: request.contentUrl,
    neighboringContentUrls: request.neighboringContentUrls,
    nonPersonalizedAds: request.nonPersonalizedAds,
    httpTimeoutMillis: request.httpTimeoutMillis,
    extras: request.extras,
    customTargeting: targeting == null
        ? null
        : {
            for (final MapEntry(:key, :value) in targeting.entries)
              if (value is String) key: value,
          },
    customTargetingLists: targeting == null
        ? null
        : {
            for (final MapEntry(:key, :value) in targeting.entries)
              if (value is List) key: value.cast<String>(),
          },
    publisherProvidedId: value?["publisher_provided_id"],
  );
}

/// Whether [size] is a banner size that depends on the available width.
bool isAdaptiveSize(dynamic size) =>
    size == "anchoredAdaptive" || size == "inlineAdaptive";

AdSize _parseFixedAdSize(dynamic size) => switch (size) {
      {"width": num w, "height": num h} => AdSize(
          width: w.toInt(),
          height: h.toInt(),
        ),
      "largeBanner" => AdSize.largeBanner,
      "mediumRectangle" => AdSize.mediumRectangle,
      "fullBanner" => AdSize.fullBanner,
      "leaderboard" => AdSize.leaderboard,
      _ => AdSize.banner,
    };

/// Converts a Python `BannerAdSize` or `Size`, adaptive ones for [width].
///
/// Returns null if the ad would be wider than [width], which would cut it off,
/// or if the device has no adaptive size for [width].
Future<AdSize?> parseAdSize(dynamic size, int width) async {
  if (size == "anchoredAdaptive") {
    return AdSize.getLargeAnchoredAdaptiveBannerAdSize(width);
  }
  if (size == "inlineAdaptive") {
    return AdSize.getCurrentOrientationInlineAdaptiveBannerAdSize(width);
  }
  final fixed = _parseFixedAdSize(size);
  return fixed.width > width ? null : fixed;
}

/// What [parseAdSize] depends on in [width] for [sizes]: all of it if one is
/// adaptive, and otherwise only which of them fit.
Object getAdSizesKey(List sizes, int width) => sizes.any(isAdaptiveSize)
    ? width
    : sizes.where((s) => _parseFixedAdSize(s).width <= width).length;

/// Converts a Python `ServerSideVerificationOptions`.
ServerSideVerificationOptions? parseServerSideVerification(dynamic value) =>
    value == null
        ? null
        : ServerSideVerificationOptions(
            userId: value["user_id"],
            customData: value["custom_data"],
          );

/// The data of a Python `AdLoadEvent`.
Map<String, dynamic> loadEventData(ResponseInfo? info) => {
      "response_id": info?.responseId,
      "adapter": info?.mediationAdapterClassName,
    };

/// The data of a Python `AdErrorEvent`.
Map<String, dynamic> errorEventData(AdError error) => {
      "message": error.message,
      "code": error.code,
      "domain": error.domain,
      "data": error.toString(),
    };

/// The data of a Python `PaidAdEvent`.
Map<String, dynamic> paidEventData(
  double valueMicros,
  PrecisionType precision,
  String currencyCode,
) =>
    {
      "value": valueMicros / 1000000,
      "precision": precision.name,
      "currency_code": currencyCode,
    };
