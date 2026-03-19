import re
import typing
from json.decoder import JSONDecodeError, JSONDecoder, scanstring  # type: ignore

from typesystem.base import ParseError, Position
from typesystem.fields import Field
from typesystem.schemas import Schema
from typesystem.tokenize.positional_validation import validate_with_positions
from typesystem.tokenize.tokens import DictToken, ListToken, ScalarToken, Token

FLAGS = re.VERBOSE | re.MULTILINE | re.DOTALL
WHITESPACE = re.compile(r"[ \t\n\r]*", FLAGS)
WHITESPACE_STR = " \t\n\r"
NUMBER_RE = re.compile(
    r"(-?(?:0|[1-9]\d*))(\.\d+)?([eE][-+]?\d+)?",
    (re.VERBOSE | re.MULTILINE | re.DOTALL),
)


def _TokenizingJSONObject(s_and_end: typing.Tuple[str, int], strict: bool,
    scan_once: typing.Callable[[str, int], typing.Tuple[Token, int]], memo:
    dict, content: str, _w: typing.Callable=WHITESPACE.match, _ws: str=
    WHITESPACE_STR) ->typing.Tuple[dict, int]:
    """TODO: Implement this function"""
    s, end = s_and_end
    length = len(s)
    
    # Skip whitespace
    while end < length:
        m = _w(s, end)
        if m:
            end = m.end()
        break
    
    # Check for empty object
    if end >= length or s[end] != '"':
        if strict:
            raise JSONDecodeError("Expecting property name enclosed in double quotes", s, end)
        # In non-strict mode, try to find the closing brace
        # by scanning for it
        if end < length and s[end] == '}':
            return {}, end + 1
        raise JSONDecodeError("Expecting property name", s, end)
    
    # Parse the first key
    obj = {}
    while True:
        # Parse key
        if s[end] != '"':
            break
        key, end = scan_once(s, end)
        key = key.value
        
        # Skip whitespace after key
        while end < length and s[end] in _ws:
            end += 1
        
        # Expect colon
        if end >= length or s[end] != ':':
            raise JSONDecodeError("Expecting ':' delimiter", s, end)
        end += 1  # skip ':'
        
        # Skip whitespace after colon
        while end < length and s[end] in _ws:
            end += 1
        
        # Parse value
        value, end = scan_once(s, end)
        obj[key] = value
        
        # Skip whitespace after value
        while end < length and s[end] in _ws:
            end += 1
        
        # Check for comma or closing brace
        if end >= length:
            raise JSONDecodeError("Expecting ',' or '}'", s, end)
        
        if s[end] == '}':
            return obj, end + 1
        elif s[end] == ',':
            end += 1  # skip ','
            # Skip whitespace after comma
            while end < length and s[end] in _ws:
                end += 1
            # Check for trailing comma in strict mode
            if end >= length:
                raise JSONDecodeError("Expecting property name", s, end)
            if s[end] == '"':
                continue
            if strict:
                raise JSONDecodeError("Expecting property name", s, end)
            # In non-strict, try to continue
            break
        else:
            break
    
    # If we get here, we didn't find the closing brace properly
    raise JSONDecodeError("Expecting ',' or '}'", s, end)


def _make_scanner(
    context: typing.Any, content: str
) -> typing.Callable[[str, int], typing.Tuple[Token, int]]:
    parse_object = _TokenizingJSONObject
    parse_array = context.parse_array
    parse_string = context.parse_string
    match_number = NUMBER_RE.match
    strict = context.strict
    parse_float = context.parse_float
    parse_int = context.parse_int
    memo = context.memo

    def _scan_once(string: str, idx: int) -> typing.Tuple[Token, int]:
        try:
            nextchar = string[idx]
        except IndexError:
            raise StopIteration(idx) from None

        if nextchar == '"':
            value, end = parse_string(string, idx + 1, strict)
            return ScalarToken(value, idx, end - 1, content), end
        elif nextchar == "{":
            value, end = parse_object(
                (string, idx + 1), strict, _scan_once, memo, content
            )
            return DictToken(value, idx, end - 1, content), end
        elif nextchar == "[":
            value, end = parse_array((string, idx + 1), _scan_once)
            return ListToken(value, idx, end - 1, content), end
        elif nextchar == "n" and string[idx : idx + 4] == "null":
            value, end = None, idx + 4
            return ScalarToken(value, idx, end - 1, content), end
        elif nextchar == "t" and string[idx : idx + 4] == "true":
            value, end = True, idx + 4
            return ScalarToken(value, idx, end - 1, content), end
        elif nextchar == "f" and string[idx : idx + 5] == "false":
            value, end = False, idx + 5
            return ScalarToken(value, idx, end - 1, content), end

        m = match_number(string, idx)
        if m is not None:
            integer, frac, exp = m.groups()
            if frac or exp:
                res = parse_float(integer + (frac or "") + (exp or ""))
            else:
                res = parse_int(integer)
            value, end = res, m.end()
            return ScalarToken(value, idx, end - 1, content), end
        else:  # pragma: no cover
            raise StopIteration(idx)

    def scan_once(string: str, idx: int) -> typing.Tuple[Token, int]:
        try:
            return _scan_once(string, idx)
        finally:
            memo.clear()

    return scan_once


class _TokenizingDecoder(JSONDecoder):
    def __init__(self, *args: typing.Any, **kwargs: typing.Any) -> None:
        content = kwargs.pop("content")
        super().__init__(*args, **kwargs)
        self.scan_once = _make_scanner(self, content)


def tokenize_json(content: typing.Union[str, bytes]) -> Token:
    if isinstance(content, bytes):
        content = content.decode("utf-8", "ignore")

    if not content.strip():
        # Handle the empty string case explicitly for clear error messaging.
        position = Position(column_no=1, line_no=1, char_index=0)
        raise ParseError(text="No content.", code="no_content", position=position)

    decoder = _TokenizingDecoder(content=content)
    try:
        return decoder.decode(content)
    except JSONDecodeError as exc:
        # Handle cases that result in a JSON parse error.
        position = Position(column_no=exc.colno, line_no=exc.lineno, char_index=exc.pos)
        raise ParseError(text=exc.msg + ".", code="parse_error", position=position)


def validate_json(
    content: typing.Union[str, bytes],
    validator: typing.Union[Field, Schema],
) -> typing.Any:
    """
    Parse and validate a JSON string, returning positionally marked error
    messages on parse or validation failures.

    content - A JSON string or bytestring.
    validator - A Field instance or Schema class to validate against.

    Returns a two-tuple of (value, error_messages)
    """
    token = tokenize_json(content)
    return validate_with_positions(token=token, validator=validator)
