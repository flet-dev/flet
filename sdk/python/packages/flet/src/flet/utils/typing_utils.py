import ast
import sys
from dataclasses import Field
from typing import Annotated, Any, _eval_type

__all__ = ["eval_type", "field_annotation"]

_EMPTY_TYPE_PARAMS = ()


def field_annotation(cls: type, field: Field) -> Any:
    """Resolve one field's annotation independently, preserving its metadata."""
    hint = field.type
    if isinstance(hint, str):
        # Postponed annotations use the imports of the class that declared the
        # field. Dataclasses reuse that same Field object when it is inherited.
        owner = next(
            base
            for base in reversed(cls.__mro__)
            if vars(base).get("__dataclass_fields__", {}).get(field.name) is field
        )
        globalns = vars(sys.modules[owner.__module__])
        localns = {**vars(owner), owner.__name__: owner}
        try:
            return eval(hint, globalns, localns)
        except (NameError, AttributeError):
            # A forward reference in the field type must not hide Annotated
            # metadata while the class decorator is collecting client policies.
            expr = ast.parse(hint, mode="eval").body
            try:
                return _defer_annotated_type(expr, globalns, localns)
            except (NameError, AttributeError):
                pass
    return hint


def _defer_annotated_type(expr: ast.expr, globalns: dict, localns: dict) -> Any:
    """Keep the Annotated metadata, quoting just its unresolved type argument."""
    if isinstance(expr, ast.Subscript) and isinstance(expr.slice, ast.Tuple):
        try:
            wrapper = eval(ast.unparse(expr.value), globalns, localns)
        except (NameError, AttributeError):
            return ast.unparse(expr)
        if wrapper is Annotated:
            base, *metadata = expr.slice.elts
            args = (
                _defer_annotated_type(base, globalns, localns),
                *(eval(ast.unparse(item), globalns, localns) for item in metadata),
            )
            return Annotated[args]
    return ast.unparse(expr)


def eval_type(annotation, globalns, localns, type_params=_EMPTY_TYPE_PARAMS):
    """
    Evaluates a type annotation using runtime namespaces.

    This helper prefers calling `typing._eval_type()` with `type_params` support and
    falls back to the older call signature for Python versions that do not accept
    `type_params`.

    Args:
        annotation: The type annotation object to evaluate.
        globalns: Global namespace used to resolve forward references.
        localns: Local namespace used to resolve forward references.
        type_params: Generic type parameters used by newer Python versions.

    Returns:
        The evaluated type annotation.
    """
    try:
        return _eval_type(annotation, globalns, localns, type_params=type_params)
    except TypeError:
        # Older Python versions don't accept type_params.
        return _eval_type(annotation, globalns, localns)
