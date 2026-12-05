"""
Serialization package - exports all format handlers and the registry interface.
"""

from src.serialization.base import BaseSerializer
from src.serialization.json_serializer import JSONSerializer
from src.serialization.gzip_json import GzipJSONSerializer
from src.serialization.messagepack_serializer import MessagePackSerializer
from src.serialization.messagepack_gzip import MessagePackGzipSerializer
from src.serialization.orjson_serializer import OrjsonSerializer, HAS_ORJSON
from src.serialization.zstd_json import ZstdJSONSerializer, HAS_ZSTD
from src.serialization.registry import (
    SerializerRegistry,
    get_serializer,
    list_serializers,
)

__all__ = [
    "BaseSerializer",
    "JSONSerializer",
    "GzipJSONSerializer",
    "MessagePackSerializer",
    "MessagePackGzipSerializer",
    "OrjsonSerializer",
    "ZstdJSONSerializer",
    "HAS_ORJSON",
    "HAS_ZSTD",
    "SerializerRegistry",
    "get_serializer",
    "list_serializers",
]
