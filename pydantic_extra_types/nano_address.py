"""The `pydantic_extra_types.nano_address` module provides the
[`NanoAddress`][pydantic_extra_types.nano_address.NanoAddress] data type.
"""

from __future__ import annotations

import hashlib
from typing import Any, ClassVar

from pydantic import GetCoreSchemaHandler
from pydantic_core import PydanticCustomError, core_schema

_ALPHABET = '13456789abcdefghijkmnopqrstuwxyz'
_INDEX = {char: index for index, char in enumerate(_ALPHABET)}
_PREFIXES = ('nano_', 'xrb_')
_BODY_LENGTH = 60


def _decode(chars: str) -> int:
    value = 0
    for char in chars:
        value = (value << 5) | _INDEX[char]
    return value


class NanoAddress(str):
    """The `NanoAddress` data type is the account address of the Nano (XNO) cryptocurrency.

    An address is the prefix `nano_` (or the legacy `xrb_`) followed by 60 characters of Nano's
    base32 alphabet: 52 characters encode the 256-bit public key, the last 8 a 40-bit checksum
    (Blake2b with a 5-byte digest of the public key, in reverse byte order). The checksum is
    verified, so a mistyped address is rejected.

    ```py
    from pydantic import BaseModel

    from pydantic_extra_types.nano_address import NanoAddress


    class Invoice(BaseModel):
        pay_to: NanoAddress


    invoice = Invoice(pay_to='nano_3t6k35gi95xu6tergt6p69ck76ogmitsa8mnijtpxm9fkcm736xtoncuohr3')
    print(invoice.pay_to.public_key)
    # > e89208dd038fbb269987689621d52292ae9c35941a7484756ecced92a65093ba
    ```
    """

    strip_whitespace: ClassVar[bool] = True
    min_length: ClassVar[int] = len('xrb_') + _BODY_LENGTH
    max_length: ClassVar[int] = len('nano_') + _BODY_LENGTH

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: GetCoreSchemaHandler
    ) -> core_schema.AfterValidatorFunctionSchema:
        return core_schema.with_info_after_validator_function(
            cls._validate,
            core_schema.str_schema(
                min_length=cls.min_length,
                max_length=cls.max_length,
                strip_whitespace=cls.strip_whitespace,
            ),
        )

    @classmethod
    def _validate(cls, __input_value: str, /, _: core_schema.ValidationInfo) -> NanoAddress:
        return cls(cls.validate_nano_address(__input_value))

    @staticmethod
    def validate_nano_address(value: str) -> str:
        """Check the prefix, alphabet and checksum of a Nano address.

        Args:
            value: The address to validate.

        Returns:
            The address, unchanged.

        Raises:
            PydanticCustomError: If the address is not a valid Nano address.
        """
        prefix = next((p for p in _PREFIXES if value.startswith(p)), None)
        if prefix is None:
            raise PydanticCustomError('nano_address_prefix', 'Nano address must start with nano_ or xrb_')
        body = value[len(prefix) :]
        if len(body) != _BODY_LENGTH or any(char not in _INDEX for char in body):
            raise PydanticCustomError(
                'nano_address_format',
                'Nano address must have 60 characters from the alphabet {alphabet} after the prefix',
                {'alphabet': _ALPHABET},
            )
        if body[0] not in '13':
            raise PydanticCustomError('nano_address_format', 'Nano address encodes more than 256 bits')
        public_key = _decode(body[:52]).to_bytes(32, 'big')
        checksum = _decode(body[52:]).to_bytes(5, 'big')
        if hashlib.blake2b(public_key, digest_size=5).digest()[::-1] != checksum:
            raise PydanticCustomError('nano_address_checksum', 'Nano address checksum is incorrect')
        return value

    @property
    def public_key(self) -> str:
        """The account's 32-byte public key, as lowercase hex."""
        body = self[len('nano_') :] if self.startswith('nano_') else self[len('xrb_') :]
        return _decode(body[:52]).to_bytes(32, 'big').hex()
