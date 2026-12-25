import datetime

import pytest

from pydantic_extra_types import epoch


@pytest.mark.parametrize('type_,cls_', [(int, epoch.Integer), (float, epoch.Number)], ids=['integer', 'number'])
def test_type(type_, cls_):
    from pydantic import BaseModel

    class A(BaseModel):
        epoch: cls_

    now = datetime.datetime.now(tz=datetime.timezone.utc)
    ts = type_(now.timestamp())
    a = A.model_validate({'epoch': ts})
    v = a.model_dump()
    assert v['epoch'] == ts

    b = A.model_construct(epoch=now)

    v = b.model_dump()
    assert v['epoch'] == ts

    c = A.model_validate({'epoch': ts})
    v = c.model_dump()
    assert v['epoch'] == ts


@pytest.mark.parametrize('cls_', [(epoch.Integer), (epoch.Number)], ids=['integer', 'number'])
def test_schema(cls_):
    from pydantic import BaseModel

    class A(BaseModel):
        dt: cls_

    v = A.model_json_schema()
    assert (dt := v['properties']['dt'])['type'] == cls_.TYPE and dt['format'] == 'date-time'


@pytest.mark.parametrize('cls_', [epoch.Integer, epoch.Number], ids=['integer', 'number'])
def test_out_of_range_raises_validation_error(cls_):
    # A too-large timestamp (e.g. a JS millisecond epoch accidentally fed to a seconds
    # field) overflows past datetime.max. It must surface as a ValidationError, not a raw
    # OverflowError that escapes validate_python.
    from pydantic import TypeAdapter, ValidationError

    ta = TypeAdapter(cls_)
    with pytest.raises(ValidationError):
        ta.validate_python(1_721_000_000_000)


@pytest.mark.parametrize(
    'value', [10**400, -(10**400), '1' + '0' * 400], ids=['positive', 'negative', 'numeric-string']
)
def test_integer_too_large_for_float_raises_validation_error(value):
    # math.isfinite() cannot convert an int this large to a float and raises
    # OverflowError, which must not escape validate_python.
    from pydantic import TypeAdapter, ValidationError

    ta = TypeAdapter(epoch.Integer)
    with pytest.raises(ValidationError, match='timestamp is out of the supported datetime range'):
        ta.validate_python(value)


@pytest.mark.parametrize('value', [float('nan'), float('inf'), float('-inf')])
def test_non_finite_raises_validation_error(value):
    from pydantic import TypeAdapter, ValidationError

    ta = TypeAdapter(epoch.Number)
    with pytest.raises(ValidationError, match='timestamp must be a finite number'):
        ta.validate_python(value)


@pytest.mark.parametrize('cls_', [epoch.Integer, epoch.Number], ids=['integer', 'number'])
@pytest.mark.parametrize('value', [True, False], ids=['true', 'false'])
def test_bool_raises_validation_error(cls_, value):
    # bool is a subclass of int, so True and False used to be taken as the
    # timestamps 1 and 0 instead of being rejected.
    from pydantic import TypeAdapter, ValidationError

    ta = TypeAdapter(cls_)
    with pytest.raises(ValidationError):
        ta.validate_python(value)
    with pytest.raises(ValidationError):
        ta.validate_json('true' if value else 'false')
