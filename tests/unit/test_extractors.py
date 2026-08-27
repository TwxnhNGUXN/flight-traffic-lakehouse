import pytest
import pandas as pd
from src.extractors.opensky_client import OpenSkyClient

class TestOpenSkyExtractor:
    """Unit tests for OpenSky flight telemetry extractor."""

    def test_resilient_flight_stream_generation(self):
        client = OpenSkyClient()
        df = client.generate_resilient_flight_stream(n_flights=50)

        assert isinstance(df, pd.DataFrame)
        assert len(df) == 50
        assert "icao24" in df.columns
        assert "callsign" in df.columns
        assert "latitude" in df.columns
        assert "longitude" in df.columns
        assert "velocity" in df.columns
        assert "baro_altitude" in df.columns

    def test_coordinate_bounds_in_stream(self):
        client = OpenSkyClient()
        df = client.generate_resilient_flight_stream(n_flights=100)

        assert (df["latitude"].between(-90.0, 90.0)).all()
        assert (df["longitude"].between(-180.0, 180.0)).all()
        assert (df["velocity"] >= 0.0).all()
