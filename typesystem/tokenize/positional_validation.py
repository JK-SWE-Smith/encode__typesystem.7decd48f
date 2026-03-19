import typing

from typesystem.base import Message, ValidationError
from typesystem.fields import Field
from typesystem.schemas import Schema
from typesystem.tokenize.tokens import Token


import typing

from typesystem.base import Message, ValidationError
from typesystem.fields import Field
from typesystem.schemas import Schema
from typesystem.tokenize.tokens import Token


def validate_with_positions(*, token: Token, validator: typing.Union[Field,
    Schema]) -> typing.Any:
    """Validate a token with position information.
    
    Args:
        token: The token containing the value and position information.
        validator: A Field or Schema to validate the token's value.
    
    Returns:
        The validated value.
    
    Raises:
        ValidationError: If validation fails, with position information.
    """
    try:
        return validator.validate(token.value)
    except ValidationError as error:
        # Add position information from the token to the error
        error.update_position(
            start=token.start_position,
            end=token.end_position
        )
        raise error
