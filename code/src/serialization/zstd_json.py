"""
Optional Zstandard-compressed JSON serializer (Python 3.14 stdlib compression.zstd or zstandard).
"""

import json
from typing import Any

from src.serialization.base import BaseSerializer

_zstd_mode: str | None = None
_zstd_mod: Any = None
try:
    from compression import zstd as _stdlib_zstd
    _zstd_mode = "stdlib"
    _zstd_mod = _stdlib_zstd
except ImportError:
    try:
        import zstandard as _third_zstd  # type: ignore[import-not-found]
        _zstd_mode = "zstandard"
        _zstd_mod = _third_zstd
    except ImportError:
        pass

HAS_ZSTD = _zstd_mode is not None


def zstd_compress(raw: bytes, level: int = 3) -> bytes:
    """Compress bytes with Zstandard via stdlib compression.zstd or zstandard fallback."""
    if not HAS_ZSTD or _zstd_mod is None:
        raise ImportError("Neither compression.zstd nor zstandard is available")
    if _zstd_mode == "stdlib":
        return bytes(_zstd_mod.compress(raw, level=level))
    return bytes(_zstd_mod.ZstdCompressor(level=level).compress(raw))


def zstd_decompress(payload: bytes) -> bytes:
    """Decompress Zstandard bytes via stdlib compression.zstd or zstandard fallback."""
    if not HAS_ZSTD or _zstd_mod is None:
        raise ImportError("Neither compression.zstd nor zstandard is available")
    if _zstd_mode == "stdlib":
        return bytes(_zstd_mod.decompress(payload))
    return bytes(_zstd_mod.ZstdDecompressor().decompress(payload))


class ZstdJSONSerializer(BaseSerializer):
    """
    Zstandard-compressed UTF-8 JSON serializer (default level 3).
    """

    def __init__(self, level: int = 3):
        if not HAS_ZSTD:
            raise ImportError("Neither compression.zstd nor zstandard is available")
        self.level = level

    @property
    def name(self) -> str:
        return "json_zstd"

    def serialize(self, data: dict[str, Any] | list[Any]) -> bytes:
        if data is None:
            raise ValueError("Cannot serialize None")
        raw = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        return zstd_compress(raw, level=self.level)

    def deserialize(self, payload: bytes) -> dict[str, Any] | list[Any]:
        if not payload:
            raise ValueError("Cannot deserialize empty payload")
        decomp = zstd_decompress(payload)
        return json.loads(decomp.decode("utf-8"))  # type: ignore[no-any-return]
