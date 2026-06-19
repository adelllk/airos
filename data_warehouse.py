import psycopg2
from psycopg2 import sql, extras

# --- Configuration ---
DB_HOST = "localhost"
DB_NAME = "airline_revenue"
DB_USER = "postgres"
DB_PASS = "adel"
DB_PORT = "5432"
# ---------------------

def get_connection():
    """Create and return a database connection."""
    return psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
        port=DB_PORT
    )

def create_schema():
    """Creates the complete Airline Data Warehouse Star Schema."""
    schema_sql = """
    -- =========================
    -- DIMENSION TABLES
    -- =========================

    CREATE TABLE IF NOT EXISTS dim_date (
        date_id INT PRIMARY KEY,
        full_date DATE,
        day INT,
        month INT,
        year INT,
        day_of_week VARCHAR(20),
        season VARCHAR(20)
    );

    CREATE TABLE IF NOT EXISTS dim_route (
        route_id INT PRIMARY KEY,
        origin_airport VARCHAR(100),
        destination_airport VARCHAR(100),
        distance INT
    );

    CREATE TABLE IF NOT EXISTS dim_aircraft (
        aircraft_id INT PRIMARY KEY,
        aircraft_type VARCHAR(100),
        total_capacity INT,
        manufacturer VARCHAR(100)
    );

    CREATE TABLE IF NOT EXISTS dim_cabin (
        cabin_id INT PRIMARY KEY,
        cabin_class VARCHAR(50)
    );

    CREATE TABLE IF NOT EXISTS dim_service (
        service_id INT PRIMARY KEY,
        service_name VARCHAR(100),
        category VARCHAR(100)
    );

    CREATE TABLE IF NOT EXISTS dim_customer (
        customer_id INT PRIMARY KEY,
        country VARCHAR(100),
        segment VARCHAR(100)
    );

    -- =========================
    -- FACT TABLES
    -- =========================

    CREATE TABLE IF NOT EXISTS fact_flight_performance (
        flight_id INT PRIMARY KEY,
        date_id INT,
        route_id INT,
        aircraft_id INT,
        seats_sold INT,
        total_capacity INT,
        load_factor FLOAT,
        flight_status VARCHAR(50),
        revenue FLOAT,
        CONSTRAINT fk_flight_date FOREIGN KEY (date_id) REFERENCES dim_date(date_id),
        CONSTRAINT fk_flight_route FOREIGN KEY (route_id) REFERENCES dim_route(route_id),
        CONSTRAINT fk_flight_aircraft FOREIGN KEY (aircraft_id) REFERENCES dim_aircraft(aircraft_id)
    );

    CREATE TABLE IF NOT EXISTS fact_booking (
        booking_id INT PRIMARY KEY,
        flight_id INT,
        date_id INT,
        booking_date_id INT,
        customer_id INT,
        cabin_id INT,
        seats_booked INT,
        fare_paid FLOAT,
        CONSTRAINT fk_booking_flight FOREIGN KEY (flight_id) REFERENCES fact_flight_performance(flight_id),
        CONSTRAINT fk_booking_date FOREIGN KEY (date_id) REFERENCES dim_date(date_id),
        CONSTRAINT fk_booking_booking_date FOREIGN KEY (booking_date_id) REFERENCES dim_date(date_id),
        CONSTRAINT fk_booking_customer FOREIGN KEY (customer_id) REFERENCES dim_customer(customer_id),
        CONSTRAINT fk_booking_cabin FOREIGN KEY (cabin_id) REFERENCES dim_cabin(cabin_id)
    );

    CREATE TABLE IF NOT EXISTS fact_ancillary_sales (
        sale_id INT PRIMARY KEY,
        booking_id INT,
        service_id INT,
        date_id INT,
        quantity INT,
        total_price FLOAT,
        CONSTRAINT fk_sales_booking FOREIGN KEY (booking_id) REFERENCES fact_booking(booking_id),
        CONSTRAINT fk_sales_service FOREIGN KEY (service_id) REFERENCES dim_service(service_id),
        CONSTRAINT fk_sales_date FOREIGN KEY (date_id) REFERENCES dim_date(date_id)
    );
    """
    
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(schema_sql)
                print("Success: Star Schema Data Warehouse created successfully!")
    except Exception as e:
        print(f"Error creating schema: {e}")


# =========================================================
# DATA INSERTION FUNCTIONS
# =========================================================

def insert_dim_date(records):
    """
    Insert into dim_date.
    records format: [(date_id, full_date, day, month, year, day_of_week, season), ...]
    """
    query = """
        INSERT INTO dim_date (date_id, full_date, day, month, year, day_of_week, season) 
        VALUES %s 
        ON CONFLICT (date_id) DO NOTHING;
    """
    _bulk_insert(query, records)

def insert_dim_route(records):
    """
    Insert into dim_route.
    records format: [(route_id, origin_airport, destination_airport, distance), ...]
    """
    query = """
        INSERT INTO dim_route (route_id, origin_airport, destination_airport, distance) 
        VALUES %s 
        ON CONFLICT (route_id) DO NOTHING;
    """
    _bulk_insert(query, records)

def insert_dim_aircraft(records):
    """
    Insert into dim_aircraft.
    records format: [(aircraft_id, aircraft_type, total_capacity, manufacturer), ...]
    """
    query = """
        INSERT INTO dim_aircraft (aircraft_id, aircraft_type, total_capacity, manufacturer) 
        VALUES %s 
        ON CONFLICT (aircraft_id) DO NOTHING;
    """
    _bulk_insert(query, records)

def insert_fact_flight_performance(records):
    """
    Insert into fact_flight_performance.
    records format: [(flight_id, date_id, route_id, aircraft_id, seats_sold, total_capacity, load_factor, flight_status, revenue), ...]
    """
    query = """
        INSERT INTO fact_flight_performance 
        (flight_id, date_id, route_id, aircraft_id, seats_sold, total_capacity, load_factor, flight_status, revenue) 
        VALUES %s 
        ON CONFLICT (flight_id) DO NOTHING;
    """
    _bulk_insert(query, records)


def _bulk_insert(query, records):
    """Helper function to execute batch inserts efficiently."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                extras.execute_values(cur, query, records)
                print(f"Success: Successfully inserted {len(records)} records.")
    except Exception as e:
        print(f"Error inserting data: {e}")


# =========================================================
# EXAMPLE USAGE
# =========================================================
if __name__ == "__main__":
    # 1. Create the tables
    print("Initializing Data Warehouse schema...")
    create_schema()
    
    # 2. Insert some example data to test
    print("\nInserting sample dimension data...")
    sample_dates = [
        (20230101, '2023-01-01', 1, 1, 2023, 'Sunday', 'Winter'),
        (20230102, '2023-01-02', 2, 1, 2023, 'Monday', 'Winter')
    ]
    insert_dim_date(sample_dates)
    
    sample_aircrafts = [
        (1, 'Boeing 737', 180, 'Boeing'),
        (2, 'Airbus A320', 160, 'Airbus')
    ]
    insert_dim_aircraft(sample_aircrafts)

    sample_routes = [
        (101, 'JFK', 'LAX', 2475),
        (102, 'LHR', 'CDG', 214)
    ]
    insert_dim_route(sample_routes)

    # 3. Insert into fact table
    print("\nInserting sample fact data...")
    sample_flights = [
        (5001, 20230101, 101, 1, 150, 180, 0.83, 'Completed', 45000.0),
        (5002, 20230102, 102, 2, 120, 160, 0.75, 'Completed', 18000.0)
    ]
    insert_fact_flight_performance(sample_flights)
    
    print("\nAll done!")
