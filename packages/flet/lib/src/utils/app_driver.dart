import 'dart:async';

import 'package:flutter/gestures.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';

import '../controls/control_widget.dart';
import '../models/control.dart';
import 'keys.dart';

/// Lets a host see and use a running Flet app the way a person would: list
/// the controls on screen, tap them, type into fields.
///
/// Used by embedders (a [FletApp] control's `describe` and `act` methods), for
/// example an AI agent checking an app it just built in a preview.
///
/// Controls are found by walking the element tree under [root] for
/// [ControlWidget]s, so they're reported the way the Python code wrote them:
/// type, `key`, text. Positions are logical pixels relative to [root]'s box,
/// the same space as the app's `page.width` and `page.height`.
class AppDriver {
  AppDriver(this.root);

  /// The element whose subtree is the app, and whose box is the app's area.
  final Element root;

  static const _firstPointer = 0x40000000;
  static int _nextPointer = _firstPointer;

  /// Whether a pointer event is a driver's, not the user's.
  static bool isDriverPointer(int pointer) => pointer >= _firstPointer;
  static final Stopwatch _clock = Stopwatch()..start();

  /// Controls without these are left out of [describe] unless they have a
  /// `key`, events or a tooltip: they're layout and would only be noise.
  static const _inputTypes = {
    "TextField",
    "CupertinoTextField",
    "Checkbox",
    "CupertinoCheckbox",
    "Switch",
    "CupertinoSwitch",
    "Radio",
    "CupertinoRadio",
    "Slider",
    "CupertinoSlider",
    "RangeSlider",
    "Dropdown",
    "DropdownM2",
    "SearchBar",
    "SegmentedButton",
    "CupertinoSegmentedButton",
    "CupertinoSlidingSegmentedControl",
    "AutoComplete",
    "ProgressBar",
    "ProgressRing",
  };

  /// Control types that live on top of the page.
  static const _dialogTypes = {
    "AlertDialog",
    "CupertinoAlertDialog",
    "BottomSheet",
    "CupertinoBottomSheet",
    "CupertinoActionSheet",
    "SnackBar",
    "Banner",
    "DatePicker",
    "TimePicker",
    "CupertinoDatePicker",
    "CupertinoTimerPicker",
    "CupertinoPicker",
    "NavigationDrawer",
    "ContextMenu",
  };

  /// The page and its views fill the app: listing them is only noise.
  static const _containerTypes = {"Page", "View"};

  static const _maxText = 80;

  /// At most this many scrolling areas are listed.
  static const _maxAreas = 10;

  /// A text field scrolls its own text: that's not a scrolling area to list.
  static const _fieldTypes = {"TextField", "CupertinoTextField"};

  /// How long a scroll or a drag takes, so it looks like a person's.
  static const _gestureTime = Duration(milliseconds: 300);

  /// Returns the controls on screen, in tree order.
  ///
  /// Each item: `id`, `type`, `key`, `text`, `value`, `tooltip`, `disabled`,
  /// `events` (the `on_*` handlers the control has), `rect` (`[x, y, w, h]`,
  /// the visible part), `covered` (something else, such as a dialog, is on
  /// top of its centre) and `layer` (`page` or `dialog`). Text drawn by a
  /// control that has no control of its own (a navigation bar's labels, a
  /// date picker's days) is listed with `type` `"label"` and `in`, the id of
  /// the control around it. Password field values are never returned.
  ///
  /// `scrollables` lists the scrolling areas that have more to show: the
  /// control that scrolls (`id`, `type`, `key`), its `axis` (`vertical` or
  /// `horizontal`), its visible `rect`, and how many logical pixels of
  /// content are `before` (above or left of) and `after` (below or right
  /// of) what it shows, and `covered` when something else is on top of it.
  /// A lazy list's extents are estimates.
  Map<String, dynamic> describe({int maxItems = 100}) {
    final items = _collect();
    return {
      "width": _rootBox?.size.width,
      "height": _rootBox?.size.height,
      "controls": [for (final i in items.take(maxItems)) i.toMap()],
      "truncated": items.length > maxItems,
      "scrollables": [
        for (final a in _areas().where((a) => a.scrolls).take(_maxAreas))
          a.toMap(),
      ],
    };
  }

