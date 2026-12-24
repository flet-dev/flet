# Introduction

{{cookiecutter.control_name}} for Flet.

## Examples

```python
import flet as ft

from {{cookiecutter.project_name_underscore}} import {{cookiecutter.control_name}}


def main(page: ft.Page):
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    page.add(
        ft.Container(
            width=300,
            height=150,
            alignment=ft.Alignment.CENTER,
            bgcolor=ft.Colors.PURPLE_200,
            content={{cookiecutter.control_name}}(
                value="Hello from {{cookiecutter.control_name}}!",
                tooltip="A property of every LayoutControl",
            ),
        )
    )


ft.run(main)
```

## Classes

[{{cookiecutter.control_name}}]({{cookiecutter.control_name}}.md)
