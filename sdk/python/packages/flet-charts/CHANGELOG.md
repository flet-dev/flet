# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](http://keepachangelog.com/en/1.0.0/)
and this project adheres to [Semantic Versioning](http://semver.org/spec/v2.0.0.html).

## 1.2.0

### Added

- Added `GaugeChart` for progress gauges, activity rings and speedometers, built from progress and zone rings with ticks, labels, markers and needle or circle pointers ([#7066](https://github.com/flet-dev/flet/pull/7066)) by @ndonkoHenri.
- Added fl_chart features to the existing charts ([#7066](https://github.com/flet-dev/flet/pull/7066)) by @ndonkoHenri:
  - `PieChart`: `PieChartSection.corner_radius` and stacked `PieChartSection.segments`.
  - `BarChart`: `BarChartRod.label`, and `label`, `label_style` and `gradient` on `BarChartRodStackItem`.
  - `LineChart`: `LineChartData.gradient_area`.
  - Axes: `ChartAxis.label_alignment`.
  - Events: `ChartEventType` values for secondary-button (right-click) taps and long presses.

### Fixed

- Fixed `MatplotlibChart` and `MatplotlibChartWithToolbar` failing with "Frozen controls cannot be updated" in declarative apps: a chart keeps its zoom and pan when its component renders again, redraws a figure that has changed and switches to another `figure` ([#6155](https://github.com/flet-dev/flet/issues/6155), [#7161](https://github.com/flet-dev/flet/pull/7161)) by @FeodorFitsner.
- Fixed `MatplotlibChart` keeping a background task running after it was removed from the page ([#7161](https://github.com/flet-dev/flet/pull/7161)) by @FeodorFitsner.
- Fixed `MatplotlibChart` failing with `OverflowError` or rendering nothing when its parent leaves its height or width unbounded, e.g. in a scrolling `Column` or a `Row` ([#6295](https://github.com/flet-dev/flet/issues/6295), [#7234](https://github.com/flet-dev/flet/pull/7234)) by @ndonkoHenri.
- Fixed `PlotlyChart` re-exporting an unchanged figure to SVG on every update, which made unrelated state changes in declarative apps lag by seconds ([#6288](https://github.com/flet-dev/flet/issues/6288), [#7241](https://github.com/flet-dev/flet/pull/7241)) by @ndonkoHenri.

## 1.1.3

### Fixed

- Fixed `BarChart` failing to render when a `BarChartRodStackItem` has no `from_y` or `color`; an item without a color now uses its rod's color ([#7064](https://github.com/flet-dev/flet/pull/7064)) by @ndonkoHenri.
- Fixed `LineChart` jumping instead of animating when the points of a data series change ([flet-charts#8](https://github.com/flet-dev/flet-charts/issues/8), [#7064](https://github.com/flet-dev/flet/pull/7064)) by @ndonkoHenri.

## 1.0.2

### Fixed

- Fixed `ScatterChart` failing to render when a `ScatterChartSpot` has `x_error` or `y_error` set. Error ranges are now set with the new `ChartErrorRange` type and drawn as error bars in the color of their spot ([#6885](https://github.com/flet-dev/flet/pull/6885)) by @ndonkoHenri.

## 1.0.0

### Fixed

- Fixed `MatplotlibChartWithToolbar` controls being cropped on narrow screens by allowing the toolbar to wrap onto additional rows ([#6845](https://github.com/flet-dev/flet/pull/6845)) by @FeodorFitsner.
- Fixed `import flet_charts` crashing when `matplotlib` (or `plotly`) is installed but fails to import. The optional-dependency guards caught only `ImportError`, so any other failure propagated and took the whole package down — notably on Android, where Flet ships site-packages inside a zip and matplotlib reading `mpl-data/matplotlibrc` through a real `__file__` path raises `NotADirectoryError`. Apps that merely imported `flet_charts` crashed at startup even if they never drew a matplotlib chart. The guards now degrade to "unavailable" for any import-time failure, and the deferred `ModuleNotFoundError` names the underlying cause ([#6773](https://github.com/flet-dev/flet/pull/6773)) by @ndonkoHenri.

## 0.85.0

### Fixed

- Fixed `LineChartEvent.spots` returning undecoded MessagePack extension values instead of `LineChartEventSpot` objects ([#6443](https://github.com/flet-dev/flet/issues/6443), [#6468](https://github.com/flet-dev/flet/pull/6468)) by @ndonkoHenri.
- Fixed `LineChart` (and other charts) silently dropping custom `ChartAxisLabel` entries whose `value` matched a tick only after floating-point rounding (e.g. `0.1`, `0.2`, `0.3`) by switching label lookup to a tolerance-based comparison scaled to the axis interval ([#6445](https://github.com/flet-dev/flet/issues/6445), [#6459](https://github.com/flet-dev/flet/pull/6459)) by @KangZhaoKui.
- Fixed unbounded browser memory growth in `MatplotlibChart` on Flutter web (CanvasKit/WASM) during animations by replacing the generic `Canvas` + `capture()` rendering flow with a dedicated `MatplotlibChartCanvas` widget that composites matplotlib diff frames in CPU memory; also fixes Safari async PNG decode (`EncodingError: Loading error.`), a render/`figure.savefig()` race that crashed the toolbar Download, and pan/zoom playback lag from buffered pointer events ([#6473](https://github.com/flet-dev/flet/pull/6473)) by @FeodorFitsner.

## 0.80.0

Initial release.

### Added

- Deployed online documentation: https://flet.dev/docs/charts/
- New Chart control: `ScatterChart`
- New Chart control: `CandlestickChart`

#### BarChart

- New property: `tooltip`
- New enum: `BarChartTooltipDirection`
- In `BarChartRod`: new property `tooltip`

#### LineChart

- New property: `tooltip`
- In `LineChartDataPoint`: new property `tooltip` (now accepts a `LineChartDataPointTooltip` instance)

### Changed

All chart controls have been refactored to use `@ft.control` dataclass-style definition

#### BarChart

- Renamed properties:
    - `bar_groups` → `groups`
    - `groups_space` → `spacing`
    - `animate` → `animation`
    - `on_chart_event` → `on_event`
- Tooltip configuration has been redesigned:
    - Removed properties: `tooltip_bgcolor`, `tooltip_rounded_radius`, `tooltip_margin`, `tooltip_padding`, `tooltip_max_content_width`, `tooltip_rotate_angle`, `tooltip_horizontal_offset`, `tooltip_border_side`, `tooltip_fit_inside_horizontally`, `tooltip_fit_inside_vertically`, `tooltip_direction`
    - use the new `tooltip` property of type `BarChartTooltip`
- In `BarChartGroup`:
    - Renamed properties:
      - `bar_rods` → `rods`
      - `bars_space` → `spacing`
- In `BarChartRod`:
    - Renamed properties:
      - `rod_stack_items` → `stack_items`
      - `bg_color` → `bgcolor`
      - `bg_gradient` → `background_gradient`

#### LineChart

- Renamed properties:
    - `animate` → `animation`
    - `on_chart_event` → `on_event`
- `LineChart` Tooltip configuration has been redesigned:
    - Removed properties: `tooltip_bgcolor`, `tooltip_rounded_radius`, `tooltip_margin`, `tooltip_padding`, `tooltip_max_content_width`, `tooltip_rotate_angle`, `tooltip_horizontal_offset`, `tooltip_border_side`, `tooltip_fit_inside_horizontally`, `tooltip_fit_inside_vertically`, `tooltip_show_on_top_of_chart_box_area`
    - use the new `tooltip` property of type `LineChartTooltip`
- In `LineChartData`:
    - Renamed properties: `data_points` → `points`, `stroke_cap_round` → `rounded_stroke_cap`
    - Removed properties: `above_line_bgcolor`, `below_line_bgcolor`
    - Renamed property: `selected_below_line`
- In `LineChartDataPoint`:
    - Removed properties: `tooltip_align`, `tooltip_style` - use `tooltip` property instead which is now of type `LineChartDataPointTooltip`

#### PieChart

- Renamed properties:
    - `animate` → `animation`
    - `on_chart_event` → `on_event`