  /// Runs [steps] in order and stops at the first that fails.
  ///
  /// A step is a map with `action` and its arguments:
  ///
  /// - `tap`, `long_press`: `target`.
  /// - `enter_text`: `target` (a text field), `text`, optional `submit`
  ///   (then the field's submit action runs, as when pressing Enter).
  /// - `tap_at`: `x`, `y` in the app's logical pixels.
  /// - `scroll`: `dy` (positive shows what's below) or `dx` (positive shows
  ///   what's to the right), in logical pixels, of the largest scrolling
  ///   area on screen that scrolls that way, or of `target` (the scrolling
  ///   control, or a control inside it). Or `to`, a target to bring into
  ///   view: it's scrolled to the middle of its scrolling area, and a lazy
  ///   list (or `target`) is paged through until the target is built
  ///   (`text` matches exactly while paging; the paging sends no `on_scroll`
  ///   events). The result has `scrolled` (pixels moved), `before` and
  ///   `after` (content left to see). A scrolling area under something
  ///   else, such as a modal dialog, is `covered`, as a tap would be.
  /// - `drag`: `dx`, `dy` in logical pixels, from `target`'s centre or
  ///   from `x`, `y`; the pointer moves over 300 ms and stops before it
  ///   lifts, so nothing flings. For sliders, swiping and reordering:
  ///   scroll with `scroll` (a mouse drag doesn't scroll Flutter lists).
  /// - `wait`: `ms`.
  ///
  /// A target is a map with one of `id`, `key`, `text` (exact, then
  /// case-insensitive containing), `tooltip` or `type`, and an optional
  /// `index` among the matches.
  ///
  /// [pointer] is `touch` or `mouse`. Returns `steps`, one result per step
  /// that ran: `status` (`ok`, `not_found`, `covered`, `disabled`,
  /// `read_only`, `not_a_text_field` or `error`), the tap `point`, the `target` that was
  /// used and, when nothing matched, `candidates`.
  Future<Map<String, dynamic>> act(
    List steps, {
    String pointer = "touch",
    Duration targetTimeout = const Duration(seconds: 5),
  }) async {
    final kind =
        pointer == "mouse" ? PointerDeviceKind.mouse : PointerDeviceKind.touch;
    final results = <Map<String, dynamic>>[];
    for (final raw in steps) {
      final step =
          raw is Map ? Map<String, dynamic>.from(raw) : <String, dynamic>{};
      Map<String, dynamic> result;
      try {
        result = await _runStep(
          step,
          kind,
          results.isEmpty ? Duration.zero : targetTimeout,
        );
      } catch (e) {
        result = {"status": "error", "error": e.toString()};
      }
      results.add({"action": step["action"], ...result});
      await _frame();
      if (result["status"] != "ok") break;
    }
    return {"steps": results};
  }

  Future<Map<String, dynamic>> _runStep(
    Map<String, dynamic> step,
    PointerDeviceKind kind,
    Duration targetTimeout,
  ) async {
    final action = step["action"];
    switch (action) {
      case "wait":
        final ms = (step["ms"] as num?)?.toInt() ?? 500;
        await Future.delayed(Duration(milliseconds: ms.clamp(0, 10000)));
        return {"status": "ok"};
      case "tap_at":
      case "tap":
      case "long_press":
      case "enter_text":
      case "drag":
        final spot = await _locate(step, targetTimeout);
        if (spot.failure != null) return spot.failure!;
        if (action == "enter_text") {
          return _enterText(spot.item!, step);
        }
        final local = spot.local!;
        final point = [_round(local.dx), _round(local.dy)];
        if (action == "drag") {
          return _dragFrom(spot, step, kind);
        }
        await _tap(
          spot.global!,
          kind,
          hold: action == "long_press"
              ? kLongPressTimeout + const Duration(milliseconds: 100)
              : Duration.zero,
        );
        return {
          "status": "ok",
          if (spot.item != null) "target": spot.item!.summary(),
          "point": point,
        };
      case "scroll":
        return step["to"] != null
            ? _scrollTo(step, targetTimeout)
            : _scrollBy(step);
      default:
        return {"status": "error", "error": "Unknown action: $action"};
    }
  }

  /// Where a step acts: [step]'s `target` (found, enabled, not covered),
  /// or its `x`, `y` for `tap_at` and a `drag` without a target.
  Future<_Spot> _locate(
    Map<String, dynamic> step,
    Duration targetTimeout,
  ) async {
    final action = step["action"];
    const offScreen = {"status": "error", "error": "The app isn't on screen."};
    if (action == "tap_at" || (action == "drag" && step["target"] == null)) {
      final box = _rootBox;
      if (box == null) return _Spot.fail(offScreen);
      final x = (step["x"] as num?)?.toDouble();
      final y = (step["y"] as num?)?.toDouble();
      if (x == null || y == null) {
        return _Spot.fail({
          "status": "error",
          "error": action == "drag"
              ? "drag needs a target, or x and y."
              : "tap_at needs x and y.",
        });
      }
      final point = Offset(x, y);
      if (!(Offset.zero & box.size).contains(point)) {
        return _Spot.fail({
          "status": "error",
          "error": "($x, $y) is outside the app (${box.size.width.round()}"
              "x${box.size.height.round()}).",
        });
      }
      final global = box.localToGlobal(point);
      if (!_hits(box, global, guest: box)) {
        return _Spot.fail({
          "status": "covered",
          "point": [x, y]
        });
      }
      return _Spot(null, point, global);
    }
    var found = _find(step["target"]);
    if (found.failure?["status"] == "not_found" &&
        targetTimeout > Duration.zero) {
      found = await _waitForTarget(step["target"], found, targetTimeout);
    }
    if (found.item == null) return _Spot.fail(found.failure!);
    // Read after the wait: the app's root may have been replaced meanwhile.
    final box = _rootBox;
    if (box == null) return _Spot.fail(offScreen);
    final item = found.item!;
    if (item.disabled) {
      return _Spot.fail({"status": "disabled", "target": item.summary()});
    }
    final local = item.rect.center;
    final global = box.localToGlobal(local);
    if (!_hits(item.hitBox, global, guest: box)) {
      return _Spot.fail({"status": "covered", "target": item.summary()});
    }
    return _Spot(item, local, global);
  }

