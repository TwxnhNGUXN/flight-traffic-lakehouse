import pandas as pd
from typing import Dict
from src.utils.s3_client import S3LakeClient
from src.utils.db_client import DatabaseClient
from src.utils.logger import get_logger

logger = get_logger("BronzeToPostgresLoader")

class BronzeToPostgresLoader:
    """Reads Parquet from MinIO Bronze Layer and loads into PostgreSQL raw_stage.raw_flights."""

    def __init__(self):
        self.s3_client = S3LakeClient()
        self.db_client = DatabaseClient()

    def load_latest_bronze_to_raw(self, if_exists: str = "replace") -> Dict[str, int]:
        """Scans MinIO bronze keys and loads all records into raw_stage.raw_flights table."""
        prefix = "bronze/flight_telemetry/"
        keys = self.s3_client.list_objects(prefix=prefix)

        if not keys:
            logger.warning(f"No Bronze flight files found under prefix: {prefix}")
            return {"raw_flights": 0}

        logger.info(f"Found {len(keys)} parquet file(s) in Bronze layer to load into PostgreSQL.")
        
        dfs = []
        for key in keys:
            try:
                df = self.s3_client.read_parquet_to_dataframe(key)
                dfs.append(df)
            except Exception as e:
                logger.error(f"Failed to read parquet key {key}: {e}")

        if not dfs:
            return {"raw_flights": 0}

        combined_df = pd.concat(dfs, ignore_index=True)

        # Ensure callsign is cleaned string
        if "callsign" in combined_df.columns:
            combined_df["callsign"] = combined_df["callsign"].astype(str).str.strip()

        # Load to Postgres raw_stage schema
        rows_loaded = self.db_client.write_dataframe(
            df=combined_df,
            table_name="raw_flights",
            schema="raw_stage",
            if_exists=if_exists
        )

        summary = {"raw_flights": rows_loaded}
        logger.info(f"Successfully loaded {rows_loaded} rows into raw_stage.raw_flights")
        return summary

if __name__ == "__main__":
    loader = BronzeToPostgresLoader()
    loader.load_latest_bronze_to_raw()
