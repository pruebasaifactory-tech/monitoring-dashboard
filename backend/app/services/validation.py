"""Validation utilities for business rules RN-01 and RN-02."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

_PHONE_PATTERN = re.compile(r"^(?:\+?51)?(\d{9})$")
_RULE_DESCRIPTION = "RN-02: solo se aceptan números nacionales de 9 dígitos."


@dataclass(frozen=True)
class PhoneValidationResult:
    """Encapsulates the outcome of validating a phone number."""

    value: Optional[str]
    normalized: Optional[str]
    is_valid: bool
    error: Optional[str] = None

    @property
    def cleaned_or_original(self) -> Optional[str]:
        """Returns the normalized digits when available, otherwise the original value."""

        return self.normalized or self.value

    def raise_if_invalid(self) -> None:
        """Helper that raises a ValueError when the number is invalid."""

        if not self.is_valid:
            raise ValueError(self.error or _RULE_DESCRIPTION)


def normalize_phone(raw: Optional[str]) -> Optional[str]:
    """Removes separators and keeps only digits for comparison."""

    if raw is None:
        return None
    digits = re.sub(r"\D", "", raw)
    return digits or None


def is_valid_national_phone(phone: Optional[str]) -> bool:
    """Checks RN-02: phone must be a 9 digit national number (Peru standard)."""

    if not phone:
        return False
    match = _PHONE_PATTERN.match(phone)
    return bool(match)


def validate_phone(value: Optional[str]) -> PhoneValidationResult:
    """Validates optional phone according to RN-01 and RN-02."""

    if value is None:
        return PhoneValidationResult(value=None, normalized=None, is_valid=True)

    digits = normalize_phone(value)
    if digits is None:
        return PhoneValidationResult(value=value, normalized=None, is_valid=False, error="El número es inválido")

    match = _PHONE_PATTERN.match(digits)
    if not match:
        return PhoneValidationResult(
            value=value,
            normalized=digits,
            is_valid=False,
            error="El teléfono debe tener 9 dígitos nacionales",
        )

    normalized = match.group(1)
    return PhoneValidationResult(value=value, normalized=normalized, is_valid=True)


def assert_valid_phone(value: Optional[str]) -> Optional[str]:
    """Validates a phone and returns the normalized digits or None when not provided."""

    result = validate_phone(value)
    result.raise_if_invalid()
    return result.normalized


def describe_phone_rules() -> str:
    """Returns a human-readable explanation of RN-02 for documentation/logging."""

    return _RULE_DESCRIPTION


def format_phone_for_storage(value: Optional[str]) -> Optional[str]:
    """Utility used by services to decide how a phone number should be stored."""

    if value is None:
        return None
    normalized = assert_valid_phone(value)
    return normalized


def mask_phone(value: Optional[str]) -> Optional[str]:
    """Masks a validated number for logs, keeping the last 3 digits."""

    if value is None:
        return None
    normalized = normalize_phone(value)
    if not normalized:
        return value
    visible = normalized[-3:]
    return f"******{visible}"


def guard_phone(value: Optional[str]) -> Optional[str]:
    """Validates and returns the normalized phone, raising descriptive errors."""

    result = validate_phone(value)
    result.raise_if_invalid()
    return result.normalized


__all__ = [
    "PhoneValidationResult",
    "validate_phone",
    "normalize_phone",
    "is_valid_national_phone",
    "assert_valid_phone",
    "format_phone_for_storage",
    "describe_phone_rules",
    "mask_phone",
    "guard_phone",
]
