import 'package:flet/flet.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart' as gma;

class RequestConfigurationService extends FletService {
  RequestConfigurationService({required super.control});

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invokeMethod);
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    if (name != 'apply') {
      throw Exception('Unknown RequestConfiguration method: $name');
    }

    final ageTreatmentName = control.getString('age_restricted_treatment');
    final ageTreatment = switch (ageTreatmentName) {
      'child' => gma.AgeRestrictedTreatment.child,
      'teen' => gma.AgeRestrictedTreatment.teen,
      'unspecified' => gma.AgeRestrictedTreatment.unspecified,
      null => null,
      _ => throw ArgumentError.value(
        ageTreatmentName,
        'age_restricted_treatment',
        'Expected unspecified, child, or teen.',
      ),
    };

    final rating = control.getString('max_ad_content_rating');
    if (rating != null && !{'G', 'PG', 'T', 'MA'}.contains(rating)) {
      throw ArgumentError.value(
        rating,
        'max_ad_content_rating',
        'Expected G, PG, T, or MA.',
      );
    }

    final deviceIds = control.get('test_device_ids')?.cast<String>();
    await gma.MobileAds.instance.updateRequestConfiguration(
      gma.RequestConfiguration(
        testDeviceIds: deviceIds,
        maxAdContentRating: rating,
        ageRestrictedTreatment: ageTreatment,
      ),
    );
    return null;
  }

  @override
  void dispose() {
    control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }
}
