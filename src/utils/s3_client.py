import io
import boto3
from botocore.client import Config
import pandas as pd
from typing import List, Optional
from src.config import settings
from src.utils.logger import get_logger

logger = get_logger("S3Client")

class S3LakeClient:
    """Client for interacting with MinIO / S3 Data Lake (Bronze Layer)."""

    def __init__(self):
        self.endpoint_url = settings.s3_endpoint_url
        self.access_key = settings.AWS_ACCESS_KEY_ID
        self.secret_key = settings.AWS_SECRET_ACCESS_KEY
        self.region = settings.AWS_DEFAULT_REGION
        self.bucket_name = settings.MINIO_BUCKET_NAME

        self.s3_client = boto3.client(
            "s3",
            endpoint_url=self.endpoint_url,
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key,
            region_name=self.region,
            config=Config(signature_version="s3v4"),
        )

    def ensure_bucket_exists(self, bucket_name: Optional[str] = None) -> None:
        """Create bucket if it does not exist."""
        bucket = bucket_name or self.bucket_name
        try:
            self.s3_client.head_bucket(Bucket=bucket)
            logger.info(f"Bucket '{bucket}' exists.")
        except Exception:
            logger.info(f"Creating bucket '{bucket}'...")
            self.s3_client.create_bucket(Bucket=bucket)
            logger.info(f"Bucket '{bucket}' created successfully.")

    def upload_dataframe_as_parquet(self, df: pd.DataFrame, s3_key: str) -> str:
        """Upload a Pandas DataFrame directly to S3 as a Parquet file without local disk IO."""
        self.ensure_bucket_exists()
        buffer = io.BytesIO()
        df.to_parquet(buffer, engine="pyarrow", index=False, compression="snappy")
        buffer.seek(0)

        self.s3_client.put_object(
            Bucket=self.bucket_name,
            Key=s3_key,
            Body=buffer.getvalue(),
            ContentType="application/octet-stream"
        )
        logger.info(f"Successfully uploaded Parquet ({len(df)} records) to s3://{self.bucket_name}/{s3_key}")
        return f"s3://{self.bucket_name}/{s3_key}"

    def read_parquet_to_dataframe(self, s3_key: str) -> pd.DataFrame:
        """Read Parquet file from S3 into a Pandas DataFrame."""
        response = self.s3_client.get_object(Bucket=self.bucket_name, Key=s3_key)
        buffer = io.BytesIO(response["Body"].read())
        return pd.read_parquet(buffer, engine="pyarrow")

    def list_objects(self, prefix: str = "") -> List[str]:
        """List all object keys under a specific prefix in the bucket."""
        self.ensure_bucket_exists()
        paginator = self.s3_client.get_paginator("list_objects_v2")
        keys = []
        for page in paginator.paginate(Bucket=self.bucket_name, Prefix=prefix):
            if "Contents" in page:
                for obj in page["Contents"]:
                    keys.append(obj["Key"])
        return keys
