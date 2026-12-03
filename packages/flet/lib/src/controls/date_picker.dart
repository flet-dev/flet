import 'package:material_ui/material_ui.dart';

import '../models/control.dart';
import '../utils/colors.dart';
import '../utils/edge_insets.dart';
import '../utils/form_field.dart';
import '../utils/icons.dart';
import '../utils/locale.dart';
import '../utils/numbers.dart';
import '../utils/time.dart';
import '../widgets/dialog_route_owner.dart';

class DatePickerControl extends StatefulWidget {
  final Control control;

  const DatePickerControl({super.key, required this.control});

  @override
  State<DatePickerControl> createState() => _DatePickerControlState();
}

class _DatePickerControlState extends State<DatePickerControl>
    with DialogRouteOwner {
  @override
  Control get dialogControl => widget.control;

  @override
  Widget build(BuildContext context) {
    final control = widget.control;
    debugPrint("DatePicker build: ${control.id}");

    bool lastOpen = control.getBool("_open", false)!;

    var open = control.getBool("open", false)!;
    var value = control.getDateTime("value");
    var currentDate = control.getDateTime("current_date");
    var switchToCalendarEntryModeIcon =
        control.getIconData("switch_to_calendar_icon");
    var switchToInputEntryModeIcon =
        control.getIconData("switch_to_input_icon");
    var locale = control.getLocale("locale");

    /// Reports the closed dialog to Python: the picked value and `change` while
    /// the picker still counts as open there, then the close and `dismiss`.
    void onClosed(DateTime? dateValue) {
      control.updateProperties({"_open": false}, python: false);
      if (dateValue != null) {
        control.updateProperties({"value": dateValue});
        control.triggerEvent("change", dateValue);
      }
      control.updateProperties({"open": false});
      control.triggerEvent("dismiss", dateValue == null);
    }

    Widget createSelectDateDialog(BuildContext context) {
      Widget dialog = DatePickerDialog(
        initialDate: value ?? currentDate ?? DateTime.now(),
        firstDate: control.getDateTime("first_date", DateTime(1900, 1, 1))!,
        lastDate: control.getDateTime("last_date", DateTime(2050, 1, 1))!,
        currentDate: currentDate ?? DateTime.now(),
        helpText: control.getString("help_text"),
        cancelText: control.getString("cancel_text"),
        confirmText: control.getString("confirm_text"),
        errorFormatText: control.getString("error_format_text"),
        errorInvalidText: control.getString("error_invalid_text"),
        keyboardType: parseTextInputType(
            control.getString("keyboard_type"), TextInputType.text)!,
        initialCalendarMode:
            control.getDatePickerMode("date_picker_mode", DatePickerMode.day)!,
        initialEntryMode: control.getDatePickerEntryMode(
            "entry_mode", DatePickerEntryMode.calendar)!,
        fieldHintText: control.getString("field_hint_text"),
        fieldLabelText: control.getString("field_label_text"),
        insetPadding: control.getPadding("inset_padding",
            const EdgeInsets.symmetric(horizontal: 16.0, vertical: 24.0))!,
        onDatePickerModeChange: (DatePickerEntryMode mode) {
          control.updateProperties({"entry_mode": mode.name});
          control.triggerEvent("entry_mode_change", {"entry_mode": mode.name});
        },
        switchToCalendarEntryModeIcon: switchToCalendarEntryModeIcon != null
            ? Icon(switchToCalendarEntryModeIcon)
            : null,
        switchToInputEntryModeIcon: switchToInputEntryModeIcon != null
            ? Icon(switchToInputEntryModeIcon)
            : null,
      );

      return locale == null || !locale.isSupportedByDelegates()
          ? dialog
          : Localizations.override(
              context: context, locale: locale, child: dialog);
    }

    if (open && !lastOpen && canShowDialog) {
      control.updateProperties({"_open": true}, python: false);
      showDialogRoute<DateTime>(
          (context, builder) => showDialog<DateTime>(
              barrierDismissible: !control.getBool("modal", false)!,
              barrierColor: control.getColor("barrier_color", context),
              useRootNavigator: false,
              context: context,
              builder: builder),
          createSelectDateDialog,
          onClosed);
    } else if (!open && lastOpen) {
      control.updateProperties({"_open": false}, python: false);
      closeDialogRoute();
    }
    return const SizedBox.shrink();
  }
}
