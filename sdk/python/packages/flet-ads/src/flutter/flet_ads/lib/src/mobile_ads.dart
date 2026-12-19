import 'dart:async';

import 'package:flet/flet.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

/// Gives access to the settings and diagnostics of the Google Mobile Ads SDK.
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
      case "update_request_configuration":
        final config = args["configuration"];
        await sdk.updateRequestConfiguration(
          RequestConfiguration(
            testDeviceIds:
                (config["test_device_ids"] as List?)?.cast<String>() ?? [],
            maxAdContentRating: config["max_ad_content_rating"] ??
                MaxAdContentRating.unspecified,
            ageRestrictedTreatment: parseEnum(
              AgeRestrictedTreatment.values,
              config["age_restricted_treatment"],
              AgeRestrictedTreatment.unspecified,
            ),
          ),
        );
      case "get_request_configuration":
        final config = await sdk.getRequestConfiguration();
        return {
          "test_device_ids": config.testDeviceIds ?? [],
          "max_ad_content_rating": config.maxAdContentRating,
          "age_restricted_treatment": config.ageRestrictedTreatment?.name,
        };
      case "get_adapter_statuses":
        final status = await sdk.initialize();
        return {
          for (final MapEntry(:key, :value) in status.adapterStatuses.entries)
            key: {
              "state": value.state.name,
              "description": value.description,
              "latency": value.latency,
            },
        };
      case "get_version":
        return sdk.getVersionString();
      case "set_muted":
        await sdk.setAppMuted(args["muted"]);
      case "set_volume":
        await sdk.setAppVolume(parseDouble(args["volume"], 1)!);
      case "open_ad_inspector":
        final completer = Completer<void>();
        sdk.openAdInspector((error) {
          if (completer.isCompleted) return;
          error == null
              ? completer.complete()
              : completer.completeError(
                  StateError(error.message ?? "Ad inspector can't be opened."),
                );
        });
        await completer.future;
      case "open_debug_menu":
        await sdk.openDebugMenu(args["unit_id"]);
      default:
        throw Exception("Unknown MobileAds method: $name");
    }
  }

  @override
  void dispose() {
    control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }
}
