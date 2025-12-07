"""File utilities module

This module provides utility functions for file name generation
and manipulation with unique identifiers and timestamps.
"""

import os
import uuid
from datetime import datetime
from typing import Tuple


def generate_unique_filename(original_filename: str) -> Tuple[str, str]:
    """
    Generate a unique filename with timestamp and UUID

    This function creates a unique filename by combining:
    - Timestamp (YYYYMMDD_HHMMSS)
    - UUID (version 4)
    - Original filename

    Args:
        original_filename: The original filename with extension

    Returns:
        Tuple containing:
            - new_filename: The generated unique filename
            - file_uuid: The UUID string used in the filename

    Example:
        >>> generate_unique_filename("document.pdf")
        ("20251207_143025_a1b2c3d4-e5f6-7890-abcd-ef1234567890_document.pdf",
         "a1b2c3d4-e5f6-7890-abcd-ef1234567890")
    """
    # Generate UUID for unique identification
    file_uuid = str(uuid.uuid4())

    # Generate timestamp in format: YYYYMMDD_HHMMSS
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Split filename and extension
    name, ext = os.path.splitext(original_filename)

    # Sanitize filename to prevent path traversal
    name = name.replace("/", "_").replace("\\", "_")

    # Construct new filename: {timestamp}_{uuid}_{original_name}{ext}
    new_filename = f"{timestamp}_{file_uuid}_{name}{ext}"

    return new_filename, file_uuid


def generate_markdown_filename(original_filename: str, file_uuid: str) -> str:
    """
    Generate a markdown filename based on the original file

    This function creates a markdown filename (.md extension) using:
    - Timestamp (YYYYMMDD_HHMMSS)
    - UUID from the original file
    - Original filename without extension

    Args:
        original_filename: The original filename
        file_uuid: The UUID used for the original file

    Returns:
        The generated markdown filename with .md extension

    Example:
        >>> generate_markdown_filename(
        ...     "document.pdf",
        ...     "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
        ... )
        "20251207_143025_a1b2c3d4-e5f6-7890-abcd-ef1234567890_document.md"
    """
    # Generate timestamp in format: YYYYMMDD_HHMMSS
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Extract filename without extension
    name = os.path.splitext(original_filename)[0]

    # Sanitize filename to prevent path traversal
    name = name.replace("/", "_").replace("\\", "_")

    # Construct markdown filename: {timestamp}_{uuid}_{name}.md
    markdown_filename = f"{timestamp}_{file_uuid}_{name}.md"

    return markdown_filename


def get_content_type(filename: str) -> str:
    """
    Determine content type based on file extension

    Args:
        filename: The filename to check

    Returns:
        MIME type string for the file

    Example:
        >>> get_content_type("document.pdf")
        "application/pdf"
        >>> get_content_type("converted.md")
        "text/markdown"
    """
    ext = os.path.splitext(filename)[1].lower()

    content_types = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".md": "text/markdown",
        ".txt": "text/plain",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
    }

    return content_types.get(ext, "application/octet-stream")
