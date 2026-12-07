"""
Optional fast JSON serializer using orjson.
"""

from typing import Any, Dict, Union
from src.serialization.base import BaseSerializer

try:
    import orjson as _orjson
    HAS_ORJSON = True
except ImportError:
    _orjson = None
    HAS_ORJSON = False


class OrjsonSerializer(BaseSerializer):
    """
    Fast C/Rust-backed JSON serializer via orjson.
    """

    def __init__(self):
        if not HAS_ORJSON:
            raise ImportError("orjson is not installed")

    @property
    def name(self) -> str:
        return "json_orjson"

    def serialize(self, data: Union[Dict[str, Any], list]) -> bytes:
        if data is None:
            raise ValueError("Cannot serialize None")
        if _orjson is None:
            raise ImportError("orjson is not installed")
        return _orjson.dumps(data)

    def deserialize(self, payload: bytes) -> Union[Dict[str, Any], list]:
        if not payload:
            raise ValueError("Cannot deserialize empty payload")
        if _orjson is None:
            raise ImportError("orjson is not installed")
        return _orjson.loads(payload)
