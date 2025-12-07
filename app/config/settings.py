"""Application settings module

This module manages application configuration using environment variables.
Settings are loaded from .env file and validated at startup.
"""

import os
from functools import lru_cache
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings:
    """Application settings loaded from environment variables"""

    def __init__(self):
        # AWS Configuration
        self.aws_access_key_id: Optional[str] = os.getenv("AWS_ACCESS_KEY_ID")
        self.aws_secret_access_key: Optional[str] = os.getenv("AWS_SECRET_ACCESS_KEY")
        self.aws_region: str = os.getenv("AWS_REGION", "ap-northeast-1")

        # S3 Configuration
        self.s3_bucket_name: Optional[str] = os.getenv("S3_BUCKET_NAME")
        self.s3_original_files_prefix: str = os.getenv(
            "S3_ORIGINAL_FILES_PREFIX", "uploads/original/"
        )
        self.s3_markdown_files_prefix: str = os.getenv(
            "S3_MARKDOWN_FILES_PREFIX", "uploads/markdown/"
        )
        self.s3_presigned_url_expiration: int = int(
            os.getenv("S3_PRESIGNED_URL_EXPIRATION", "3600")
        )

    def validate_s3_settings(self) -> bool:
        """
        Validate that required S3 settings are present

        Returns:
            True if all required settings are present, False otherwise
        """
        required_settings = [
            self.aws_access_key_id,
            self.aws_secret_access_key,
            self.s3_bucket_name,
        ]
        return all(setting is not None and setting != "" for setting in required_settings)

    @property
    def s3_enabled(self) -> bool:
        """Check if S3 storage is properly configured"""
        return self.validate_s3_settings()


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance

    Returns:
        Settings: Application settings singleton
    """
    return Settings()