  Future<Map<String, dynamic>> _dragFrom(
    _Spot spot,
    Map<String, dynamic> step,
    PointerDeviceKind kind,
  ) async {
    final dx = (step["dx"] as num?)?.toDouble() ?? 0;
    final dy = (step["dy"] as num?)?.toDouble() ?? 0;
    if (dx == 0 && dy == 0) {
      return {"status": "error", "error": "drag needs dx or dy."};
    }
    final box = _rootBox!;
    final from = spot.local!;
    // Stay inside the app: past its edge the pointer would reach the host.
    final to = Offset(
      (from.dx + dx).clamp(0.0, box.size.width - 1),
      (from.dy + dy).clamp(0.0, box.size.height - 1),
    );
    await _drag(spot.global!, box.localToGlobal(to), kind);
    return {
      "status": "ok",
      if (spot.item != null) "target": spot.item!.summary(),
      "point": [_round(from.dx), _round(from.dy)],
      "to": [_round(to.dx), _round(to.dy)],
    };
  }

  // ---------------------------------------------------------------------
  // Scrolling

  Future<Map<String, dynamic>> _scrollBy(Map<String, dynamic> step) async {
    final dx = (step["dx"] as num?)?.toDouble() ?? 0;
    final dy = (step["dy"] as num?)?.toDouble() ?? 0;
    if (dx != 0 && dy != 0) {
      return {"status": "error", "error": "scroll takes dy or dx, not both."};
    }
    if (dx == 0 && dy == 0) {
      return {
        "status": "error",
        "error": "scroll needs to (a target), dy or dx."
      };
    }
    final axis = dy != 0 ? Axis.vertical : Axis.horizontal;
    final way = axis == Axis.vertical ? "vertically" : "horizontally";
    final areas = _areas();
    final area = step["target"] != null
        ? _areaFor(step["target"], areas, axis)
        : _defaultArea(areas, axis);
    if (area == null) {
      return {
        "status": "not_found",
        "error": step["target"] != null
            ? "Nothing there scrolls $way."
            : "Nothing on screen scrolls $way.",
      };
    }
    if (area.covered) return {"status": "covered", "target": area.summary()};
    final position = area.position;
    final from = position.pixels;
    final delta = (dy != 0 ? dy : dx) * (area.reversed ? -1 : 1);
    final to = (from + delta)
        .clamp(position.minScrollExtent, position.maxScrollExtent)
        .toDouble();
    if (to != from) {
      await position.animateTo(to,
          duration: _gestureTime, curve: Curves.easeOut);
    }
    await _frame();
    return {
      "status": "ok",
      "target": area.summary(),
      "scrolled": _round((position.pixels - from) * (area.reversed ? -1 : 1)),
      "before": _round(area.before),
      "after": _round(area.after),
    };
  }

  Future<Map<String, dynamic>> _scrollTo(
    Map<String, dynamic> step,
    Duration targetTimeout,
  ) async {
    final to = step["to"];
    // Exact text first, while there's a list to page through: "Item 8"
    // mustn't stop at an "Item 80" that's built when "Item 8" isn't.
    var found = _find(to, offscreen: true, exact: true);
    // A previous step may be adding it: give the app a moment, not the
    // whole timeout, as a lazy list's far items are never built anyway.
    if (found.failure?["status"] == "not_found" &&
        targetTimeout > Duration.zero &&
        _find(to, offscreen: true).item == null) {
      found = await _waitForTarget(
          to,
          found,
          targetTimeout < const Duration(seconds: 1)
              ? targetTimeout
              : const Duration(seconds: 1),
          offscreen: true,
          exact: true);
    }
    if (found.item == null && found.failure?["status"] != "not_found") {
      return found.failure!;
    }
    _Area? area;
    if (found.item == null) {
      final areas = _areas();
      area = step["target"] != null
          ? _areaFor(step["target"], areas, null)
          : _defaultArea(areas, null);
      if (area != null) {
        if (area.covered) {
          return {"status": "covered", "target": area.summary()};
        }
        final paged = await _pageUntil(area, to);
        if (paged != null) found = paged;
      }
      // Then a containing match, as tap takes.
      if (found.item == null) found = _find(to, offscreen: true);
    }
    final item = found.item;
    if (item == null) {
      return {
        ...found.failure!,
        if (area != null) "searched": area.summary(),
      };
    }
    if (!item.whole) {
      final around = _areaAround(item.element, _areas(), null);
      if (around != null && around.covered) {
        return {"status": "covered", "target": around.summary()};
      }
      await Scrollable.ensureVisible(
        item.element,
        alignment: 0.5,
        duration: _gestureTime,
        curve: Curves.easeInOut,
      );
      await _frame();
    }
    return {"status": "ok", "target": item.summary()};
  }

