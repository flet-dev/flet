import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:pasteboard/pasteboard.dart';

import '../flet_service.dart';
import '../utils/images.dart';
import '../utils/log_value.dart';

class ClipboardService extends FletService {
  ClipboardService({required super.control});

  @override
  void init() {
    super.init();
    debugLog(() =>
        "ClipboardService(${control.id}).init: ${logValue(control.properties)}");
    control.addInvokeMethodListener(_invokeMethod);
  }

  @override
  void update() {
    debugLog(() =>
        "ClipboardService(${control.id}).update: ${logValue(control.properties)}");
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "set":
        await Clipboard.setData(ClipboardData(text: args["data"]));
        return;
      case "get":
        var data = await Clipboard.getData(Clipboard.kTextPlain);
        return data?.text;
      case "set_image":
        await Pasteboard.writeImage(convertToUint8List(args["data"]));
        return;
      case "get_image":
        return await Pasteboard.image;
      case "set_files":
        final files = (args["files"] as List)
            .map((f) => f.toString())
            .toList(growable: false);
        return await Pasteboard.writeFiles(files);
      case "get_files":
        return await Pasteboard.files();
      default:
        throw Exception("Unknown Clipboard method: $name");
    }
  }

  @override
  void dispose() {
    debugPrint("ClipboardService(${control.id}).dispose()");
    control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }
}
