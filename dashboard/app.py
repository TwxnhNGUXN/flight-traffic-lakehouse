import os
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from sqlalchemy import create_engine, text

# Page config
st.set_page_config(
    page_title="Global Live Flight Radar & Air Traffic Analytics",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Sleek Dark/Light Aviation Theme
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 0px;
    }
    .sub-header {
        font-size: 1.0rem;
        color: #64748B;
        margin-bottom: 20px;
    }
    .metric-box {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 16px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# Database connection
@st.cache_resource
def get_db_connection():
    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "postgres")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5433")
    db = os.getenv("POSTGRES_DB", "flight_warehouse")
    uri = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}"
    return create_engine(uri)

def run_query(query: str) -> pd.DataFrame:
    try:
        engine = get_db_connection()
        with engine.connect() as conn:
            return pd.read_sql_query(text(query), conn)
    except Exception as e:
        st.error(f"Database query error: {e}")
        return pd.DataFrame()

# Sidebar
st.sidebar.image("https://img.icons8.com/color/96/airport.png", width=64)
st.sidebar.title("Flight Radar Control")
st.sidebar.markdown("**Modern Medallion Lakehouse Platform**")
st.sidebar.markdown("---")

nav_choice = st.sidebar.radio(
    "Navigation Menu",
    [
        "🗺️ Live Airspace Radar Map",
        "🏢 Airline Fleet Intelligence",
        "📈 Altitude & Speed Analytics",
        "🔍 Flight Inspector & Data Quality"
    ]
)

# Fetch latest flights
flights_df = run_query("""
    SELECT 
        f.icao24,
        f.callsign,
        a.airline_code,
        a.airline_name,
        c.country_name,
        c.world_region,
        f.latitude,
        f.longitude,
        f.altitude_meters,
        f.altitude_feet,
        f.altitude_band,
        f.ground_speed_kmh,
        f.flight_phase,
        f.on_ground,
        f.true_track_degrees,
        f.position_timestamp
    FROM gold.fact_flight_telemetry f
    LEFT JOIN gold.dim_aircraft a ON f.aircraft_key = a.aircraft_key
    LEFT JOIN gold.dim_countries c ON f.country_key = c.country_key
    ORDER BY f.position_timestamp DESC
""")

# Header Section
st.markdown('<p class="main-header">✈️ Global Live Flight Radar & Air Traffic Lakehouse</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Real-time OpenSky Telemetry Ingestion • MinIO S3 Lake • dbt Kimball Modeling • Airflow Orchestration</p>', unsafe_allow_html=True)

if flights_df.empty:
    st.warning("⚠️ No flight telemetry records found in Data Warehouse. Please trigger the Airflow DAG to ingest the first batch of flights!")
    st.info("💡 Run `docker compose up -d` and visit Airflow UI at http://localhost:8082 to unpause and trigger `flight_traffic_lakehouse_pipeline`.")
