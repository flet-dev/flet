import 'package:material_ui/material_ui.dart';

import '../models/control.dart';
import '../utils/colors.dart';
import '../utils/numbers.dart';
import 'base_controls.dart';

class LoadingIndicatorControl extends StatelessWidget {
  final Control control;

  const LoadingIndicatorControl({super.key, required this.control});

  @override
  Widget build(BuildContext context) {
    debugPrint("LoadingIndicator build: ${control.id}");
    final value = control.getDouble("value");
    final color = control.getColor("color", context);
    final semanticsLabel = control.getString("semantics_label");

    return LayoutControl(
      control: control,
      child: control.getBool("contained", false)!
          ? LoadingIndicator.contained(
              value: value,
              color: color,
              containerColor: control.getColor("bgcolor", context),
              semanticsLabel: semanticsLabel)
          : LoadingIndicator(
              value: value, color: color, semanticsLabel: semanticsLabel),
    );
  }
}
