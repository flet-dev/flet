# Introduction

`CardSwiper` shows a stack of cards that the user swipes away, one at a time. It is based on the
[flutter_card_swiper](https://pub.dev/packages/flutter_card_swiper) Flutter package.

## Example

```python
import flet as ft

from flet_card_swiper import CardSwiper, SwipeDirection, SwipeEvent


def main(page: ft.Page):
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    def handle_swipe(e: SwipeEvent):
        side = "kept" if e.direction == SwipeDirection.RIGHT else "skipped"
        print(f"Card {e.index} {side}")

    page.add(
        CardSwiper(
            cards=[
                ft.Container(bgcolor=color, border_radius=24)
                for color in (ft.Colors.PINK_300, ft.Colors.BLUE_300, ft.Colors.TEAL_300)
            ],
            width=320,
            height=420,
            on_swipe=handle_swipe,
        )
    )


ft.run(main)
```

The example app in `examples/flet_card_swiper_example` shows every feature.

## Classes

[CardSwiper](CardSwiper.md)
