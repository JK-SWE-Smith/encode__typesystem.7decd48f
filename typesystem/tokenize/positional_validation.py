import typing

from typesystem.base import Message, ValidationError
from typesystem.fields import Field
from typesystem.schemas import Schema
from typesystem.tokenize.tokens import Token


def validate_with_positions(
    *, token: Token, validator: typing.Union[Field, Schema]
) -> typing.Any:
    pass
