import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_card_swiper/flutter_card_swiper.dart';

const _directions = {
  "left": CardSwiperDirection.left,
  "right": CardSwiperDirection.right,
  "top": CardSwiperDirection.top,
  "bottom": CardSwiperDirection.bottom,
};

class CardSwiperControl extends StatefulWidget {
  final Control control;

  const CardSwiperControl({super.key, required this.control});

  @override
  State<CardSwiperControl> createState() => _CardSwiperControlState();
}

class _CardSwiperControlState extends State<CardSwiperControl> {
  final _controller = CardSwiperController();

  @override
  void initState() {
    super.initState();
    widget.control.addInvokeMethodListener(_invokeMethod);
  }

  @override
  void dispose() {
    widget.control.removeInvokeMethodListener(_invokeMethod);
    _controller.dispose();
    super.dispose();
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "swipe":
        _controller.swipe(_directions[args["direction"]]!);
      case "undo":
        _controller.undo();
      default:
        throw Exception("Unknown CardSwiper method: $name");
    }
  }

  @override
  Widget build(BuildContext context) {
    final cards = widget.control.buildWidgets("cards");
    // Hidden cards aren't built: the positions in `cards` of the built ones.
    final positions = [
      for (final (i, card)
          in widget.control.children("cards", visibleOnly: false).indexed)
        if (card.visible) i,
    ];
    if (cards.isEmpty) {
      return LayoutControl(control: widget.control, child: const SizedBox());
    }

    Widget swiper = CardSwiper(
      controller: _controller,
      cardsCount: cards.length,
      numberOfCardsDisplayed:
          widget.control.getInt("visible_cards", 2)!.clamp(1, cards.length),
      isLoop: widget.control.getBool("loop", true)!,
      cardBuilder: (context, index, horizontalPercent, verticalPercent) =>
          cards[index],
      onSwipe: (previousIndex, currentIndex, direction) {
        widget.control.triggerEvent(
          "swipe",
          {"index": positions[previousIndex], "direction": direction.name},
        );
        return true;
      },
    );

    return LayoutControl(control: widget.control, child: swiper);
  }
}
