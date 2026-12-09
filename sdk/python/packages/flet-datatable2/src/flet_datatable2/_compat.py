"""Constructor compatibility for the deprecated DataTable2 controls."""

from functools import wraps
from inspect import Parameter, signature


def legacy_positional(*names):
    """Bind positional arguments in their pre-1.2 order before dataclass init."""

    def decorate(cls):
        init = cls.__init__
        init_signature = signature(init)
        params = init_signature.parameters
        positional = [
            params[name].replace(kind=Parameter.POSITIONAL_OR_KEYWORD) for name in names
        ]
        keywords = [
            p.replace(kind=Parameter.KEYWORD_ONLY)
            for p in params.values()
            if p.name != "self" and p.name not in names
        ]
        public_signature = init_signature.replace(
            parameters=[params["self"], *positional, *keywords]
        )

        @wraps(init)
        def legacy_init(self, *args, **kwargs):
            if args:
                # Also accept the core table's columns-first shorthand.
                if names[0] == "min_width" and isinstance(args[0], list):
                    args = (kwargs.pop("min_width", None), *args)
                if len(args) > len(names):
                    raise TypeError(
                        f"{cls.__name__} takes at most {len(names)} "
                        "positional arguments"
                    )
                init(self, **dict(zip(names, args)), **kwargs)
            else:
                init(self, **kwargs)

        legacy_init.__signature__ = public_signature
        cls.__init__ = legacy_init
        return cls

    return decorate
