import time
import random
import requests
import pandas as pd
from typing import Optional, List, Dict
from tenacity import retry, stop_after_attempt, wait_exponential
from src.utils.logger import get_logger

logger = get_logger("OpenSkyClient")

class OpenSkyClient:
    """Fetches live flight telemetry state vectors from OpenSky Network API with simulation fallback."""

    BASE_URL = "https://opensky-network.org/api/states/all"

    # Known airline prefix mappings
    AIRLINES_MAP = {
        "HVN": "Vietnam Airlines",
        "VJC": "VietJet Air",
        "BAV": "Bamboo Airways",
        "SIA": "Singapore Airlines",
        "THA": "Thai Airways",
        "MAS": "Malaysia Airlines",
        "CPA": "Cathay Pacific",
        "UAE": "Emirates",
        "QTR": "Qatar Airways",
        "ANA": "All Nippon Airways",
        "JAL": "Japan Airlines",
        "KAL": "Korean Air",
        "AAL": "American Airlines",
        "DAL": "Delta Air Lines",
        "UAL": "United Airlines",
        "DLH": "Lufthansa",
        "AFR": "Air France",
        "BAW": "British Airways"
    }

    def __init__(self, timeout: int = 10):
        self.timeout = timeout

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=8), reraise=False)
    def fetch_live_states(self, bbox: Optional[List[float]] = None) -> Optional[pd.DataFrame]:
        """
        Fetch state vectors from OpenSky REST API.
        bbox format: [min_lat, min_lon, max_lat, max_lon]
        """
        params = {}
        if bbox and len(bbox) == 4:
            params = {
                "lamin": bbox[0],
                "lomin": bbox[1],
                "lamax": bbox[2],
                "lomax": bbox[3]
            }

        logger.info(f"Requesting OpenSky API with params: {params or 'Global'}")
        response = requests.get(self.BASE_URL, params=params, timeout=self.timeout)

        if response.status_code == 200:
            data = response.json()
            states = data.get("states", [])
            if states:
                columns = [
                    "icao24", "callsign", "origin_country", "time_position",
                    "last_contact", "longitude", "latitude", "baro_altitude",
                    "on_ground", "velocity", "true_track", "vertical_rate",
                    "sensors", "geo_altitude", "squawk", "spi", "position_source"
                ]
                df = pd.DataFrame(states, columns=columns)
                logger.info(f"Successfully retrieved {len(df)} live flight records from OpenSky.")
                return df
        else:
            logger.warning(f"OpenSky API returned status code {response.status_code}: {response.text[:100]}")
            return None

    def generate_resilient_flight_stream(self, n_flights: int = 250) -> pd.DataFrame:
        """
        Generates realistic synthetic flight telemetry stream when API is rate-limited or offline.
        Ensures pipeline is 100% testable and runnable in any environment.
        """
        logger.info(f"Generating realistic flight telemetry stream ({n_flights} flights)...")
        now_ts = int(time.time())

        # Hub coordinates for Asia-Pacific & International Corridors
        airports = [
            {"code": "HAN", "name": "Noi Bai Hanoi", "lat": 21.2212, "lon": 105.8072, "country": "Vietnam"},
            {"code": "SGN", "name": "Tan Son Nhat HCMC", "lat": 10.8188, "lon": 106.6519, "country": "Vietnam"},
            {"code": "DAD", "name": "Da Nang", "lat": 16.0439, "lon": 108.1994, "country": "Vietnam"},
            {"code": "SIN", "name": "Changi Singapore", "lat": 1.3644, "lon": 103.9915, "country": "Singapore"},
            {"code": "BKK", "name": "Suvarnabhumi Bangkok", "lat": 13.6900, "lon": 100.7501, "country": "Thailand"},
            {"code": "NRT", "name": "Narita Tokyo", "lat": 35.7647, "lon": 140.3863, "country": "Japan"},
            {"code": "ICN", "name": "Incheon Seoul", "lat": 37.4602, "lon": 126.4407, "country": "South Korea"},
            {"code": "DXB", "name": "Dubai Intl", "lat": 25.2532, "lon": 55.3657, "country": "United Arab Emirates"},
            {"code": "LHR", "name": "Heathrow London", "lat": 51.4700, "lon": -0.4543, "country": "United Kingdom"},
            {"code": "JFK", "name": "JFK New York", "lat": 40.6413, "lon": -73.7781, "country": "United States"}
        ]

        airline_codes = list(self.AIRLINES_MAP.keys())
        countries = [
            "Vietnam", "Singapore", "Thailand", "Japan", "South Korea",
            "United Arab Emirates", "United States", "United Kingdom", "Germany", "France"
        ]

        records = []
        for i in range(n_flights):
            airline = random.choice(airline_codes)
            flight_num = random.randint(100, 9999)
            callsign = f"{airline}{flight_num:<4}".strip()
            icao24 = f"{random.randint(0x700000, 0x8fffff):06x}"

            # Pick anchor airport and add realistic dispersion
            anchor = random.choice(airports)
            lat = anchor["lat"] + random.uniform(-10.0, 10.0)
            lon = anchor["lon"] + random.uniform(-15.0, 15.0)

            # Determine flight state
            on_ground = random.random() < 0.12
            if on_ground:
                baro_altitude = 0.0
                geo_altitude = 0.0
                velocity = random.uniform(0.0, 15.0)  # taxi speed m/s
                vertical_rate = 0.0
            else:
                baro_altitude = random.uniform(1500.0, 12500.0)  # meters
                geo_altitude = baro_altitude + random.uniform(-50.0, 50.0)
                velocity = random.uniform(180.0, 265.0)  # cruise speed m/s (~650 - 950 km/h)
                vertical_rate = random.uniform(-12.0, 12.0)  # m/s

            true_track = random.uniform(0.0, 360.0)
            origin_country = anchor["country"] if random.random() < 0.7 else random.choice(countries)

            records.append({
                "icao24": icao24,
                "callsign": callsign,
                "origin_country": origin_country,
                "time_position": now_ts - random.randint(1, 60),
                "last_contact": now_ts,
                "longitude": round(lon, 4),
                "latitude": round(lat, 4),
                "baro_altitude": round(baro_altitude, 2),
                "on_ground": on_ground,
                "velocity": round(velocity, 2),
                "true_track": round(true_track, 2),
                "vertical_rate": round(vertical_rate, 2),
                "sensors": None,
                "geo_altitude": round(geo_altitude, 2),
                "squawk": f"{random.randint(1000, 7777)}",
                "spi": False,
                "position_source": 0
            })

        return pd.DataFrame(records)

    def get_telemetry_batch(self, n_target: int = 300) -> pd.DataFrame:
        """Attempts live API fetch first; falls back to simulation seamlessly."""
        df = None
        try:
            # Try fetching Southeast Asia / APAC region first
            df = self.fetch_live_states(bbox=[0.0, 95.0, 30.0, 130.0])
        except Exception as e:
            logger.warning(f"Error fetching from live OpenSky API: {e}")

        if df is None or len(df) < 20:
            logger.info("Using resilient telemetry generator to guarantee rich dataset.")
            df = self.generate_resilient_flight_stream(n_flights=n_target)

        return df
