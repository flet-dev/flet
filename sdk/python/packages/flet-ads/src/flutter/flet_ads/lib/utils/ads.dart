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

/// The lowest height limit that Google accepts for inline adaptive banners.
const _minInlineAdHeight = 32;

bool _fits(AdSize size, int width, double? maxHeight) =>
    size.width <= width && size.height <= (maxHeight ?? double.infinity);

/// Converts a Python `BannerAdSize` or `Size`, adaptive ones for [width].
///
/// Returns null if the ad would be larger than [width] or [maxHeight], which
/// would cut it off, or if there is no adaptive size for them. Google doesn't
/// accept a height limit for anchored adaptive banners, so they ignore it.
Future<AdSize?> parseAdSize(
  dynamic size,
  int width, {
  double? maxHeight,
}) async {
  if (size == "anchoredAdaptive") {
    return AdSize.getLargeAnchoredAdaptiveBannerAdSize(width);
  }
  if (size == "inlineAdaptive") {
    if (maxHeight == null) {
      return AdSize.getCurrentOrientationInlineAdaptiveBannerAdSize(width);
    }
    return maxHeight < _minInlineAdHeight
        ? null
        : AdSize.getInlineAdaptiveBannerAdSize(width, maxHeight.floor());
  }
  final fixed = _parseFixedAdSize(size);
  return _fits(fixed, width, maxHeight) ? fixed : null;
}

/// The width of the widest fixed size of [sizes] that fits [width] and
/// [maxHeight], or null if there is none.
int? widestFixedAdWidth(List sizes, int width, {double? maxHeight}) {
  int? widest;
  for (final size in sizes) {
    if (isAdaptiveSize(size)) continue;
    final fixed = _parseFixedAdSize(size);
    if (_fits(fixed, width, maxHeight) && fixed.width > (widest ?? 0)) {
      widest = fixed.width;
    }
  }
  return widest;
}

/// What [parseAdSize] depends on for [sizes]: the part of [width] and
/// [maxHeight] that changes the ads they can be.
Object getAdSizesKey(List sizes, int width, {double? maxHeight}) => (
      sizes.any(isAdaptiveSize) ? width : null,
      sizes.contains("inlineAdaptive") ? maxHeight : null,
      [
        for (final size in sizes)
          isAdaptiveSize(size) ||
              _fits(_parseFixedAdSize(size), width, maxHeight),
      ].join(","),
    );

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
