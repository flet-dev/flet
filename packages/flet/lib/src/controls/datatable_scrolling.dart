import 'package:material_ui/material_ui.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/alignment.dart';
import '../utils/box.dart';
import '../utils/colors.dart';
import '../utils/enums.dart';
import '../utils/events.dart';
import '../utils/icons.dart';
import '../utils/misc.dart';
import '../utils/numbers.dart';
import '../utils/scrollbar.dart';
import '../utils/text.dart';
import '../utils/theme.dart';
import '../utils/time.dart';
import '../utils/tooltip.dart';
import '../widgets/error.dart';
import 'data_table_2/data_table_2.dart';

/// A `DataTable` with `scroll` set: it fills its parent and scrolls itself,
/// with a fixed header, fixed left columns and columns sized as shares of
/// the table width. Rendered by the vendored [DataTable2].
class ScrollingDataTable extends StatelessWidget {
  final Control control;
  final ScrollMode scrollMode;
  final Decoration? decoration;
  final TableBorder? border;

  const ScrollingDataTable({
    super.key,
    required this.control,
    required this.scrollMode,
    required this.decoration,
    required this.border,
  });

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(builder: (context, constraints) {
      if (!constraints.hasBoundedHeight || !constraints.hasBoundedWidth) {
        return ErrorControl(
            "DataTable with scroll needs a bounded "
            "${constraints.hasBoundedHeight ? "width" : "height"}.",
            description: "A scrolling DataTable fills its parent and scrolls "
                "itself. Inside a scrolling Column, Row or ListView, set its "
                "expand, or its width and height.");
      }
      return _build(context);
    });
  }

  Widget _build(BuildContext context) {
    var theme = Theme.of(context);
    var scrollbar = ScrollbarConfiguration.fromScrollMode(scrollMode);

    final maxHeight = control.getDouble("data_row_max_height");
    // DataTable2 used min_width for content and opted out of the outer constraint.
    final skipProperties =
        control.internals?["skip_properties"] as List? ?? const [];
    final legacyMinWidth = skipProperties.contains("min_width")
        ? control.getDouble("min_width")
        : null;

    // The engine draws its own two scroll bars; the scroll behavior's own
    // would add a second horizontal one on desktop and ignore `scroll`.
    return ScrollConfiguration(
      behavior: ScrollConfiguration.of(context).copyWith(scrollbars: false),
      child: RepaintBoundary(
        child: DataTable2(
          decoration: decoration,
          border: border,
          clipBehavior: control.getClipBehavior("clip_behavior", Clip.none)!,
          checkboxHorizontalMargin:
              control.getDouble("checkbox_horizontal_margin"),
          columnSpacing: control.getDouble("column_spacing"),
          minWidth: control.getDouble("min_content_width") ?? legacyMinWidth,
          bottomMargin: control.getDouble("bottom_padding") ??
              control.getDouble("bottom_margin"),
          empty: control.buildWidget("empty"),
          isHorizontalScrollBarVisible:
              control.getBool("visible_horizontal_scroll_bar") ??
                  scrollbar.thumbVisibility,
          isVerticalScrollBarVisible:
              control.getBool("visible_vertical_scroll_bar") ??
                  scrollbar.thumbVisibility,
          scrollbarThickness: scrollbar.thickness,
          fixedLeftColumns: control.getInt("fixed_left_columns", 0)!,
          fixedTopRows: control.getInt("fixed_top_rows", 1)!,
          buildRowsOnDemand: control.getBool("build_rows_on_demand", true)!,
          fixedColumnsColor: control.getColor("fixed_columns_color", context),
          fixedCornerColor: control.getColor("fixed_corner_color", context),
          smRatio: control.getDouble("sm_ratio", 0.67)!,
          lmRatio: control.getDouble("lm_ratio", 1.2)!,
          sortArrowIcon:
              control.getIconData("sort_arrow_icon") ?? Icons.arrow_upward,
          sortArrowAnimationDuration: control.getDuration(
              "sort_arrow_animation_duration",
              const Duration(milliseconds: 150))!,
          sortArrowIconColor:
              control.getColor("sort_arrow_icon_color", context),
          checkboxAlignment:
              control.getAlignment("checkbox_alignment", Alignment.center)!,
          headingCheckboxTheme:
              control.getCheckboxTheme("heading_checkbox_theme", theme),
          datarowCheckboxTheme:
              control.getCheckboxTheme("data_row_checkbox_theme", theme),
          showHeadingCheckBox: control.getBool("show_heading_checkbox", true)!,
          dataRowColor: control.getWidgetStateColor("data_row_color", theme),
          // The engine has one row height; DataRow.height sets a row's own.
          dataRowHeight: control.getDouble("data_row_min_height") ??
              (maxHeight != null && maxHeight.isFinite ? maxHeight : null) ??
              control.getDouble("data_row_height"),
          dataTextStyle: control.getTextStyle("data_text_style", theme),
          headingRowColor:
              control.getWidgetStateColor("heading_row_color", theme),
          headingRowHeight: control.getDouble("heading_row_height"),
          headingTextStyle: control.getTextStyle("heading_text_style", theme),
          headingRowDecoration:
              control.getBoxDecoration("heading_row_decoration", context),
          dividerThickness: control.getDouble("divider_thickness"),
          horizontalMargin: control.getDouble("horizontal_margin"),
          showBottomBorder: control.getBool("show_bottom_border", false)!,
          showCheckboxColumn: control.getBool("show_checkbox_column", false)!,
          sortAscending: control.getBool("sort_ascending", false)!,
          sortColumnIndex: control.getInt("sort_column_index"),
          onSelectAll: control.hasEventHandler("select_all")
              ? (bool? selected) => control.triggerEvent("select_all", selected)
              : null,
          columns: control.children("columns").map((column) {
            column.notifyParent = true;
            var tooltip = parseTooltip(
                column.get("tooltip"), context, const Placeholder());
            final width = column.getDouble("width");
            return DataColumn2(
                size: parseEnum(
                    ColumnSize.values, column.getString("size"), ColumnSize.S)!,
                fixedWidth: width ?? column.getDouble("fixed_width"),
                fixedWidthIncludesMargins: width != null,
                numeric: column.getBool("numeric", false)!,
                tooltip: tooltip?.message,
                headingRowAlignment:
                    column.getMainAxisAlignment("heading_row_alignment"),
                onSort: column.hasEventHandler("sort")
                    ? (columnIndex, ascending) => column.triggerEvent(
                        "sort", {"ci": columnIndex, "asc": ascending})
                    : null,
                label: column.buildTextOrWidget("label")!);
          }).toList(),
          rows: control.children("rows").map((row) {
            row.notifyParent = true;
            return DataRow2(
              key: ValueKey(row.id),
              selected: row.getBool("selected", false)!,
              color: row.getWidgetStateColor("color", theme),
              specificRowHeight: row.getDouble("height") ??
                  row.getDouble("specific_row_height"),
              decoration: row.getBoxDecoration("decoration", context),
              onSelectChanged: row.hasEventHandler("select_change")
                  ? (selected) => row.triggerEvent("select_change", selected)
                  : null,
              onLongPress: row.hasEventHandler("long_press")
                  ? () => row.triggerEvent("long_press")
                  : null,
              onDoubleTap: row.hasEventHandler("double_tap")
                  ? () => row.triggerEvent("double_tap")
                  : null,
              onTap: row.hasEventHandler("tap")
                  ? () => row.triggerEvent("tap")
                  : null,
              onSecondaryTap: row.hasEventHandler("secondary_tap")
                  ? () => row.triggerEvent("secondary_tap")
                  : null,
              onSecondaryTapDown: row.hasEventHandler("secondary_tap_down")
                  ? (TapDownDetails details) =>
                      row.triggerEvent("secondary_tap_down", details.toMap())
                  : null,
              cells: row.children("cells").map((cell) {
                cell.notifyParent = true;
                return DataCell(
                  cell.buildTextOrWidget("content")!,
                  placeholder: cell.getBool("placeholder", false)!,
                  showEditIcon: cell.getBool("show_edit_icon", false)!,
                  onDoubleTap: cell.hasEventHandler("double_tap")
                      ? () => cell.triggerEvent("double_tap")
                      : null,
                  onLongPress: cell.hasEventHandler("long_press")
                      ? () => cell.triggerEvent("long_press")
                      : null,
                  onTap: cell.hasEventHandler("tap")
                      ? () => cell.triggerEvent("tap")
                      : null,
                  onTapCancel: cell.hasEventHandler("tap_cancel")
                      ? () => cell.triggerEvent("tap_cancel")
                      : null,
                  onTapDown: cell.hasEventHandler("tap_down")
                      ? (TapDownDetails details) =>
                          cell.triggerEvent("tap_down", details.toMap())
                      : null,
                );
              }).toList(),
            );
          }).toList(),
        ),
      ),
    );
  }
}