  /// Pages [area] forward, then back from where it was, until [target] is
  /// built (a lazy list builds only what's near the screen) with exactly its
  /// `text`; failing that, takes the first page with a containing match.
  /// Leaves it where it was if the target never shows up.
  ///
  /// Pages quietly: the app's `on_scroll` would get a burst of events, and
  /// one that loads more on scroll would load on every page. Once the page
  /// is chosen, the list goes back and scrolls there for real.
  Future<_FoundItem?> _pageUntil(_Area area, dynamic target) async {
    final position = area.position;
    if (position is ScrollPositionWithSingleContext) position.goIdle();
    final start = position.pixels;
    Future<void> move(double to) async {
      // Moves without scroll notifications; listeners (such as a
      // scrollbar or auto_scroll's controller) still hear of it.
      // ignore: invalid_use_of_protected_member
      position.forcePixels(to);
      await _frame();
    }

    double? containing =
        _find(target, offscreen: true).item != null ? start : null;
    double? exact;
    search:
    for (final forward in [true, false]) {
      if (!forward) await move(start);
      for (var i = 0; i < 100; i++) {
        final page = position.viewportDimension * 0.8;
        final next = forward
            ? (position.pixels + page)
                .clamp(position.minScrollExtent, position.maxScrollExtent)
            : (position.pixels - page)
                .clamp(position.minScrollExtent, position.maxScrollExtent);
        if ((next - position.pixels).abs() < 0.5) break;
        await move(next.toDouble());
        if (_find(target, offscreen: true, exact: true).item != null) {
          exact = position.pixels;
          break search;
        }
        if (containing == null && _find(target, offscreen: true).item != null) {
          containing = position.pixels;
        }
      }
    }
    final at = exact ?? containing;
    await move(start);
    if (at == null) return null;
    if (at != start) {
      // One scroll, from where the list was, that the app hears of.
      await position.animateTo(at,
          duration: _gestureTime, curve: Curves.easeInOut);
      await _frame();
    }
    final found = _find(target, offscreen: true, exact: exact != null);
    return found.item != null ? found : null;
  }

  /// The scrolling areas on screen, in tree order.
  List<_Area> _areas() {
    final rootBox = _rootBox;
    if (rootBox == null) return [];
    final view = _viewOf(rootBox);
    final bounds = Offset.zero & rootBox.size;
    final areas = <_Area>[];

    void visit(Element e, Control? owner) {
      final widget = e.widget;
      if (widget is ControlWidget) owner = widget.control;
      if (e is StatefulElement &&
          e.state is ScrollableState &&
          owner != null &&
          !_fieldTypes.contains(owner.type)) {
        final state = e.state as ScrollableState;
        final position = state.position;
        final r = e.findRenderObject();
        if (r is RenderBox &&
            r.attached &&
            r.hasSize &&
            position.hasPixels &&
            position.hasContentDimensions &&
            position.hasViewportDimension) {
          final rect = _clipped(r, rootBox, bounds);
          if (!_empty(rect)) {
            areas.add(_Area(
              owner,
              state,
              rect,
              _inDialog(owner) ? "dialog" : "page",
              covered: !_reachable(r, rect, rootBox, view),
            ));
          }
        }
      }
      e.debugVisitOnstageChildren((child) => visit(child, owner));
    }

    root.debugVisitOnstageChildren((child) => visit(child, null));
    return areas;
  }

  /// Whether a pointer can reach [r] somewhere in [rect] (its visible part,
  /// in [rootBox]'s coordinates): its centre or halfway to a corner. A
  /// person scrolls wherever it isn't covered.
  bool _reachable(RenderBox r, Rect rect, RenderBox rootBox, _View? view) {
    final c = rect.center;
    final w = rect.width / 4, h = rect.height / 4;
    return [
      c,
      c.translate(-w, -h),
      c.translate(w, -h),
      c.translate(-w, h),
      c.translate(w, h),
    ].any(
        (p) => _hits(r, rootBox.localToGlobal(p), guest: rootBox, view: view));
  }

  /// The area [target] names: the scrolling control itself (by `id`, `key`
  /// or `type`), or the nearest one around a control it finds, that scrolls
  /// along [axis].
  _Area? _areaFor(dynamic target, List<_Area> areas, Axis? axis) {
    if (target is! Map) return null;
    bool fits(_Area a) => axis == null || a.axis == axis;
    final id = (target["id"] as num?)?.toInt();
    final key = target["key"]?.toString();
    final type = target["type"]?.toString();
    final own = areas
        .where((a) =>
            fits(a) &&
            ((id != null && a.owner.id == id) ||
                (key != null &&
                    a.owner.getKey("key")?.value.toString() == key) ||
                (type != null && a.owner.type == type)))
        .toList();
    if (own.isNotEmpty) return own.first;
    final found = _find(target);
    if (found.item == null) return null;
    return _areaAround(found.item!.element, areas, axis);
  }

  /// The nearest area around [e] that scrolls along [axis].
  _Area? _areaAround(Element e, List<_Area> areas, Axis? axis) {
    var state = e.findAncestorStateOfType<ScrollableState>();
    while (state != null) {
      final s = state;
      final area = areas
          .where((a) => a.state == s && (axis == null || a.axis == axis))
          .firstOrNull;
      if (area != null) return area;
      state = s.context.findAncestorStateOfType<ScrollableState>();
    }
    return null;
  }

  /// The area a person would scroll: in an open dialog if there is one,
  /// else the largest that has more to show along [axis]; one that isn't
  /// covered first (a covered one makes the step fail as `covered`).
  _Area? _defaultArea(List<_Area> areas, Axis? axis) {
    var candidates = areas
        .where((a) => a.scrolls && (axis == null || a.axis == axis))
        .toList();
    final inDialog = candidates.where((a) => a.layer == "dialog").toList();
    if (inDialog.isNotEmpty) candidates = inDialog;
    if (candidates.isEmpty) return null;
    candidates.sort((a, b) => a.covered != b.covered
        ? (a.covered ? 1 : -1)
        : (b.rect.width * b.rect.height)
            .compareTo(a.rect.width * a.rect.height));
    return candidates.first;
  }

