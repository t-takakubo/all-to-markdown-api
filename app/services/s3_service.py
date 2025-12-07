"""S3 service module

This module provides a service layer for interacting with AWS S3.
It handles file uploads and presigned URL generation.
"""

import logging
from typing import Optional
import boto3
from botocore.exceptions import ClientError, BotoCoreError
from app.config import Settings

# Configure logging
logger = logging.getLogger(__name__)


class S3ServiceError(Exception):
    """Custom exception for S3 service errors"""
    pass


class S3Service:
    """
    AWS S3 service wrapper for file operations

    This class provides methods to upload files and generate presigned URLs
    for accessing S3 objects.
    """

    def __init__(self, settings: Settings):
        """
        Initialize S3 service with settings

        Args:
            settings: Application settings containing AWS credentials and S3 config

        Raises:
            S3ServiceError: If S3 settings are not properly configured
        """
        if not settings.s3_enabled:
            raise S3ServiceError(
                "S3 service is not properly configured. "
                "Please check AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, and S3_BUCKET_NAME."
            )

        self.settings = settings
        self.bucket_name = settings.s3_bucket_name

        try:
            self.s3_client = boto3.client(
                "s3",
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.aws_region,
            )
            logger.info(f"S3 client initialized for bucket: {self.bucket_name}")
        except (ClientError, BotoCoreError) as e:
            logger.error(f"Failed to initialize S3 client: {str(e)}")
            raise S3ServiceError(f"Failed to initialize S3 client: {str(e)}")

    def upload_file(
        self,
        file_data: bytes,
        filename: str,
        prefix: str,
        content_type: Optional[str] = None,
    ) -> str:
        """
        Upload file to S3

        Args:
            file_data: The file content as bytes
            filename: The filename to use in S3
            prefix: The S3 prefix (folder path) where the file will be stored
            content_type: MIME type of the file (optional)

        Returns:
            The S3 object key of the uploaded file

        Raises:
            S3ServiceError: If upload fails

        Example:
            >>> service = S3Service(settings)
            >>> key = service.upload_file(
            ...     b"file content",
            ...     "document.pdf",
            ...     "uploads/original/",
            ...     "application/pdf"
            ... )
            >>> print(key)
            "uploads/original/document.pdf"
        """
        # Construct the full S3 object key
        object_key = f"{prefix}{filename}"

        try:
            # Prepare upload arguments
            put_args = {
                "Bucket": self.bucket_name,
                "Key": object_key,
                "Body": file_data,
            }

            # Add content type if provided
            if content_type:
                put_args["ContentType"] = content_type

            # Upload to S3
            self.s3_client.put_object(**put_args)

            logger.info(f"Successfully uploaded file to S3: {object_key}")
            return object_key

        except ClientError as e:
            error_msg = f"Failed to upload file to S3: {str(e)}"
            logger.error(error_msg)
            raise S3ServiceError(error_msg)
        except Exception as e:
            error_msg = f"Unexpected error during S3 upload: {str(e)}"
            logger.error(error_msg)
            raise S3ServiceError(error_msg)

    def generate_presigned_url(
        self, object_key: str, expiration: Optional[int] = None
    ) -> str:
        """
        Generate a presigned URL for accessing an S3 object

        Args:
            object_key: The S3 object key
            expiration: URL expiration time in seconds (default: from settings)

        Returns:
            Presigned URL string

        Raises:
            S3ServiceError: If URL generation fails

        Example:
            >>> service = S3Service(settings)
            >>> url = service.generate_presigned_url(
            ...     "uploads/original/document.pdf",
            ...     3600
            ... )
        """
        if expiration is None:
            expiration = self.settings.s3_presigned_url_expiration

        try:
            url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket_name, "Key": object_key},
                ExpiresIn=expiration,
            )

            logger.debug(f"Generated presigned URL for: {object_key}")
            return url

        except ClientError as e:
            error_msg = f"Failed to generate presigned URL: {str(e)}"
            logger.error(error_msg)
            raise S3ServiceError(error_msg)
        except Exception as e:
            error_msg = f"Unexpected error generating presigned URL: {str(e)}"
            logger.error(error_msg)
            raise S3ServiceError(error_msg)

    def upload_original_file(
        self, file_data: bytes, filename: str, content_type: Optional[str] = None
    ) -> str:
        """
        Upload an original file to the designated prefix

        Args:
            file_data: The file content as bytes
            filename: The filename to use in S3
            content_type: MIME type of the file (optional)

        Returns:
            The S3 object key of the uploaded file
        """
        return self.upload_file(
            file_data,
            filename,
            self.settings.s3_original_files_prefix,
            content_type,
        )

    def upload_markdown_file(self, markdown_content: str, filename: str) -> str:
        """
        Upload a markdown file to the designated prefix

        Args:
            markdown_content: The markdown content as string
            filename: The filename to use in S3

        Returns:
            The S3 object key of the uploaded file
        """
        # Convert string to bytes
        file_data = markdown_content.encode("utf-8")

        return self.upload_file(
            file_data, filename, self.settings.s3_markdown_files_prefix, "text/markdown"
        )

    def check_bucket_exists(self) -> bool:
        """
        Check if the configured S3 bucket exists and is accessible

        Returns:
            True if bucket exists and is accessible, False otherwise
        """
        try:
            self.s3_client.head_bucket(Bucket=self.bucket_name)
            logger.info(f"Bucket {self.bucket_name} exists and is accessible")
            return True
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            if error_code == "404":
                logger.error(f"Bucket {self.bucket_name} does not exist")
            elif error_code == "403":
                logger.error(f"Access denied to bucket {self.bucket_name}")
            else:
                logger.error(f"Error checking bucket: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error checking bucket: {str(e)}")
            return False