else:
    # Top KPI Metrics Row
    col1, col2, col3, col4, col5 = st.columns(5)
    total_aircraft = flights_df["icao24"].nunique()
    cruising_count = len(flights_df[flights_df["flight_phase"] == "CRUISING"])
    climbing_count = len(flights_df[flights_df["flight_phase"] == "CLIMBING"])
    descending_count = len(flights_df[flights_df["flight_phase"] == "DESCENDING"])
    max_speed = flights_df["ground_speed_kmh"].max()

    with col1:
        st.metric("🛫 Active Aircraft", f"{total_aircraft:,}")
    with col2:
        st.metric("✈️ Cruising Flights", f"{cruising_count:,}")
    with col3:
        st.metric("📈 Climbing Flights", f"{climbing_count:,}")
    with col4:
        st.metric("📉 Descending Flights", f"{descending_count:,}")
    with col5:
        st.metric("⚡ Max Speed Recorded", f"{max_speed:,.0f} km/h")

    st.markdown("---")

    # VIEW 1: Live Radar Map
    if nav_choice == "🗺️ Live Airspace Radar Map":
        st.subheader("🌐 Global Live Airspace Radar Map")
        
        # Region Filter
        regions = ["All Regions"] + sorted(list(flights_df["world_region"].dropna().unique()))
        selected_region = st.selectbox("Filter World Region:", regions)
        
        map_data = flights_df.copy()
        if selected_region != "All Regions":
            map_data = map_data[map_data["world_region"] == selected_region]

        # Scatter Mapbox / Geo visualization
        fig_map = px.scatter_geo(
            map_data,
            lat="latitude",
            lon="longitude",
            color="flight_phase",
            size="altitude_feet",
            hover_name="callsign",
            hover_data={
                "airline_name": True,
                "altitude_feet": ":,.0f ft",
                "ground_speed_kmh": ":,.0f km/h",
                "country_name": True,
                "flight_phase": True,
                "latitude": False,
                "longitude": False
            },
            color_discrete_map={
                "CRUISING": "#0284C7",
                "CLIMBING": "#10B981",
                "DESCENDING": "#F59E0B",
                "ON_GROUND": "#6B7280"
            },
            projection="natural earth",
            title=f"Live Air Traffic Map ({len(map_data)} Tracked Aircraft)"
        )
        fig_map.update_layout(
            height=620,
            margin={"r": 0, "t": 40, "l": 0, "b": 0},
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_map, use_container_width=True)

    # VIEW 2: Airline Fleet Intelligence
    elif nav_choice == "🏢 Airline Fleet Intelligence":
        st.subheader("🏢 Commercial Airline Fleet Breakdown")
        
        fleet_df = run_query("""
            SELECT * FROM gold.mart_airline_active_fleet
            ORDER BY active_fleet_size DESC
        """)
        
        col_f1, col_f2 = st.columns([3, 2])
        
        with col_f1:
            fig_fleet = px.bar(
                fleet_df.head(15),
                x="active_fleet_size",
                y="airline_name",
                orientation="h",
                color="avg_cruise_speed_kmh",
                color_continuous_scale="Viridis",
                labels={"active_fleet_size": "Active Aircraft Count", "airline_name": "Airline"},
                title="Top 15 Airlines by Active Aircraft in Airspace"
            )
            fig_fleet.update_layout(yaxis={"categoryorder": "total ascending"}, height=500)
            st.plotly_chart(fig_fleet, use_container_width=True)
            
        with col_f2:
            fig_pie = px.pie(
                fleet_df.head(8),
                values="active_fleet_size",
                names="airline_name",
                hole=0.4,
                title="Market Share of Tracked Flights"
            )
            fig_pie.update_layout(height=500)
            st.plotly_chart(fig_pie, use_container_width=True)

    # VIEW 3: Altitude & Speed Analytics
    elif nav_choice == "📈 Altitude & Speed Analytics":
        st.subheader("📈 Flight Physics & Telemetry Distributions")
        
        col_a1, col_a2 = st.columns(2)
        
        with col_a1:
            fig_alt = px.histogram(
                flights_df,
                x="altitude_feet",
                nbins=30,
                color="flight_phase",
                title="Altitude Distribution (Feet)",
                labels={"altitude_feet": "Altitude (ft)"}
            )
            st.plotly_chart(fig_alt, use_container_width=True)
            
        with col_a2:
            fig_speed = px.scatter(
                flights_df[flights_df["ground_speed_kmh"] > 50],
                x="ground_speed_kmh",
                y="altitude_feet",
                color="flight_phase",
                hover_data=["callsign", "airline_name"],
                title="Ground Speed vs Altitude Correlation",
                labels={"ground_speed_kmh": "Ground Speed (km/h)", "altitude_feet": "Altitude (ft)"}
            )
            st.plotly_chart(fig_speed, use_container_width=True)

    # VIEW 4: Flight Inspector & Observability
    elif nav_choice == "🔍 Flight Inspector & Data Quality":
        st.subheader("🔍 Airspace Flight Search & Telemetry Table")
        
        search_query = st.text_input("🔎 Search by Callsign (e.g. HVN, VJC, SIA, UAE):", "").strip().upper()
        
        table_df = flights_df.copy()
        if search_query:
            table_df = table_df[table_df["callsign"].str.contains(search_query, na=False)]
            
        st.dataframe(
            table_df[[
                "callsign", "airline_name", "origin_country", "flight_phase",
                "altitude_feet", "ground_speed_kmh", "latitude", "longitude", "position_timestamp"
            ]],
            use_container_width=True,
            height=400
        )
        
        st.markdown("### 🛡️ Data Engineering Observability & Medallion Lineage")
        st.info("""
        **Medallion Lineage Trace:**
        1. **Bronze Layer:** Raw flight state vectors extracted via OpenSky REST Client and stored as Snappy Parquet in MinIO S3 (`s3://flight-lake/bronze/flight_telemetry/...`).
        2. **Silver Layer:** Cleaned, deduplicated (`ROW_NUMBER()` over `icao24, time_position`), converted units ($m/s 	o km/h$, $m 	o ft$), classified flight phases (`int_flight_phases`).
        3. **Gold Layer:** Modeled Kimball Dimensional Star Schema (`dim_aircraft`, `dim_countries`, `dim_date`, `fact_flight_telemetry`, `mart_airline_active_fleet`).
        4. **Data Quality Gate:** Guarded by dbt schema and custom singular test assertions.
        """)