  Future<Map<String, dynamic>> _enterText(
    _Item item,
    Map<String, dynamic> step,
  ) async {
    final editable = _editableIn(item.element);
    if (editable == null) {
      return {"status": "not_a_text_field", "target": item.summary()};
    }
    if (editable.widget.readOnly) {
      return {"status": "read_only", "target": item.summary()};
    }
    final text = (step["text"] ?? "").toString();
    editable.requestKeyboard();
    editable.userUpdateTextEditingValue(
      TextEditingValue(
        text: text,
        selection: TextSelection.collapsed(offset: text.length),
      ),
      SelectionChangedCause.keyboard,
    );
    if (step["submit"] == true) {
      await _frame();
      final w = editable.widget;
      editable.performAction(
        w.textInputAction ??
            (w.maxLines == 1 ? TextInputAction.done : TextInputAction.newline),
      );
    }
    return {"status": "ok", "target": item.summary()};
  }

  // ---------------------------------------------------------------------
  // Finding controls

  RenderBox? get _rootBox {
    final r = root.findRenderObject();
    return r is RenderBox && r.attached && r.hasSize ? r : null;
  }

  /// The controls on screen; with [offscreen], also those a scrolling area
  /// has built but doesn't show (a lazy list builds a little past its edges,
  /// a scrolling column builds everything), marked not [_Item.visible].
  List<_Item> _collect({bool offscreen = false}) {
    final rootBox = _rootBox;
    if (rootBox == null) return [];
    final view = _viewOf(rootBox);
    final bounds = Offset.zero & rootBox.size;
    final items = <_Item>[];

    void visit(
        Element e, Control? around, RenderBox? aroundBox, _Item? reported) {
      final widget = e.widget;
      if (widget is ControlWidget) {
        final control = widget.control;
        around = control;
        final r = e.findRenderObject();
        aroundBox = r is RenderBox ? r : aroundBox;
        // A Text that only repeats the label of the control around it (a
        // button's or a list tile's) isn't listed again.
        final repeats = control.type == "Text" &&
            reported != null &&
            reported.text != null &&
            reported.text == _clip(_textOf(control));
        if (_interesting(control) && !repeats) {
          final item =
              _measure(e, control, rootBox, bounds, view, offscreen: offscreen);
          if (item != null) {
            items.add(item);
            reported = item;
          }
        }
      } else if (widget is Text || widget is RichText) {
        final text = widget is Text
            ? (widget.data ?? widget.textSpan?.toPlainText())
            : (widget as RichText).text.toPlainText();
        // Text a Flet Text control (or the reported control around it)
        // already shows isn't listed twice.
        if (text != null &&
            text.trim().isNotEmpty &&
            !_isGlyph(text) &&
            around != null &&
            reported?.control?.type != "Text" &&
            reported?.text != _clip(text)) {
          final item = _measure(
            e,
            null,
            rootBox,
            bounds,
            view,
            text: text,
            around: around,
            aroundBox: aroundBox,
            offscreen: offscreen,
          );
          if (item != null) items.add(item);
        }
        return; // a Text's subtree is a RichText
      }
      void child(Element c) => visit(c, around, aroundBox, reported);
      // A lazy list's onstage children are only those in its viewport.
      if (offscreen && e is SliverMultiBoxAdaptorElement) {
        e.visitChildElements(child);
      } else {
        e.debugVisitOnstageChildren(child);
      }
    }

    root.debugVisitOnstageChildren((child) => visit(child, null, null, null));
    return items;
  }

  bool _interesting(Control c) =>
      _containerTypes.contains(c.type) ? c.getKey("key") != null : _listed(c);

  bool _listed(Control c) =>
      c.type == "Text" ||
      _inputTypes.contains(c.type) ||
      _events(c).isNotEmpty ||
      c.getKey("key") != null ||
      c.get("tooltip") is String;

  _Item? _measure(
    Element e,
    Control? control,
    RenderBox rootBox,
    Rect bounds,
    _View? view, {
    String? text,
    Control? around,
    RenderBox? aroundBox,
    bool offscreen = false,
  }) {
    final r = e.findRenderObject();
    if (r is! RenderBox || !r.attached || !r.hasSize) return null;
    final full = MatrixUtils.transformRect(
      r.getTransformTo(rootBox),
      Offset.zero & r.size,
    );
    final rect = _clipped(r, rootBox, bounds);
    final visible = !_empty(rect);
    if (!visible && (!offscreen || _empty(full))) return null;
    final owner = control ?? around!;
    final item = _Item(
      control: control,
      element: e,
      box: r,
      rect: visible ? rect : full,
      visible: visible,
      whole: visible &&
          rect.width >= full.width - 0.5 &&
          rect.height >= full.height - 0.5,
      text: _clip(text ?? (control != null ? _textOf(control) : null)),
      around: control == null ? around?.id : null,
      layer: _inDialog(owner) ? "dialog" : "page",
      // Text inside a control (a field's hint, a tab's label) often isn't
      // hit-testable itself: it's covered when its control is.
      hitBox: control == null ? aroundBox ?? r : r,
    );
    item.covered = visible &&
        !_hits(item.hitBox, rootBox.localToGlobal(rect.center),
            guest: rootBox, view: view);
    return item;
  }

