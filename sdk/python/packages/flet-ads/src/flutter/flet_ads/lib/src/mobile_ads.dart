import 'dart:async';

import 'package:flet/flet.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

class MobileAdsService extends FletService {
  MobileAdsService({required super.control});

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invokeMethod);
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    final sdk = MobileAds.instance;
    switch (name) {
      case 'get_initialization_status':
        final status = await sdk.initialize();
        return status.adapterStatuses.map(
          (key, value) => MapEntry(key, {
            'state': value.state.name,
            'description': value.description,
            'latency': value.latency,
          }),
        );
      case 'get_version':
        return await sdk.getVersionString();
      case 'get_request_configuration':
        final config = await sdk.getRequestConfiguration();
        return {
          'max_ad_content_rating': config.maxAdContentRating,
          'test_device_ids': config.testDeviceIds,
          'age_restricted_treatment': config.ageRestrictedTreatment?.name,
        };
      case 'set_app_muted':
        await sdk.setAppMuted(args['muted']);
      case 'set_app_volume':
        await sdk.setAppVolume((args['volume'] as num).toDouble());
      case 'set_same_app_key_enabled':
        await sdk.setSameAppKeyEnabled(args['enabled']);
      case 'disable_sdk_crash_reporting':
        await sdk.disableSDKCrashReporting();
      case 'disable_mediation_initialization':
        await sdk.disableMediationInitialization();
      case 'open_ad_inspector':
        final completer = Completer<void>();
        sdk.openAdInspector((error) {
          error == null
              ? completer.complete()
              : completer.completeError(
                  StateError(error.message ?? 'Ad Inspector failed to open.'),
                );
        });
        await completer.future;
      case 'open_debug_menu':
        await sdk.openDebugMenu(args['unit_id']);
      default:
        throw Exception('Unknown MobileAds method: $name');
    }
    return null;
  }

  @override
  void dispose() {
    control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }
}
