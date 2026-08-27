import pytest
import pandas as pd
from unittest.mock import MagicMock, patch
from src.utils.s3_client import S3LakeClient

class TestS3LakeClient:
    """Unit tests for S3 MinIO Data Lake client."""

    @patch("boto3.client")
    def test_upload_dataframe_as_parquet(self, mock_boto):
        mock_s3 = MagicMock()
        mock_boto.return_value = mock_s3

        client = S3LakeClient()
        df = pd.DataFrame({
            "icao24": ["700001", "700002"],
            "callsign": ["HVN123", "VJC456"],
            "velocity": [230.5, 240.1]
        })

        s3_path = client.upload_dataframe_as_parquet(df, "bronze/test.parquet")

        assert "s3://" in s3_path
        assert mock_s3.put_object.called
