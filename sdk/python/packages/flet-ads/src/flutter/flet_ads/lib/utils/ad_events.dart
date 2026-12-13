import 'package:flet/flet.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

Map<String, dynamic> responseInfoToMap(Ad ad) => {
  'response_id': ad.responseInfo?.responseId,
  'mediation_adapter': ad.responseInfo?.mediationAdapterClassName,
};

void prepareFullScreenAd(
  AdWithoutView ad,
  Control control,
  bool Function() isDisposed,
) {
  ad.onPaidEvent = (ad, valueMicros, precision, currencyCode) {
    if (isDisposed()) return;
    control.triggerEvent('paid', {
      'value': valueMicros / 1000000,
      'precision': precision.name,
      'currency_code': currencyCode,
    });
  };
  if (control.getBool('immersive_mode') ?? false) {
    ad.setImmersiveMode(true);
  }
}

ServerSideVerificationOptions? parseServerSideVerification(dynamic value) {
  if (value == null) return null;
  return ServerSideVerificationOptions(
    userId: value['user_id'],
    customData: value['custom_data'],
  );
}
