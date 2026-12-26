import 'dart:math' as math;
import 'dart:ui' show SemanticsRole;

import 'package:material_ui/material_ui.dart';

import '../models/control.dart';
import '../utils/colors.dart';
import '../utils/numbers.dart';
import 'base_controls.dart';

/// Renders `WavyProgressBar` and `WavyProgressRing`.
class WavyProgressControl extends StatelessWidget {
  final Control control;

  const WavyProgressControl({super.key, required this.control});

  @override
  Widget build(BuildContext context) {
    debugPrint("${control.type} build: ${control.id}");
    final theme = Theme.of(context);
    final circular = control.type == "WavyProgressRing";
    final value = control.getDouble("value")?.clamp(0.0, 1.0);
    final wavelength = control.getDouble(
        "wavelength", circular ? 15 : (value == null ? 20 : 40))!;

    return LayoutControl(
      control: control,
      child: Semantics(
        label: control.getString("semantics_label"),
        role: value != null
            ? SemanticsRole.progressBar
            : SemanticsRole.loadingSpinner,
        minValue: value != null ? '0' : null,
        maxValue: value != null ? '100' : null,
        value: value != null ? '${(value * 100).round()}' : null,
        child: _WavyProgress(
          circular: circular,
          value: value,
          color: control.getColor("color", context) ??
              theme.progressIndicatorTheme.color ??
              theme.colorScheme.primary,
          trackColor: control.getColor("bgcolor", context) ??
              (circular
                  ? theme.progressIndicatorTheme.circularTrackColor
                  : theme.progressIndicatorTheme.linearTrackColor) ??
              theme.colorScheme.secondaryContainer,
          strokeWidth: control.getDouble("stroke_width", 4)!,
          trackGap: control.getDouble("track_gap", 4)!,
          amplitude: control.getDouble("amplitude", circular ? 1.6 : 3)!,
          wavelength: wavelength,
          waveSpeed: control.getDouble("wave_speed", wavelength)!,
        ),
      ),
    );
  }
}

class _WavyProgress extends StatefulWidget {
  final bool circular;
  final double? value;
  final Color color;
  final Color trackColor;
  final double strokeWidth;
  final double trackGap;
  final double amplitude;
  final double wavelength;

  /// How far the wave moves in a second.
  final double waveSpeed;

  const _WavyProgress({
    required this.circular,
    required this.value,
    required this.color,
    required this.trackColor,
    required this.strokeWidth,
    required this.trackGap,
    required this.amplitude,
    required this.wavelength,
    required this.waveSpeed,
  });

  /// The wave is flat close to the start and the end.
  double get _amplitudeFactor =>
      value == null || (value! > 0.1 && value! < 0.95) ? 1 : 0;

  @override
  State<_WavyProgress> createState() => _WavyProgressState();
}

class _WavyProgressState extends State<_WavyProgress>
    with TickerProviderStateMixin {
  /// The part of a wavelength the wave has moved by.
  late final _phase = AnimationController(vsync: this);
  late final _amplitude = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 500),
      value: widget._amplitudeFactor);

  /// The position in the cycle of the indeterminate animation.
  late final _cycle = AnimationController(
      vsync: this,
      duration: Duration(milliseconds: widget.circular ? 6000 : 1750));

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _updateAnimations();
  }

  @override
  void didUpdateWidget(_WavyProgress oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget._amplitudeFactor != oldWidget._amplitudeFactor) {
      _amplitude.animateTo(widget._amplitudeFactor, curve: Easing.standard);
    }
    _updateAnimations();
  }

  @override
  void dispose() {
    _phase.dispose();
    _amplitude.dispose();
    _cycle.dispose();
    super.dispose();
  }

  void _updateAnimations() {
    final period = widget.waveSpeed > 0 &&
            widget.amplitude > 0 &&
            widget._amplitudeFactor > 0 &&
            !MediaQuery.disableAnimationsOf(context)
        ? Duration(
            microseconds: (widget.wavelength / widget.waveSpeed * 1e6).round())
        : null;
    if (period == null) {
      _phase.stop();
    } else if (!_phase.isAnimating || _phase.duration != period) {
      _phase.duration = period;
      _phase.repeat();
    }

    if (widget.value != null) {
      _cycle.stop();
    } else if (!_cycle.isAnimating) {
      _cycle.repeat();
    }
  }

  @override
  Widget build(BuildContext context) {
    final painter = widget.circular
        ? _WavyRingPainter(widget, _phase, _amplitude, _cycle)
        : _WavyBarPainter(
            widget, _phase, _amplitude, _cycle, Directionality.of(context));
    if (widget.circular) {
      return RepaintBoundary(
          child: CustomPaint(painter: painter, size: const Size.square(48)));
    }
    return LimitedBox(
      maxWidth: 240,
      child: RepaintBoundary(
        child: CustomPaint(
            painter: painter,
            size: Size(
                double.infinity, widget.strokeWidth + 2 * widget.amplitude)),
      ),
    );
  }
}

abstract class _WavyPainter extends CustomPainter {
  final _WavyProgress config;
  final Animation<double> phase;
  final Animation<double> amplitude;
  final Animation<double> cycle;

