import 'package:google_mobile_ads/google_mobile_ads.dart';

class _GenericMediationExtras implements MediationExtras {
  _GenericMediationExtras(this.value);

  final dynamic value;

  @override
  String getAndroidClassName() => value['android_class_name'];

  @override
  String getIOSClassName() => value['ios_class_name'];

  @override
  Map<String, dynamic> getExtras() =>
      (value['extras'] as Map?)?.cast<String, dynamic>() ?? {};
}

List<String>? _strings(dynamic value) => (value as List?)?.cast<String>();

Map<String, String>? _stringMap(dynamic value) =>
    (value as Map?)?.cast<String, String>();

List<MediationExtras>? _mediationExtras(dynamic value) =>
    (value as List?)?.map((e) => _GenericMediationExtras(e)).toList();

AdRequest? parseAdRequest(dynamic value, [AdRequest? defaultValue]) {
  if (value == null) return defaultValue;

  return AdRequest(
    keywords: _strings(value['keywords']),
    contentUrl: value['content_url'],
    nonPersonalizedAds: value['non_personalized_ads'],
    neighboringContentUrls: _strings(value['neighboring_content_urls']),
    httpTimeoutMillis: value['http_timeout'],
    extras: _stringMap(value['extras']),
    mediationExtras: _mediationExtras(value['mediation_extras']),
  );
}

AdManagerAdRequest parseAdManagerAdRequest(dynamic value) {
  if (value == null) return const AdManagerAdRequest();

  return AdManagerAdRequest(
    keywords: _strings(value['keywords']),
    contentUrl: value['content_url'],
    nonPersonalizedAds: value['non_personalized_ads'],
    neighboringContentUrls: _strings(value['neighboring_content_urls']),
    httpTimeoutMillis: value['http_timeout'],
    extras: _stringMap(value['extras']),
    mediationExtras: _mediationExtras(value['mediation_extras']),
    customTargeting: _stringMap(value['custom_targeting']),
    customTargetingLists: (value['custom_targeting_lists'] as Map?)?.map(
      (k, v) => MapEntry(k as String, _strings(v)!),
    ),
    publisherProvidedId: value['publisher_provided_id'],
  );
}

AdRequest withCollapsible(AdRequest request, String? placement) {
  if (placement == null) return request;
  return AdRequest(
    keywords: request.keywords,
    contentUrl: request.contentUrl,
    nonPersonalizedAds: request.nonPersonalizedAds,
    neighboringContentUrls: request.neighboringContentUrls,
    httpTimeoutMillis: request.httpTimeoutMillis,
    mediationExtras: request.mediationExtras,
    extras: {...?request.extras, 'collapsible': placement},
  );
}
