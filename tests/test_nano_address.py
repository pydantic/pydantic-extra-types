from typing import Any

import pytest
from pydantic import BaseModel, ValidationError

from pydantic_extra_types.nano_address import NanoAddress

GENESIS = 'nano_3t6k35gi95xu6tergt6p69ck76ogmitsa8mnijtpxm9fkcm736xtoncuohr3'
GENESIS_KEY = 'e89208dd038fbb269987689621d52292ae9c35941a7484756ecced92a65093ba'
BURN = 'nano_1111111111111111111111111111111111111111111111111111hifc8npp'


class Model(BaseModel):
    address: NanoAddress


@pytest.mark.parametrize(
    'address, public_key',
    [
        (GENESIS, GENESIS_KEY),
        ('xrb_' + GENESIS[len('nano_') :], GENESIS_KEY),
        (BURN, '00' * 32),
    ],
)
def test_valid_nano_address(address: str, public_key: str) -> None:
    model = Model(address=address)
    assert model.address == address
    assert isinstance(model.address, NanoAddress)
    assert model.address.public_key == public_key


def test_surrounding_whitespace_is_stripped() -> None:
    assert Model(address=f'  {GENESIS}\n').address == GENESIS


@pytest.mark.parametrize('address', [None, 12, object()])
def test_not_a_string(address: Any) -> None:
    with pytest.raises(ValidationError, match='Input should be a valid string'):
        Model(address=address)


@pytest.mark.parametrize('address', ['', 'nano_', GENESIS + 'x'])
def test_wrong_length(address: str) -> None:
    with pytest.raises(ValidationError):
        Model(address=address)


def test_wrong_prefix() -> None:
    with pytest.raises(ValidationError, match='must start with nano_ or xrb_'):
        Model(address='ban_' + GENESIS[len('nano_') :] + 'x')


@pytest.mark.parametrize(
    'address',
    [
        GENESIS[:-1] + '0',  # '0' is not in Nano's alphabet
        GENESIS[:-1] + '2',  # nor is '2'
        'nano_' + GENESIS[len('nano_') :].upper(),
        'xrb_' + GENESIS[len('nano_') :] + 'x',  # 61 characters after the prefix
    ],
)
def test_wrong_alphabet_or_body_length(address: str) -> None:
    with pytest.raises(ValidationError, match='60 characters'):
        Model(address=address)


def test_more_than_256_bits() -> None:
    with pytest.raises(ValidationError, match='more than 256 bits'):
        Model(address='nano_4' + GENESIS[len('nano_') + 1 :])


@pytest.mark.parametrize(
    'address',
    [
        GENESIS[:-1] + '4',  # last checksum character changed
        GENESIS[:10] + ('1' if GENESIS[10] != '1' else '3') + GENESIS[11:],  # one key character changed
    ],
)
def test_wrong_checksum(address: str) -> None:
    with pytest.raises(ValidationError, match='checksum is incorrect'):
        Model(address=address)


def test_json_schema() -> None:
    assert Model.model_json_schema()['properties']['address'] == {
        'maxLength': 65,
        'minLength': 64,
        'title': 'Address',
        'type': 'string',
    }
