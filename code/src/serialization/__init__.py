"""
Serialization package - exports all format handlers and the registry interface.
"""

from src.serialization.base import BaseSerializer
from src.serialization.gzip_json import GzipJSONSerializer
from src.serialization.json_serializer import JSONSerializer
from src.serialization.messagepack_gzip import MessagePackGzipSerializer
from src.serialization.messagepack_serializer import MessagePackSerializer
from src.serialization.orjson_serializer import HAS_ORJSON, OrjsonSerializer
from src.serialization.registry import (
    SerializerRegistry,
    get_serializer,
    list_serializers,
)
from src.serialization.zstd_json import HAS_ZSTD, ZstdJSONSerializer

__all__ = [
    "HAS_ORJSON",
    "HAS_ZSTD",
    "BaseSerializer",
    "GzipJSONSerializer",
    "JSONSerializer",
    "MessagePackGzipSerializer",
    "MessagePackSerializer",
    "OrjsonSerializer",
    "SerializerRegistry",
    "ZstdJSONSerializer",
    "get_serializer",
    "list_serializers",
]
