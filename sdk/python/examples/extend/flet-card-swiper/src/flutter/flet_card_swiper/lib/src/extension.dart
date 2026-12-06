import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';

import 'flet_card_swiper.dart';

class Extension extends FletExtension {
  @override
  Widget? createWidget(Key? key, Control control) {
    switch (control.type) {
      case "flet_card_swiper.CardSwiper":
        return CardSwiperControl(control: control);
      default:
        return null;
    }
  }
}
