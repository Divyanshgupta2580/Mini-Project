"""Core compression, decompression, and analytics package for CompressLab."""

from core.compressor import compress_bytes, CompressionResult
from core.decompressor import decompress_bytes, DecompressionResult
from core.container import (
    MAGIC,
    FORMAT_VERSION,
    DEFAULT_MAX_DECOMPRESSED_SIZE,
    MAX_HEADER_BYTES,
    sanitize_filename,
)
from core.errors import (
    CompressLabError,
    ContainerFormatError,
    IntegrityError,
    SizeLimitError,
)

__all__ = [
    "CompressLabError",
    "ContainerFormatError",
    "IntegrityError",
    "SizeLimitError",
    "compress_bytes",
    "CompressionResult",
    "decompress_bytes",
    "DecompressionResult",
    "MAGIC",
    "FORMAT_VERSION",
    "DEFAULT_MAX_DECOMPRESSED_SIZE",
    "MAX_HEADER_BYTES",
    "sanitize_filename",
]