  /// [r]'s box in [rootBox]'s coordinates, cut to what shows: the part
  /// inside every scrolling viewport around it and inside [bounds].
  static Rect _clipped(RenderBox r, RenderBox rootBox, Rect bounds) {
    var rect = MatrixUtils.transformRect(
      r.getTransformTo(rootBox),
      Offset.zero & r.size,
    );
    RenderObject? p = r.parent;
    while (p != null && p != rootBox) {
      if (p is RenderBox && p.hasSize && p is RenderAbstractViewport) {
        rect = rect.intersect(
          MatrixUtils.transformRect(
            p.getTransformTo(rootBox),
            Offset.zero & p.size,
          ),
        );
      }
      p = p.parent;
    }
    return rect.intersect(bounds);
  }

  static bool _empty(Rect r) => r.isEmpty || r.width < 1 || r.height < 1;

  bool _hits(RenderBox box, Offset global,
      {required RenderBox guest, _View? view}) {
    view ??= _viewOf(guest);
    if (view == null) return false;
    final result = HitTestResult();
    RendererBinding.instance.hitTestInView(result, global, view.id);
    if (!result.path.any((entry) => entry.target == box)) return false;
    // A translucent host overlay can receive the same pointer as the guest.
    // Every render target must belong to the guest or be one of its ancestors.
    for (final entry in result.path) {
      final target = entry.target;
      if (target is RenderObject &&
          !_inSubtree(target, guest) &&
          !_inSubtree(guest, target)) {
        return false;
      }
    }
    return true;
  }

  bool _inSubtree(RenderObject node, RenderObject ancestor) {
    RenderObject? current = node;
    while (current != null && current.depth > ancestor.depth) {
      current = current.parent;
    }
    return current == ancestor;
  }

  /// The control [target] names; with [exact], `text` must equal its text or
  /// value (no containing match).
  _FoundItem _find(dynamic target,
      {bool offscreen = false, bool exact = false}) {
    if (target is! Map) {
      return _FoundItem.fail({
        "status": "error",
        "error": "A target is needed, e.g. {\"text\": \"Save\"}.",
      });
    }
    final items = _collect(offscreen: offscreen);
    List<_Item> matches;
    if (target["id"] != null) {
      final id = (target["id"] as num).toInt();
      matches = items.where((i) => i.control?.id == id).toList();
    } else if (target["key"] != null) {
      final key = target["key"].toString();
      matches = items.where((i) => i.key == key).toList();
    } else if (target["tooltip"] != null) {
      final t = target["tooltip"].toString();
      matches = items.where((i) => i.tooltip == t).toList();
    } else if (target["text"] != null) {
      final t = target["text"].toString();
      matches = items.where((i) => i.text == t || i.value == t).toList();
      if (matches.isEmpty && !exact) {
        final low = t.toLowerCase();
        matches = items
            .where((i) => (i.text ?? "").toLowerCase().contains(low))
            .toList();
      }
      // A button over its own label: tap the control that handles it.
      matches.sort(
        (a, b) => (b.events.isNotEmpty ? 1 : 0).compareTo(
          a.events.isNotEmpty ? 1 : 0,
        ),
      );
    } else if (target["type"] != null) {
      final t = target["type"].toString();
      matches = items.where((i) => i.control?.type == t).toList();
    } else {
      return _FoundItem.fail({
        "status": "error",
        "error": "A target needs one of id, key, text, tooltip or type.",
      });
    }
    // On top first: with a dialog open, "OK" means the dialog's button.
    final onTop = matches.where((i) => i.layer == "dialog").toList();
    if (onTop.isNotEmpty) {
      matches = [...onTop, ...matches.where((i) => i.layer != "dialog")];
    }
    final index = (target["index"] as num?)?.toInt() ?? 0;
    if (index < 0 || index >= matches.length) {
      return _FoundItem.fail({
        "status": "not_found",
        "matches": matches.length,
        "candidates": _candidates(items, target),
      });
    }
    return _FoundItem(matches[index]);
  }

  // A previous step's Python handler can add the target after the next frame.
  // Inspect frames the guest actually renders, even if the first arrives late.
  Future<_FoundItem> _waitForTarget(
      dynamic target, _FoundItem last, Duration timeout,
      {bool offscreen = false, bool exact = false}) {
    final result = Completer<_FoundItem>();
    final timer = Timer(timeout, () => result.complete(last));
    void afterFrame(Duration _) {
      if (result.isCompleted) return;
      try {
        if (root.mounted) {
          last = _find(target, offscreen: offscreen, exact: exact);
        }
        if (root.mounted && last.failure?["status"] == "not_found") {
          SchedulerBinding.instance.addPostFrameCallback(afterFrame);
        } else {
          result.complete(last);
        }
      } catch (error, stack) {
        result.completeError(error, stack);
      }
    }

    SchedulerBinding.instance.addPostFrameCallback(afterFrame);
    return result.future.whenComplete(timer.cancel);
  }

  List<Map<String, dynamic>> _candidates(List<_Item> items, Map target) {
    final words = [
      for (final v in [
        target["text"],
        target["key"],
        target["tooltip"],
        target["type"],
      ])
        if (v != null) ...v.toString().toLowerCase().split(RegExp(r"\W+")),
    ].where((w) => w.length > 1).toSet();
    return items
        .where((i) {
          final hay = [
            i.text,
            i.key,
            i.tooltip,
            i.control?.type,
          ].whereType<String>().join(" ").toLowerCase();
          return words.any(hay.contains);
        })
        .take(3)
        .map((i) => i.summary())
        .toList();
  }

