"""Domain exceptions for CompressLab."""


class CompressLabError(Exception):
    """Base exception for all CompressLab domain errors."""


class ContainerFormatError(CompressLabError):
    """Raised when a .clab container is malformed, truncated, or unsupported."""


class IntegrityError(CompressLabError):
    """Raised when decompressed data fails length, frequency, or SHA-256 verification."""


class SizeLimitError(CompressLabError):
    """Raised when input or declared output exceeds configured safety limits."""
