from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
import pandas as pd
from typing import Optional
from src.config import settings
from src.utils.logger import get_logger

logger = get_logger("DBClient")

class DatabaseClient:
    """Manages connections and transactions to PostgreSQL Warehouse."""

    def __init__(self, uri: Optional[str] = None):
        self.uri = uri or settings.postgres_uri
        self._engine: Optional[Engine] = None

    @property
    def engine(self) -> Engine:
        if self._engine is None:
            self._engine = create_engine(
                self.uri,
                pool_pre_ping=True,
                pool_size=10,
                max_overflow=20
            )
        return self._engine

    def execute_query(self, sql_query: str) -> None:
        """Execute a raw DDL/DML query."""
        with self.engine.begin() as conn:
            conn.execute(text(sql_query))

    def fetch_dataframe(self, sql_query: str) -> pd.DataFrame:
        """Fetch query results into a Pandas DataFrame."""
        with self.engine.connect() as conn:
            return pd.read_sql_query(text(sql_query), conn)

    def write_dataframe(
        self,
        df: pd.DataFrame,
        table_name: str,
        schema: str = "raw_stage",
        if_exists: str = "append"
    ) -> int:
        """Write DataFrame directly to PostgreSQL schema table with chunked execution."""
        self.execute_query(f"CREATE SCHEMA IF NOT EXISTS {schema};")

        with self.engine.begin() as conn:
            df.to_sql(
                name=table_name,
                con=conn,
                schema=schema,
                if_exists=if_exists,
                index=False,
                method="multi",
                chunksize=1000
            )
        logger.info(f"Loaded {len(df)} records into {schema}.{table_name} (mode: {if_exists})")
        return len(df)
