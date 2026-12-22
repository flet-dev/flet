import 'package:flutter/gestures.dart';
import 'package:flutter/widgets.dart';

import '../models/control.dart';
import 'enums.dart';

extension ScrollOptions on Control {
  Set<PointerDeviceKind>? get dragDevices {
    final devices = get('drag_devices');
    if (devices is! List) return null;
    return devices
        .whereType<String>()
        .map((name) => parseEnum(PointerDeviceKind.values, name))
        .whereType<PointerDeviceKind>()
        .toSet();
  }

  DragStartBehavior get dragStartBehavior =>
      get('drag_start_behavior') == 'down'
          ? DragStartBehavior.down
          : DragStartBehavior.start;

  ScrollPhysics? get scrollPhysics => switch (get('scroll_physics')) {
        'bouncing' => const BouncingScrollPhysics(),
        'clamping' => const ClampingScrollPhysics(),
        'always' => const AlwaysScrollableScrollPhysics(),
        'never' => const NeverScrollableScrollPhysics(),
        'page' => const PageScrollPhysics(),
        _ => null,
      };
}
