"""
MessagePack + GZIP compressed serialization format implementation.
"""

import gzip
from typing import Any, Dict, Union
import msgpack
from src.serialization.base import BaseSerializer


class MessagePackGzipSerializer(BaseSerializer):
    """
    Compressed MessagePack serializer (MessagePack + GZIP level 6).
    """

    def __init__(self, compresslevel: int = 6):
        if not (1 <= compresslevel <= 9):
            raise ValueError("Compresslevel must be between 1 and 9")
        self.compresslevel = compresslevel

    @property
    def name(self) -> str:
        return "messagepack_gzip"

    def serialize(self, data: Union[Dict[str, Any], list]) -> bytes:
        if data is None:
            raise ValueError("Cannot serialize None")
        packed = msgpack.packb(data, use_bin_type=True)
        if not isinstance(packed, bytes):
            raise ValueError("MessagePack serialization did not return bytes")
        return gzip.compress(packed, compresslevel=self.compresslevel)

    def deserialize(self, payload: bytes) -> Union[Dict[str, Any], list]:
        if not payload:
            raise ValueError("Cannot deserialize empty payload")
        try:
            decompressed = gzip.decompress(payload)
        except Exception as e:
            raise ValueError(f"Failed to decompress MessagePack+GZIP payload: {str(e)}") from e
        try:
            return msgpack.unpackb(decompressed, raw=False)
        except Exception as e:
            raise ValueError(f"Failed to deserialize MessagePack payload: {str(e)}") from e
