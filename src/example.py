"""
Example module for testing Claude-Codex review integration.
Fixed version after Codex review - Round 5 (Final).
"""

import os
import stat
import sqlite3
import sys
from decimal import Decimal, ROUND_HALF_UP, DecimalException, localcontext
from pathlib import Path
from typing import Final

# Define allowed directory for file operations
ALLOWED_FILE_DIR: Final[Path] = Path(__file__).parent / "data"
DATABASE_PATH: Final[Path] = Path(__file__).parent / "users.db"

# Validation limits
MAX_PRICE: Final[Decimal] = Decimal("999999999.99")
MAX_USER_ID_LENGTH: Final[int] = 64


class FileAccessError(Exception):
    """Raised when file access is denied or invalid."""
    pass


class ValidationError(Exception):
    """Raised when input validation fails."""
    pass


def get_user(user_id: str) -> dict | None:
    """Fetch user from database using parameterized query."""
    if not isinstance(user_id, str) or len(user_id) > MAX_USER_ID_LENGTH:
        raise ValidationError(f"user_id must be a string of max {MAX_USER_ID_LENGTH} chars")

    with sqlite3.connect(DATABASE_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM users WHERE id = ?", (user_id,))
        result = cursor.fetchone()

    if result:
        return {"id": result[0], "name": result[1]}
    return None


def process_file(filename: str, max_size_bytes: int = 10_000_000) -> str:
    """Read and process file with path validation and size limits."""
    # Validate max_size_bytes (reject bool since bool is subclass of int)
    if type(max_size_bytes) is not int or max_size_bytes < 0:
        raise ValidationError("max_size_bytes must be a non-negative integer")

    if not filename or not isinstance(filename, str):
        raise ValidationError("filename must be a non-empty string")

    # Resolve paths for comparison
    allowed_dir = ALLOWED_FILE_DIR.resolve()
    file_path = (allowed_dir / filename).resolve()

    # Use is_relative_to for proper path boundary checking
    if not file_path.is_relative_to(allowed_dir):
        raise FileAccessError("Access denied: path traversal detected")

    # Platform-specific symlink-safe file opening
    try:
        if sys.platform != "win32":
            # Unix: Use O_NOFOLLOW to reject symlinks atomically
            fd = os.open(file_path, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                # Validate opened file descriptor
                fd_stat = os.fstat(fd)
                if not stat.S_ISREG(fd_stat.st_mode):
                    raise FileAccessError("Access denied: not a regular file")

                # Read bounded bytes
                raw_content = os.read(fd, max_size_bytes + 1)
            finally:
                os.close(fd)
        else:
            # Windows: Check for reparse point (symlink) before opening
            file_stat = file_path.lstat()
            if stat.S_ISLNK(file_stat.st_mode):
                raise FileAccessError("Access denied: symlinks not allowed")
            if not stat.S_ISREG(file_stat.st_mode):
                raise FileAccessError("Access denied: not a regular file")

            with open(file_path, "rb") as f:
                raw_content = f.read(max_size_bytes + 1)

    except OSError as e:
        if hasattr(e, 'errno') and e.errno == 40:  # ELOOP - too many symlinks
            raise FileAccessError("Access denied: symlinks not allowed") from None
        raise FileAccessError("File not accessible") from None

    # Validate size
    if len(raw_content) > max_size_bytes:
        raise ValidationError(f"File exceeds maximum size of {max_size_bytes} bytes")

    # Decode with error handling
    try:
        content = raw_content.decode("utf-8")
    except UnicodeDecodeError:
        raise ValidationError("File must be valid UTF-8") from None

    return content.upper()


def calculate_discount(price: Decimal, discount_percent: int) -> Decimal:
    """Calculate discounted price with input validation and precise arithmetic."""
    # Type checks (reject bool since bool is subclass of int)
    if not isinstance(price, Decimal):
        raise ValidationError("price must be a Decimal")
    if type(discount_percent) is not int:
        raise ValidationError("discount_percent must be an integer")

    # Value validation
    if not price.is_finite():
        raise ValidationError("Price must be a finite number")
    if price < 0:
        raise ValidationError("Price cannot be negative")
    if price > MAX_PRICE:
        raise ValidationError(f"Price exceeds maximum of {MAX_PRICE}")
    if not 0 <= discount_percent <= 100:
        raise ValidationError("Discount must be between 0 and 100")

    # Safe arithmetic with controlled decimal context
    try:
        with localcontext() as ctx:
            ctx.prec = 28  # Standard precision
            ctx.traps[DecimalException] = True
            discount = price * Decimal(discount_percent) / Decimal(100)
            return (price - discount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except DecimalException:
        raise ValidationError("Arithmetic error during calculation") from None


if __name__ == "__main__":
    print(get_user("123"))
    print(calculate_discount(Decimal("100.00"), 20))
