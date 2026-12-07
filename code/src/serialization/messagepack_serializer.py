"""
MessagePack binary serialization format implementation.
"""

from typing import Any

import msgpack

from src.serialization.base import BaseSerializer


class MessagePackSerializer(BaseSerializer):
    """
    MessagePack binary format serializer.
    Converts application objects to compact MessagePack binary representation.
    """

    @property
    def name(self) -> str:
        return "messagepack"

    def serialize(self, data: dict[str, Any] | list) -> bytes:
        """
        Serialize python dict or list into MessagePack binary bytes.
        """
        if data is None:
            raise ValueError("Cannot serialize None")
        packed = msgpack.packb(data, use_bin_type=True)
        if not isinstance(packed, bytes):
            raise TypeError("MessagePack serialization did not return bytes")
        return packed

    def deserialize(self, payload: bytes) -> dict[str, Any] | list:
        """
        Deserialize MessagePack binary bytes into python object.
        """
        if not payload:
            raise ValueError("Cannot deserialize empty payload")
        try:
            return msgpack.unpackb(payload, raw=False)
        except Exception as e:
            raise ValueError(f"Failed to deserialize MessagePack payload: {e!s}") from e
