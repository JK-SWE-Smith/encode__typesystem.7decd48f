import typing

from typesystem.base import Message, ValidationError
from typesystem.fields import Field
from typesystem.schemas import Schema
from typesystem.tokenize.tokens import Token


def validate_with_positions(
    *, token: Token, validator: typing.Union[Field, Schema]
) -> typing.Any:
    try:
        return validator.validate(token.value)
    except ValidationError as error:
        for message in error.messages():
            if message.code == "required":
                field = message.index[-1]
                token = token.lookup(message.index[:-1])
                text = f"The field {field!r} is required."
            else:
                text = message.text
            messages.append(positional_message)
        messages = sorted(
            messages, key=lambda m: m.start_position.char_index  # type: ignore
        )
        raise ValidationError(messages=messages)