  EditableTextState? _editableIn(Element element) {
    EditableTextState? found;
    void visit(Element e) {
      if (found != null) return;
      if (e is StatefulElement && e.state is EditableTextState) {
        found = e.state as EditableTextState;
        return;
      }
      e.visitChildElements(visit);
    }

    visit(element);
    return found;
  }

  // ---------------------------------------------------------------------
  // Pointer events

  Future<void> _tap(
    Offset global,
    PointerDeviceKind kind, {
    Duration hold = Duration.zero,
  }) async {
    final view = _viewOf(_rootBox!);
    final viewId = view?.id ?? 0;
    final binding = GestureBinding.instance;
    final pointer = _nextPointer++;
    final device = pointer;
    Duration now() => _clock.elapsed;
    if (kind == PointerDeviceKind.mouse) {
      binding.handlePointerEvent(
        PointerAddedEvent(
          viewId: viewId,
          timeStamp: now(),
          kind: kind,
          device: device,
          position: global,
        ),
      );
      binding.handlePointerEvent(
        PointerHoverEvent(
          viewId: viewId,
          timeStamp: now(),
          kind: kind,
          device: device,
          position: global,
        ),
      );
    }
    binding.handlePointerEvent(
      PointerDownEvent(
        viewId: viewId,
        timeStamp: now(),
        pointer: pointer,
        kind: kind,
        device: device,
        position: global,
        buttons: kPrimaryButton,
      ),
    );
    await Future.delayed(
      hold > Duration.zero ? hold : const Duration(milliseconds: 30),
    );
    binding.handlePointerEvent(
      PointerUpEvent(
        viewId: viewId,
        timeStamp: now(),
        pointer: pointer,
        kind: kind,
        device: device,
        position: global,
      ),
    );
    if (kind == PointerDeviceKind.mouse) {
      binding.handlePointerEvent(
        PointerRemovedEvent(
          viewId: viewId,
          timeStamp: now(),
          kind: kind,
          device: device,
          position: global,
        ),
      );
    }
  }

  /// Presses at [from], moves to [to] over [_gestureTime], holds still a
  /// moment (so a list doesn't fling), and lifts.
  Future<void> _drag(Offset from, Offset to, PointerDeviceKind kind) async {
    final view = _viewOf(_rootBox!);
    final viewId = view?.id ?? 0;
    final binding = GestureBinding.instance;
    final pointer = _nextPointer++;
    final device = pointer;
    Duration now() => _clock.elapsed;
    const moves = 18;
    final pause = Duration(microseconds: _gestureTime.inMicroseconds ~/ moves);
    if (kind == PointerDeviceKind.mouse) {
      binding.handlePointerEvent(PointerAddedEvent(
          viewId: viewId,
          timeStamp: now(),
          kind: kind,
          device: device,
          position: from));
      binding.handlePointerEvent(PointerHoverEvent(
          viewId: viewId,
          timeStamp: now(),
          kind: kind,
          device: device,
          position: from));
    }
    binding.handlePointerEvent(PointerDownEvent(
        viewId: viewId,
        timeStamp: now(),
        pointer: pointer,
        kind: kind,
        device: device,
        position: from,
        buttons: kPrimaryButton));
    var last = from;
    for (var i = 1; i <= moves; i++) {
      await Future.delayed(pause);
      final next = Offset.lerp(from, to, i / moves)!;
      binding.handlePointerEvent(PointerMoveEvent(
          viewId: viewId,
          timeStamp: now(),
          pointer: pointer,
          kind: kind,
          device: device,
          position: next,
          delta: next - last,
          buttons: kPrimaryButton));
      last = next;
    }
    await Future.delayed(const Duration(milliseconds: 120));
    binding.handlePointerEvent(PointerUpEvent(
        viewId: viewId,
        timeStamp: now(),
        pointer: pointer,
        kind: kind,
        device: device,
        position: to));
    if (kind == PointerDeviceKind.mouse) {
      binding.handlePointerEvent(PointerRemovedEvent(
          viewId: viewId,
          timeStamp: now(),
          kind: kind,
          device: device,
          position: to));
    }
  }

  static Future<void> _frame() {
    SchedulerBinding.instance.scheduleFrame();
    return SchedulerBinding.instance.endOfFrame;
  }

  static _View? _viewOf(RenderObject r) {
    RenderObject? p = r;
    while (p != null && p is! RenderView) {
      p = p.parent;
    }
    return p is RenderView ? _View(p.flutterView.viewId) : null;
  }

  // ---------------------------------------------------------------------
  // Control properties

  static List<String> _events(Control c) => [
        for (final e in c.properties.entries)
          if (e.key.startsWith("on_") && e.value == true) e.key.substring(3),
      ];

  static bool _inDialog(Control c) {
    Control? p = c;
    while (p != null) {
      if (_dialogTypes.contains(p.type)) return true;
      p = p.parent;
    }
    return false;
  }

  /// What a person would read on the control: its label, or the first Text
  /// inside it.
  static String? _textOf(Control c) {
    if (c.type == "Text") return _string(c.properties["value"]);
    for (final p in const ["text", "label", "title", "content", "hint_text"]) {
      final s = _string(c.properties[p]);
      if (s != null) return s;
    }
    for (final p in const ["content", "title", "label", "text", "leading"]) {
      final s = _firstText(c.properties[p], 3);
      if (s != null) return s;
    }
    return null;
  }

