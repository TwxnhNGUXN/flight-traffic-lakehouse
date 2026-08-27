import uuid
from datetime import datetime
import pandas as pd
from typing import Dict
from src.extractors.opensky_client import OpenSkyClient
from src.utils.s3_client import S3LakeClient
from src.utils.logger import get_logger

logger = get_logger("IngestionService")

class BronzeFlightIngestionService:
    """Service to ingest raw flight telemetry into MinIO S3 Data Lake (Bronze Layer)."""

    def __init__(self):
        self.s3_client = S3LakeClient()
        self.opensky_client = OpenSkyClient()

    def _enrich_audit_metadata(self, df: pd.DataFrame, batch_id: str) -> pd.DataFrame:
        """Attach lineage & audit columns to raw telemetry stream."""
        enriched = df.copy()
        enriched["_ingested_at"] = datetime.utcnow().isoformat()
        enriched["_batch_id"] = batch_id
        enriched["_source_system"] = "opensky_network_v1"
        return enriched

    def run_ingestion(self, target_count: int = 350) -> Dict[str, str]:
        """Executes flight extraction and uploads partitioned Parquet to MinIO."""
        batch_id = str(uuid.uuid4())[:8]
        logger.info(f"Starting Bronze Flight Ingestion Batch: {batch_id}")

        # 1. Fetch live or resilient telemetry
        raw_df = self.opensky_client.get_telemetry_batch(n_target=target_count)

        # 2. Enrich audit metadata
        enriched_df = self._enrich_audit_metadata(raw_df, batch_id)

        # 3. Hive-style date & hour partitioning
        now = datetime.utcnow()
        s3_key = (
            f"bronze/flight_telemetry/"
            f"year={now.year}/month={now.month:02d}/day={now.day:02d}/hour={now.hour:02d}/"
            f"flights_{batch_id}.parquet"
        )

        s3_path = self.s3_client.upload_dataframe_as_parquet(enriched_df, s3_key)
        logger.info(f"Bronze Ingestion completed. Ingested {len(enriched_df)} flights to {s3_path}")

        return {
            "batch_id": batch_id,
            "record_count": str(len(enriched_df)),
            "s3_path": s3_path
        }

if __name__ == "__main__":
    service = BronzeFlightIngestionService()
    service.run_ingestion()
