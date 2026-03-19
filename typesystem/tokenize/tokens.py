import typing

from typesystem.base import Position


class Token:

    def __init__(self, value: typing.Any, start_index: int, end_index: int,
        content: str='') ->None:
        """TODO: Implement this function"""
        self._value = value
        self._start_index = start_index
        self._end_index = end_index
        self._content = content

    def _get_value(self) ->typing.Any:
        """TODO: Implement this function"""
        return self._value

    def _get_child_token(self, key: typing.Any) ->'Token':
        """TODO: Implement this function"""
        raise NotImplementedError()

    def _get_key_token(self, key: typing.Any) ->'Token':
        """TODO: Implement this function"""
        raise NotImplementedError()

    @property
    def string(self) ->str:
        """TODO: Implement this function"""
        return self._content[self._start_index:self._end_index]

    @property
    def value(self) ->typing.Any:
        """TODO: Implement this function"""
        return self._get_value()

    @property
    def start(self) ->Position:
        """TODO: Implement this function"""
        return self._get_position(self._start_index)

    @property
    def end(self) ->Position:
        """TODO: Implement this function"""
        return self._get_position(self._end_index)

    def lookup(self, index: list) ->'Token':
        """
        Given an index, lookup a child token within this structure.
        """
        """TODO: Implement this function"""
        token = self
        for key in index:
            token = token._get_child_token(key)
        return token

    def lookup_key(self, index: list) ->'Token':
        """
        Given an index, lookup a token for a dictionary key within this structure.
        """
        """TODO: Implement this function"""
        token = self
        for key in index:
            token = token._get_key_token(key)
        return token

    def _get_position(self, index: int) ->Position:
        """TODO: Implement this function"""
        line = 1
        column = 1
        for i in range(index):
            if self._content[i] == '\n':
                line += 1
                column = 1
            else:
                column += 1
        return Position(index=index, line=line, column=column)

    def __repr__(self) ->str:
        """TODO: Implement this function"""
        return f"{type(self).__name__}(value={self._value!r}, start={self._start_index}, end={self._end_index})"

    def __eq__(self, other: typing.Any) ->bool:
        """TODO: Implement this function"""
        if not isinstance(other, Token):
            return False
        return (
            self._value == other._value
            and self._start_index == other._start_index
            and self._end_index == other._end_index
        )


class ScalarToken(Token):
    def __hash__(self) -> typing.Any:
        return hash(self._value)

    def _get_value(self) -> typing.Any:
        return self._value


class DictToken(Token):
    def __init__(self, *args: typing.Any, **kwargs: typing.Any) -> None:
        super().__init__(*args, **kwargs)
        self._child_keys = {k._value: k for k in self._value.keys()}
        self._child_tokens = {k._value: v for k, v in self._value.items()}

    def _get_value(self) -> typing.Any:
        return {
            key_token._get_value(): value_token._get_value()
            for key_token, value_token in self._value.items()
        }

    def _get_child_token(self, key: typing.Any) -> Token:
        return self._child_tokens[key]

    def _get_key_token(self, key: typing.Any) -> Token:
        return self._child_keys[key]


class ListToken(Token):
    def _get_value(self) -> typing.Any:
        return [token._get_value() for token in self._value]

    def _get_child_token(self, key: typing.Any) -> Token:
        return self._value[key]
