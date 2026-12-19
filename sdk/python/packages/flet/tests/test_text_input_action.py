from inspect import Parameter, signature

import flet as ft


def test_cupertino_text_input_action_stays_keyword_only():
    parameters = signature(ft.CupertinoTextField).parameters
    assert parameters["text_input_action"].kind is Parameter.KEYWORD_ONLY