  _WavyPainter(this.config, this.phase, this.amplitude, this.cycle)
      : super(repaint: Listenable.merge([phase, amplitude, cycle]));

  Paint stroke(Color color) => Paint()
    ..color = color
    ..style = PaintingStyle.stroke
    ..strokeWidth = config.strokeWidth
    ..strokeCap = StrokeCap.round
    ..strokeJoin = StrokeJoin.round;

  @override
  bool shouldRepaint(_WavyPainter oldDelegate) => true;
}

class _WavyBarPainter extends _WavyPainter {
  final TextDirection textDirection;

  _WavyBarPainter(super.config, super.phase, super.amplitude, super.cycle,
      this.textDirection);

  /// The position of a line's end that starts moving [delay] milliseconds into
  /// the cycle and arrives after [duration].
  double _at(int delay, int duration) => Easing.emphasizedAccelerate
      .transform(((cycle.value * 1750 - delay) / duration).clamp(0.0, 1.0));

  @override
  void paint(Canvas canvas, Size size) {
    final cap = config.strokeWidth / 2;
    // Round caps extend past the ends of a line.
    final length = size.width - config.strokeWidth;
    if (length <= 0) return;

    if (textDirection == TextDirection.rtl) {
      canvas.translate(size.width, 0);
      canvas.scale(-1, 1);
    }
    canvas.translate(cap, size.height / 2);

    final value = config.value;
    final lines = value != null
        ? [(0.0, value)]
        : [
            (_at(900, 850), _at(650, 850)),
            (_at(250, 1000), _at(0, 1000)),
          ];

    final track = stroke(config.trackColor);
    final active = stroke(config.color);
    final gap = config.trackGap + config.strokeWidth;
    var trackStart = 0.0;
    for (final (start, end) in lines) {
      if (end <= start) continue;
      final trackEnd = start * length - gap;
      if (trackEnd > trackStart) {
        canvas.drawLine(Offset(trackStart, 0), Offset(trackEnd, 0), track);
      }
      canvas.drawPath(_wave(start * length, end * length), active);
      trackStart = end * length + gap;
    }
    if (trackStart < length) {
      canvas.drawLine(Offset(trackStart, 0), Offset(length, 0), track);
    }
    // The stop indicator marks the end of the track.
    if (value != null && trackStart <= length) {
      canvas.drawCircle(
          Offset(length, 0), math.min(cap, 2), Paint()..color = config.color);
    }
  }

  Path _wave(double start, double end) {
    final height = config.amplitude * amplitude.value;
    double y(double x) =>
        height * math.sin(2 * math.pi * (x / config.wavelength - phase.value));

    final path = Path()..moveTo(start, y(start));
    if (height > 0) {
      final step = math.max(1.0, config.wavelength / 24);
      for (var x = start + step; x < end; x += step) {
        path.lineTo(x, y(x));
      }
    }
    return path..lineTo(end, y(end));
  }
}

class _WavyRingPainter extends _WavyPainter {
  _WavyRingPainter(super.config, super.phase, super.amplitude, super.cycle);

  @override
  void paint(Canvas canvas, Size size) {
    final radius =
        (size.shortestSide - config.strokeWidth) / 2 - config.amplitude;
    if (radius <= 0) return;

    var rotation = 0.0;
    double sweep;
    if (config.value case final value?) {
      sweep = value * 2 * math.pi;
    } else {
      // Three turns per cycle, plus a quick quarter turn four times.
      final quarter = cycle.value * 4;
      rotation = 6 * math.pi * cycle.value +
          math.pi /
              2 *
              (quarter.floor() +
                  Easing.emphasizedDecelerate
                      .transform(math.min(1, (quarter % 1) * 5)));
      final t = 1 - (2 * cycle.value - 1).abs();
      sweep = 2 * math.pi * (0.1 + (0.87 - 0.1) * Easing.standard.transform(t));
    }

    canvas.translate(size.width / 2, size.height / 2);
    canvas.rotate(rotation - math.pi / 2);

    final gap = sweep > 0 ? (config.trackGap + config.strokeWidth) / radius : 0;
    final trackSweep = 2 * math.pi - sweep - 2 * gap;
    if (trackSweep > 0) {
      canvas.drawArc(Rect.fromCircle(center: Offset.zero, radius: radius),
          sweep + gap, trackSweep, false, stroke(config.trackColor));
    }
    if (sweep > 0) {
      canvas.drawPath(_wave(radius, sweep), stroke(config.color));
    }
  }

  Path _wave(double radius, double sweep) {
    // A whole number of waves, so that the ends of a full circle meet.
    final waves =
        math.max(3, (2 * math.pi * radius / config.wavelength).round());
    final height = config.amplitude * amplitude.value;
    final steps = math.max(2, (sweep / (2 * math.pi) * waves * 24).ceil());

    final path = Path();
    for (var i = 0; i <= steps; i++) {
      final angle = sweep * i / steps;
      final r =
          radius + height * math.sin(waves * angle - 2 * math.pi * phase.value);
      final x = r * math.cos(angle);
      final y = r * math.sin(angle);
      i == 0 ? path.moveTo(x, y) : path.lineTo(x, y);
    }
    return path;
  }
}
