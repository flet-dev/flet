---
title: "Built-in extensions"
---

Flet controls based on 3rd-party Flutter packages are published on PyPI as separate packages. Their source lives in the [`sdk/python/packages`](https://github.com/flet-dev/flet/tree/main/sdk/python/packages) folder of the Flet repository:

* [flet-ads](https://pypi.org/project/flet-ads/)
* [flet-audio](https://pypi.org/project/flet-audio/)
* [flet-audio-recorder](https://pypi.org/project/flet-audio-recorder/)
* [flet-camera](https://pypi.org/project/flet-camera/)
* [flet-charts](https://pypi.org/project/flet-charts/)
* [flet-code-editor](https://pypi.org/project/flet-code-editor/)
* [flet-color-pickers](https://pypi.org/project/flet-color-pickers/)
* [flet-datatable2](https://pypi.org/project/flet-datatable2/) (deprecated: use [`DataTable`](../controls/datatable/index.md) with [`scroll`][flet.DataTable.scroll] set)
* [flet-flashlight](https://pypi.org/project/flet-flashlight/)
* [flet-fluent-ui](https://pypi.org/project/flet-fluent-ui/)
* [flet-geolocator](https://pypi.org/project/flet-geolocator/)
* [flet-lottie](https://pypi.org/project/flet-lottie/)
* [flet-local-auth](https://pypi.org/project/flet-local-auth/)
* [flet-map](https://pypi.org/project/flet-map/)
* [flet-notifications](https://pypi.org/project/flet-notifications/)
* [flet-permission-handler](https://pypi.org/project/flet-permission-handler/)
* [flet-rive](https://pypi.org/project/flet-rive/)
* [flet-secure-storage](https://pypi.org/project/flet-secure-storage/)
* [flet-shadcn-ui](https://pypi.org/project/flet-shadcn-ui/)
* [flet-spinkit](https://pypi.org/project/flet-spinkit/)
* [flet-video](https://pypi.org/project/flet-video/)
* [flet-webview](https://pypi.org/project/flet-webview/)

To use a built-in Flet extension in your project, add it to the `dependencies` section of your `pyproject.toml` file, for example:

```toml title="pyproject.toml"
dependencies = [
  "flet-audio",
  "flet>=1.0.0",
]
```

The prebuilt client of [`flet run`](../cli/flet-run.md) includes them all, except on Linux: there
its default **light** flavor leaves out flet-audio, flet-video, flet-rive and flet-webview, which
then show as unknown controls. The **full** flavor includes them, with limits that depend on the
distribution: WebView needs Debian 12 or Ubuntu 22.04 and later, Rive Ubuntu 24.04 on x86-64, and
the full client starts only once their system libraries are installed. See
[Desktop flavor](../getting-started/installation.md#linux) for how to select it, and
[Linux system libraries](../reference/linux-system-libraries.md#full-desktop-client) for the
packages to install.

Their source is also a reference for [writing your own](user-extensions.md): each one wraps a
Flutter package in the same way.
