try:
    import yaml
    from yaml.loader import SafeLoader
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore
    SafeLoader = None  # type: ignore

import typing

from typesystem.base import ParseError, Position
from typesystem.fields import Field
from typesystem.schemas import Schema
from typesystem.tokenize.positional_validation import validate_with_positions
from typesystem.tokenize.tokens import DictToken, ListToken, ScalarToken, Token


def _get_position(content: str, index: int) -> Position:
    return Position(
        line_no=content.count("\n", 0, index) + 1,
        column_no=index - content.rfind("\n", 0, index),
        char_index=index,
    )


def tokenize_yaml(content: typing.Union[str, bytes]) -> Token:
    """TODO: Implement this function"""
    # Decode bytes to string if necessary
    if isinstance(content, bytes):
        content = content.decode("utf-8")

    # Parse YAML content
    data = yaml.load(content, Loader=SafeLoader)

    # Track position as we build tokens
    char_index = 0

    def build_token(value: typing.Any, start_index: int) -> Token:
        nonlocal char_index
        if isinstance(value, dict):
            tokens = []
            for k, v in value.items():
                key_token = ScalarToken(
                    value=k,
                    start_position=_get_position(content, char_index),
                    end_position=_get_position(content, char_index + len(str(k))),
                )
                char_index += len(str(k)) + 1  # +1 for colon
                val_token = build_token(v, char_index)
                tokens.append((key_token, val_token))
            return DictToken(
                value=value,
                start_position=_get_position(content, start_index),
                end_position=_get_position(content, char_index),
                tokens=tokens,
            )
        elif isinstance(value, list):
            tokens = []
            for item in value:
                item_token = build_token(item, char_index)
                tokens.append(item_token)
            return ListToken(
                value=value,
                start_position=_get_position(content, start_index),
                end_position=_get_position(content, char_index),
                tokens=tokens,
            )
        else:
            str_value = str(value) if value is not None else ""
            end_index = start_index + len(str_value)
            return ScalarToken(
                value=value,
                start_position=_get_position(content, start_index),
                end_position=_get_position(content, end_index),
            )

    return build_token(data, 0)


def validate_yaml(
    content: typing.Union[str, bytes],
    validator: typing.Union[Field, Schema],
) -> typing.Any:
    """
    Parse and validate a YAML string, returning positionally marked error
    messages on parse or validation failures.

    content - A YAML string or bytestring.
    validator - A Field instance or Schema class to validate against.

    Returns a two-tuple of (value, error_messages)
    """
    assert yaml is not None, "'pyyaml' must be installed."

    token = tokenize_yaml(content)
    return validate_with_positions(token=token, validator=validator)
