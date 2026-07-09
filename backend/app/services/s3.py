import os
import logging
import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

class S3BackupService:
    def __init__(self):
        # Retrieve configuration from environment variables
        self.bucket_name = os.getenv("AWS_S3_BUCKET")
        self.access_key = os.getenv("AWS_ACCESS_KEY_ID")
        self.secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
        self.region = os.getenv("AWS_REGION", "us-east-1")
        
        # Check if S3 integration is configured
        self.is_configured = bool(self.bucket_name and self.access_key and self.secret_key)
        self.s3_client = None

        if self.is_configured:
            try:
                self.s3_client = boto3.client(
                    "s3",
                    aws_access_key_id=self.access_key,
                    aws_secret_access_key=self.secret_key,
                    region_name=self.region
                )
                logger.info(f"AWS S3 client initialized for bucket: {self.bucket_name}")
            except Exception as e:
                logger.error(f"Failed to initialize AWS S3 client: {str(e)}")
                self.is_configured = False

    def upload_log_file(self, local_file_path: str, s3_file_key: str) -> bool:
        """Uploads a local log file to the configured S3 bucket."""
        if not self.is_configured or not self.s3_client:
            # S3 is not active or configured; bypass quietly
            return False

        if not os.path.exists(local_file_path):
            logger.warning(f"Local file {local_file_path} not found for S3 backup.")
            return False

        try:
            self.s3_client.upload_file(local_file_path, self.bucket_name, s3_file_key)
            logger.info(f"Successfully backed up {local_file_path} to S3 bucket {self.bucket_name} as {s3_file_key}")
            return True
        except ClientError as e:
            logger.error(f"AWS S3 ClientError during upload: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error during S3 upload: {str(e)}")
            return False

# Export as a singleton service
s3_backup_service = S3BackupService()
