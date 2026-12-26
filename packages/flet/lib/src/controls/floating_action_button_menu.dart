import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../extensions/control.dart';
import '../models/control.dart';
import '../utils/expressive.dart';
import '../utils/numbers.dart';
import '../widgets/error.dart';
import 'base_controls.dart';

/// The space between the button and the menu, and around the menu.
const _menuGap = 8.0;

class FloatingActionButtonMenuControl extends StatefulWidget {
  final Control control;

  const FloatingActionButtonMenuControl({super.key, required this.control});

  @override
  State<FloatingActionButtonMenuControl> createState() =>
      _FloatingActionButtonMenuControlState();
}

class _FloatingActionButtonMenuControlState
    extends State<FloatingActionButtonMenuControl>
    with SingleTickerProviderStateMixin {
  final _portal = OverlayPortalController();
  final _link = LayerLink();
  final _focusNode = FocusNode();

  /// Whether opening the menu moved the focus to the button.
  bool _tookFocus = false;
  late final _animation = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 350),
      reverseDuration: const Duration(milliseconds: 200))
    ..addStatusListener((status) {
      if (status.isDismissed && !_open && _portal.isShowing) _portal.hide();
    });

  /// Closes the menu instead of the page when the user goes back.
  LocalHistoryEntry? _historyEntry;

  bool _open = false;

  /// Where the menu is, relative to the button: -1 or 1 on each axis, or 0 to
  /// center it horizontally.
  Alignment _side = Alignment.topRight;
  double _maxHeight = double.infinity;
  Size? _windowSize;

  @override
  void dispose() {
    // Removing the entry of an open menu would report that the user closed it.
    _open = false;
    _historyEntry?.remove();
    _animation.dispose();
    _focusNode.dispose();
    super.dispose();
  }

  /// Opens or closes the menu for the user.
  void _setOpen(bool open) {
    if (open == _open || (open && widget.control.disabled)) return;
    widget.control.updateProperties({"open": open}, notify: true);
    widget.control.triggerEvent("change", open);
  }

  /// Shows or hides the menu. Runs after a frame, when the button has a size.
  void _applyOpen() {
    if (!mounted) return;
    if (_open) {
      _placeMenu();
      _portal.show();
      _animation.forward();
      if (_historyEntry == null) {
        final entry = LocalHistoryEntry(
            impliesAppBarDismissal: false,
            onRemove: () {
              _historyEntry = null;
              if (mounted) _setOpen(false);
            });
        ModalRoute.of(context)?.addLocalHistoryEntry(entry);
        _historyEntry = entry;
        // Escape reaches the menu only when the focus is in it.
        _tookFocus = !_focusNode.hasFocus;
        _focusNode.requestFocus();
      }
    } else {
      _animation.reverse();
      _historyEntry?.remove();
      if (_tookFocus && _focusNode.hasFocus) {
        _focusNode.unfocus(
            disposition: UnfocusDisposition.previouslyFocusedChild);
      }
    }
  }

  /// Opens the menu toward the side of the window with more space.
  void _placeMenu() {
    final overlay =
        Overlay.of(context).context.findRenderObject()! as RenderBox;
    final box = context.findRenderObject()! as RenderBox;
    final button = box.localToGlobal(Offset.zero, ancestor: overlay) & box.size;
    final x = button.center.dx / overlay.size.width;
    final up = button.center.dy > overlay.size.height / 2;
    setState(() {
      _side = Alignment(x > 0.6 ? 1 : (x < 0.4 ? -1 : 0), up ? -1 : 1);
      _maxHeight = up ? button.top : overlay.size.height - button.bottom;
    });
  }

  Widget _buildMenu(BuildContext context) {
    final items = widget.control.children("items");
    final colors = Theme.of(context).colorScheme;
    final up = _side.y < 0;

    Widget buildItem(int index, Control item) {
      item.notifyParent = true;
      // The items appear one after another, starting next to the button.
      final order = up ? items.length - 1 - index : index;
      final start = 0.5 * order / items.length;
      final curve = CurveTween(curve: Interval(start, start + 0.5));
      return FadeTransition(
        key: ValueKey(item.id),
        opacity: _animation.drive(curve),
        child: ScaleTransition(
          alignment: Alignment(_side.x, 0),
          scale: _animation
              .drive(curve)
              .drive(CurveTween(curve: Curves.easeOutBack))
              .drive(Tween(begin: 0.6, end: 1)),
          child: buildExpressiveButton(
            variant: ExpressiveButtonVariant.filled,
            onPressed: item.disabled
                ? null
                : () {
                    _setOpen(false);
                    item.triggerEvent("click");
                  },
            icon: item.buildIconOrWidget("icon"),
            label: item.buildTextOrWidget("content"),
            style: ButtonStyle(
              sizeVariant: ButtonSizeVariant.medium,
              backgroundColor: item.disabled
                  ? null
                  : WidgetStatePropertyAll(colors.primaryContainer),
              foregroundColor: item.disabled
                  ? null
                  : WidgetStatePropertyAll(colors.onPrimaryContainer),
              iconColor: item.disabled
                  ? null
                  : WidgetStatePropertyAll(colors.onPrimaryContainer),
              overlayColor: item.disabled
                  ? null
                  : WidgetStateProperty.resolveWith((states) =>
                      colors.onPrimaryContainer.withValues(
                          alpha: states.contains(WidgetState.pressed) ||
                                  states.contains(WidgetState.focused)
                              ? 0.1
                              : states.contains(WidgetState.hovered)
                                  ? 0.08
                                  : 0)),
            ),
          ),
        ),
      );
    }

    return Positioned(
      left: 0,
      top: 0,
      child: CompositedTransformFollower(
        link: _link,
        targetAnchor: _side,
        followerAnchor: Alignment(_side.x, -_side.y),
        // Undoes the horizontal padding of the menu.
        offset: Offset(_side.x * _menuGap, 0),
        child: TapRegion(
          groupId: _link,
          child: IgnorePointer(
            ignoring: !_open,
            child: ConstrainedBox(
              constraints: BoxConstraints(maxHeight: _maxHeight),
              child: SingleChildScrollView(
                reverse: up,
                // Leaves room for items that grow past their size as they appear.
                padding: const EdgeInsets.all(_menuGap),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: switch (_side.x) {
                    0 => CrossAxisAlignment.center,
                    // Start and end depend on the text direction.
                    final x => (x > 0) ==
                            (Directionality.of(context) == TextDirection.ltr)
                        ? CrossAxisAlignment.end
                        : CrossAxisAlignment.start,
                  },
                  spacing: 4,
                  children: [
                    for (final (index, item) in items.indexed)
                      buildItem(index, item)
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildButton(BuildContext context) {
    final control = widget.control;
    final theme = Theme.of(context).floatingActionButtonTheme;
    final colors = Theme.of(context).colorScheme;
    final localizations = MaterialLocalizations.of(context);
    final closedIcon =
        control.buildIconOrWidget("icon") ?? const Icon(Icons.add);
    final openIcon = control.buildIconOrWidget("open_icon") ??
        const Icon(Icons.close, size: 20);

    return AnimatedBuilder(
      animation: _animation,
      builder: (context, _) {
        final t = Curves.easeInOut.transform(_animation.value);
        final showsOpenIcon = _animation.value > 0.5;
        return MergeSemantics(
            child: Semantics(
          label: _open
              ? localizations.closeButtonTooltip
              : localizations.showMenuTooltip,
          expanded: _open,
          child: FloatingActionButton(
            heroTag: control.id,
            focusNode: _focusNode,
            onPressed: control.disabled ? null : () => _setOpen(!_open),
            backgroundColor: Color.lerp(
                theme.backgroundColor ?? colors.primaryContainer,
                colors.primary,
                t),
            foregroundColor: Color.lerp(
                theme.foregroundColor ?? colors.onPrimaryContainer,
                colors.onPrimary,
                t),
            shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(16 + 12 * t)),
            // One icon turns away as the other turns into place.
            child: Transform.rotate(
              angle: (showsOpenIcon ? t - 1 : t) * 1.5708,
              child: Opacity(
                opacity: (2 * t - 1).abs(),
                child: showsOpenIcon ? openIcon : closedIcon,
              ),
            ),
          ),
        ));
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    debugPrint("FloatingActionButtonMenu build: ${widget.control.id}");

    if (widget.control.children("items").isEmpty) {
      return const ErrorControl(
          "FloatingActionButtonMenu.items must contain at least one visible item");
    }

    final open = widget.control.getBool("open", false)!;
    final windowSize = MediaQuery.sizeOf(context);
    if (open != _open || (open && windowSize != _windowSize)) {
      _open = open;
      _windowSize = windowSize;
      WidgetsBinding.instance.addPostFrameCallback((_) => _applyOpen());
    }

    return LayoutControl(
      control: widget.control,
      child: Theme(
        data: withStyleVariant(
            Theme.of(context), StyleVariant.material3Expressive),
        child: TapRegion(
          groupId: _link,
          onTapOutside: (_) => _setOpen(false),
          child: CallbackShortcuts(
            bindings: {
              if (open)
                const SingleActivator(LogicalKeyboardKey.escape): () =>
                    _setOpen(false),
            },
            child: OverlayPortal(
              controller: _portal,
              overlayChildBuilder: _buildMenu,
              child: CompositedTransformTarget(
                  link: _link, child: Builder(builder: _buildButton)),
            ),
          ),
        ),
      ),
    );
  }
}
