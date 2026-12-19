---
class_name: "flet_charts.matplotlib_chart.MatplotlibChart"
examples: "extensions/charts/matplotlib_chart"
example_images: "test-images/examples/extensions/charts/golden/macos/matplotlib_chart"
example_media: "examples/extensions/charts/matplotlib_chart/media"
title: "MatplotlibChart"
---

import {ClassMembers, ClassSummary, CodeExample, Image} from '@site/src/components/crocodocs';

<ClassSummary name={frontMatter.class_name} />

## Examples

<CodeExample path={frontMatter.examples + '/bar_chart/main.py'} language="python" />

<Image src={frontMatter.example_images + '/bar_chart.png'} width="65%" />

### Declarative apps

In a component, create the figure once with [`use_memo`](../../types/usememo.md) and change it on each render: the chart redraws a figure that has changed since it was last drawn. A chart given another figure switches to it.

A figure created with `plt.subplots()` directly in the component's body is a new one on every render, which resets zoom and pan, and `pyplot` keeps each of them in memory until `plt.close(figure)`. Close a figure the component no longer needs in the cleanup of a [`use_effect`](../../types/useeffect.md).

<CodeExample path={frontMatter.examples + '/declarative/main.py'} language="python" />

<Image src={frontMatter.example_images + '/declarative_sine.png'} width="65%" />

To animate a figure, change it in an async [`use_effect`](../../types/useeffect.md) and call `figure.canvas.draw_idle()` for each frame; the component isn't rendered again.

<CodeExample path={frontMatter.examples + '/declarative_animate/main.py'} language="python" />

<Image src={frontMatter.example_media + '/declarative_animate.png'} width="65%" />

<ClassMembers name={frontMatter.class_name} />
