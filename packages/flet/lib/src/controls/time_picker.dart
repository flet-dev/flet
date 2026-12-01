import 'package:material_ui/material_ui.dart';

import '../models/control.dart';
import '../utils/colors.dart';
import '../utils/icons.dart';
import '../utils/locale.dart';
import '../utils/misc.dart';
import '../utils/numbers.dart';
import '../utils/picker_dialog.dart';
import '../utils/time.dart';

class TimePickerControl extends StatelessWidget {
  final Control control;

  const TimePickerControl({super.key, required this.control});

  @override
  Widget build(BuildContext context) {
    debugPrint("TimePicker build: ${control.id}");

    var value = control.getTimeOfDay("value", TimeOfDay.now())!;
    var hourFormat = control.getString("hour_format");
    var switchToTimerEntryModeIcon =
        control.getIconData("switch_to_timer_icon");
    var switchToInputEntryModeIcon =
        control.getIconData("switch_to_input_icon");
    var locale = control.getLocale("locale");

    /// Reports the closed dialog to Python: the picked value and `change` while
    /// the picker still counts as open there, then the close and `dismiss`.
    void onClosed(TimeOfDay? timeValue) {
      control.updateProperties({"_open": false}, python: false);
      control.updateProperties({"value": timeValue ?? value});
      if (timeValue != null) {
        control.triggerEvent("change", timeValue);
      }
      control.updateProperties({"open": false});
      control.triggerEvent("dismiss", timeValue == null);
    }

    Widget createSelectTimeDialog() {
      Widget dialog = TimePickerDialog(
        initialTime: value,
        helpText: control.getString("help_text"),
        cancelText: control.getString("cancel_text"),
        confirmText: control.getString("confirm_text"),
        hourLabelText: control.getString("hour_label_text"),
        minuteLabelText: control.getString("minute_label_text"),
        errorInvalidText: control.getString("error_invalid_text"),
        initialEntryMode: control.getTimePickerEntryMode(
            "entry_mode", TimePickerEntryMode.dial)!,
        orientation: control.getOrientation("orientation"),
        switchToTimerEntryModeIcon: switchToTimerEntryModeIcon != null
            ? Icon(switchToTimerEntryModeIcon)
            : null,
        switchToInputEntryModeIcon: switchToInputEntryModeIcon != null
            ? Icon(switchToInputEntryModeIcon)
            : null,
        onEntryModeChanged: (TimePickerEntryMode mode) {
          control.updateProperties({"entry_mode": mode.name});
          control.triggerEvent("entry_mode_change", {"entry_mode": mode.name});
        },
      );

      final hourFormatMap = {"h12": false, "h24": true, "system": null};
      return MediaQuery(
        data: MediaQuery.of(context)
            .copyWith(alwaysUse24HourFormat: hourFormatMap[hourFormat]),
        child: locale == null || !locale.isSupportedByDelegates()
            ? dialog
            : Localizations.override(
                context: context, locale: locale, child: dialog),
      );
    }

    updatePickerDialog<TimeOfDay>(
      control,
      show: (builder) => showDialog<TimeOfDay>(
          barrierColor: control.getColor("barrier_color", context),
          barrierDismissible: !control.getBool("modal", false)!,
          useRootNavigator: false,
          context: context,
          builder: builder),
      buildDialog: createSelectTimeDialog,
      onClosed: onClosed,
    );
    return const SizedBox.shrink();
  }
}
