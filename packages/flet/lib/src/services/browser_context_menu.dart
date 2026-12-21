import 'package:flutter/widgets.dart';
import 'package:flutter/services.dart';

import '../flet_service.dart';
import '../utils/log_value.dart';

class BrowserContextMenuService extends FletService {
  BrowserContextMenuService({required super.control});

  @override
  void init() {
    super.init();
    debugLog(() =>
        "BrowserContextMenuService(${control.id}).init: ${logValue(control.properties)}");
    control.addInvokeMethodListener(_invokeMethod);
  }

  @override
  void update() {
    debugLog(() =>
        "BrowserContextMenuService(${control.id}).update: ${logValue(control.properties)}");
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "disable_menu":
        return BrowserContextMenu.disableContextMenu();
      case "enable_menu":
        return BrowserContextMenu.enableContextMenu();
      default:
        throw Exception("Unknown BrowserContextMenu method: $name");
    }
  }

  @override
  void dispose() {
    debugPrint("BrowserContextMenuService(${control.id}).dispose()");
    control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }
}
