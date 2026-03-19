import typing
from collections.abc import MutableMapping

from typesystem.base import ValidationError
from typesystem.fields import Field, Message


class Schema(Field):
    errors = {'type': 'Must be an object.', 'null': 'May not be null.',
        'invalid_key': 'All object keys must be strings.', 'required':
        'This field is required.'}

    def __init__(self, fields: typing.Dict[str, Field], **kwargs: typing.Any
        ) -> None:
        super().__init__(**kwargs)
        self.fields = fields

    def validate(self, value: typing.Any) -> typing.Any:
        if value is None and self.allow_null:
            return None
        elif value is None:
            raise self.validation_error("null")

        if not isinstance(value, dict):
            raise self.validation_error("type")

        errors = {}
        for key in self.fields:
            field = self.fields[key]
            if key not in value:
                if field.is_required:
                    errors[key] = [self.errors['required']]
            else:
                try:
                    field.validate(value[key])
                except ValidationError as e:
                    errors[key] = e.messages

        if errors:
            raise ValidationError(errors)

        return value

    def serialize(self, obj: typing.Any) -> typing.Optional[typing.Dict[str,
        typing.Any]]:
        if obj is None:
            return None

        result = {}
        for key in self.fields:
            if key in obj:
                result[key] = self.fields[key].serialize(obj[key])

        return result


class Definitions(MutableMapping):
    def __init__(self, *args: typing.Any, **kwargs: typing.Any) -> None:
        self._definitions = dict(*args, **kwargs)  # type: dict

    def __getitem__(self, key: typing.Any) -> typing.Any:
        return self._definitions[key]

    def __iter__(self) -> typing.Iterator[typing.Any]:
        return iter(self._definitions)

    def __len__(self) -> int:
        return len(self._definitions)

    def __setitem__(self, key: typing.Any, value: typing.Any) -> None:
        assert (
            key not in self._definitions
        ), r"Definition for {key!r} has already been set."
        self._definitions[key] = value

    def __delitem__(self, key: typing.Any) -> None:
        del self._definitions[key]


class Reference(Field):
    errors = {"null": "May not be null."}

    def __init__(
        self,
        to: str,
        definitions: Definitions,
        **kwargs: typing.Any,
    ) -> None:
        super().__init__(**kwargs)
        self.to = to
        self.definitions = definitions

    @property
    def target(self) -> typing.Any:
        return self.definitions[self.to]

    def validate(self, value: typing.Any) -> typing.Any:
        if value is None and self.allow_null:
            return None
        elif value is None:
            raise self.validation_error("null")

        return self.target.validate(value)

    def serialize(self, obj: typing.Any) -> typing.Any:
        if obj is None:
            return None
        return dict(obj)
