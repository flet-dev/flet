import 'package:flutter/widgets.dart';
import 'package:flutter/services.dart';

import '../flet_service.dart';
import '../utils/log_value.dart';

class HapticFeedbackService extends FletService {
  HapticFeedbackService({required super.control});

  @override
  void init() {
    super.init();
    debugLog(() =>
        "HapticFeedbackService(${control.id}).init: ${logValue(control.properties)}");
    control.addInvokeMethodListener(_invokeMethod);
  }

  @override
  void update() {
    debugLog(() =>
        "HapticFeedbackService(${control.id}).update: ${logValue(control.properties)}");
  }

  @override
  void dispose() {
    debugPrint("HapticFeedbackService(${control.id}).dispose()");
    control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "heavy_impact":
        await HapticFeedback.heavyImpact();
        break;
      case "light_impact":
        await HapticFeedback.lightImpact();
        break;
      case "medium_impact":
        await HapticFeedback.mediumImpact();
        break;
      case "vibrate":
        await HapticFeedback.vibrate();
        break;
      case "selection_click":
        await HapticFeedback.selectionClick();
        break;
      default:
        throw Exception("Unknown HapticFeedback method: $name");
    }
  }
}