  static String? _firstText(dynamic v, int depth) {
    if (depth < 0) return null;
    if (v is List) {
      for (final x in v) {
        final s = _firstText(x, depth);
        if (s != null) return s;
      }
      return null;
    }
    if (v is! Control) return null;
    final c = v.unwrapComponent();
    if (c == null || !c.visible) return null;
    if (c.type == "Text") return _string(c.properties["value"]);
    for (final p in const ["content", "controls", "title", "label", "text"]) {
      final s = _firstText(c.properties[p], depth - 1);
      if (s != null) return s;
    }
    return null;
  }

  /// An icon drawn from an icon font: only private-use characters.
  static bool _isGlyph(String s) =>
      s.trim().runes.every((r) => (r >= 0xE000 && r <= 0xF8FF) || r >= 0xF0000);

  static String? _string(dynamic v) =>
      v is String && v.trim().isNotEmpty ? v : null;

  static String? _clip(String? s) {
    if (s == null) return null;
    final one = s.replaceAll(RegExp(r"\s+"), " ").trim();
    return one.length > _maxText ? "${one.substring(0, _maxText - 1)}…" : one;
  }

  static num _round(double v) => (v * 10).round() / 10;
}

class _View {
  const _View(this.id);
  final int id;
}

/// Where a step acts: a control ([item], null for a point) at [local] (the
/// app's pixels) and [global], or why it can't.
class _Spot {
  _Spot(this.item, this.local, this.global) : failure = null;
  _Spot.fail(this.failure)
      : item = null,
        local = null,
        global = null;
  final _Item? item;
  final Offset? local;
  final Offset? global;
  final Map<String, dynamic>? failure;
}

/// A scrolling area on screen: the [owner] control that scrolls, and its
/// [Scrollable]'s state.
class _Area {
  _Area(this.owner, this.state, this.rect, this.layer, {this.covered = false});

  final Control owner;
  final ScrollableState state;
  final Rect rect; // the visible part
  final String layer;

  /// Something else (a modal barrier, a host overlay) is on top of all of it.
  final bool covered;

  ScrollPosition get position => state.position;

  Axis get axis => axisDirectionToAxis(state.axisDirection);

  /// A reversed list scrolls up (or left) as its offset grows.
  bool get reversed =>
      state.axisDirection == AxisDirection.up ||
      state.axisDirection == AxisDirection.left;

  /// Content above (or left of) what shows, in logical pixels.
  double get before => reversed ? position.extentAfter : position.extentBefore;

  /// Content below (or right of) what shows.
  double get after => reversed ? position.extentBefore : position.extentAfter;

  bool get scrolls => before >= 1 || after >= 1;

  Map<String, dynamic> summary() {
    final key = owner.getKey("key")?.value.toString();
    return {
      "id": owner.id,
      "type": owner.type,
      if (key != null) "key": key,
    };
  }

  Map<String, dynamic> toMap() => {
        ...summary(),
        "axis": axis == Axis.vertical ? "vertical" : "horizontal",
        "rect": [
          AppDriver._round(rect.left),
          AppDriver._round(rect.top),
          AppDriver._round(rect.width),
          AppDriver._round(rect.height),
        ],
        "before": AppDriver._round(before),
        "after": AppDriver._round(after),
        if (covered) "covered": true,
        if (layer != "page") "layer": layer,
      };
}

class _FoundItem {
  _FoundItem(this.item) : failure = null;
  _FoundItem.fail(this.failure) : item = null;
  final _Item? item;
  final Map<String, dynamic>? failure;
}

class _Item {
  _Item({
    required this.control,
    required this.element,
    required this.box,
    required this.rect,
    this.visible = true,
    this.whole = true,
    required this.text,
    required this.around,
    required this.layer,
    required this.hitBox,
  });

  final Control? control; // null for a label
  final Element element;
  final RenderBox box;
  final Rect rect;

  /// Some of it shows; [whole]: all of it does. A control a scrolling area
  /// built but doesn't show (only listed with `offscreen`) is neither, and
  /// its [rect] is where it would be.
  final bool visible;
  final bool whole;
  final String? text;
  final int? around;
  final String layer;
  final RenderBox hitBox;
  bool covered = false;

  String? get key => control?.getKey("key")?.value.toString();

  String? get tooltip {
    final t = control?.get("tooltip");
    return t is String ? t : null;
  }

  List<String> get events =>
      control == null ? const [] : AppDriver._events(control!);

  bool get disabled => control?.disabled ?? false;

  /// The control's current value: a field's text, a checkbox's state. Never
  /// a password.
  dynamic get value {
    final c = control;
    if (c == null || c.type == "Text") return null;
    if (c.get<bool>("password") == true) return null;
    final v = c.properties["value"];
    if (v is String) return AppDriver._clip(v);
    return v is num || v is bool ? v : null;
  }

  Map<String, dynamic> summary() => {
        if (control != null) "id": control!.id,
        "type": control?.type ?? "label",
        if (key != null) "key": key,
        if (text != null) "text": text,
      };

  Map<String, dynamic> toMap() => {
        ...summary(),
        if (around != null) "in": around,
        if (value != null) "value": value,
        if (tooltip != null) "tooltip": tooltip,
        if (disabled) "disabled": true,
        if (events.isNotEmpty) "events": events,
        "rect": [
          AppDriver._round(rect.left),
          AppDriver._round(rect.top),
          AppDriver._round(rect.width),
          AppDriver._round(rect.height),
        ],
        if (covered) "covered": true,
        if (layer != "page") "layer": layer,
      };
}
