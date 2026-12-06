import flet as ft


@ft.control("{{cookiecutter.control_type}}")
class {{cookiecutter.control_name}}(ft.LayoutControl):
    """
    Shows a text. Describe here what your control does.
    """

    value: str = ""
    """
    The text to show.
    """
