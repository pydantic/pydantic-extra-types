from __future__ import annotations

import datetime
import math
from collections.abc import Callable
from typing import Any

import pydantic_core.core_schema
from pydantic import GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema, PydanticCustomError, core_schema

EPOCH = datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc)


class _Base(datetime.datetime):
    TYPE: str = ''
    SCHEMA: pydantic_core.core_schema.CoreSchema

    @classmethod
    def __get_pydantic_json_schema__(
        cls, core_schema: core_schema.CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        field_schema: dict[str, Any] = {}
        field_schema.update(type=cls.TYPE, format='date-time')
        return field_schema

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: Callable[[Any], CoreSchema]
    ) -> core_schema.CoreSchema:
        return core_schema.with_info_wrap_validator_function(
            cls._validate,
            cls.SCHEMA,
            serialization=core_schema.wrap_serializer_function_ser_schema(cls._f, return_schema=cls.SCHEMA),
        )

    @classmethod
    def _validate(
        cls, __input_value: Any, /, handler: core_schema.ValidatorFunctionWrapHandler, _: Any
    ) -> datetime.datetime:
        # bool is a subclass of int, so True/False would otherwise be coerced to 1/0
        # before an after validator gets to see them.
        if isinstance(__input_value, bool):
            raise PydanticCustomError('bool_type', 'Input should be a valid {expected}', {'expected': cls.TYPE})
        return cls._convert(handler(__input_value))

    @classmethod
    def _convert(cls, __input_value: Any, /) -> datetime.datetime:
        try:
            # math.isfinite() itself raises OverflowError for an int too large to
            # convert to a float, so it has to run inside the try block too.
            finite = math.isfinite(__input_value)
        except OverflowError as e:
            raise ValueError('timestamp is out of the supported datetime range') from e
        if not finite:
            raise ValueError('timestamp must be a finite number')
        try:
            return EPOCH + datetime.timedelta(seconds=__input_value)
        except (OverflowError, OSError) as e:
            # A too-large timestamp (e.g. a JS millisecond epoch fed to a seconds field)
            # overflows past datetime.max and raises OverflowError, which is not a
            # ValueError subclass and so escapes as a raw exception instead of a
            # pydantic ValidationError. Convert it so callers can handle it normally.
            raise ValueError('timestamp is out of the supported datetime range') from e

    @classmethod
    def _f(cls, value: Any, serializer: Callable[[Any], Any]) -> Any:  # pragma: no cover
        raise NotImplementedError(cls)


class Number(_Base):
    """epoch.Number parses unix timestamp as float and converts it to datetime.

    ```py
    from pydantic import BaseModel

    from pydantic_extra_types import epoch


    class LogEntry(BaseModel):
        timestamp: epoch.Number


    logentry = LogEntry(timestamp=1.1)
    print(logentry)
    # > timestamp=datetime.datetime(1970, 1, 1, 0, 0, 1, 100000, tzinfo=datetime.timezone.utc)
    ```
    """

    TYPE = 'number'
    SCHEMA = core_schema.float_schema()

    @classmethod
    def _f(cls, value: Any, serializer: Callable[[float], float]) -> float:
        ts = value.timestamp()
        return serializer(ts)


class Integer(_Base):
    """epoch.Integer parses unix timestamp as integer and converts it to datetime.

    ```
    ```py
    from pydantic import BaseModel

    from pydantic_extra_types import epoch

    class LogEntry(BaseModel):
        timestamp: epoch.Integer

    logentry = LogEntry(timestamp=1)
    print(logentry)
    #> timestamp=datetime.datetime(1970, 1, 1, 0, 0, 1, tzinfo=datetime.timezone.utc)
    ```
    """

    TYPE = 'integer'
    SCHEMA = core_schema.int_schema()

    @classmethod
    def _f(cls, value: Any, serializer: Callable[[int], int]) -> int:
        ts = value.timestamp()
        return serializer(int(ts))
