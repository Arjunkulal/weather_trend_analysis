"""
SQL Integration Module - load.py
Creates SQLite database, loads CSV data, and provides example queries
"""

import sqlite3
import pandas as pd
import os
import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class WeatherDatabase:
    """
    SQLite database manager for weather data
    """
    
    def __init__(self, db_path: str = "weather.db"):
        """
        Initialize the WeatherDatabase
        
        Args:
            db_path (str): Path to the SQLite database file
        """
        self.db_path = db_path
        self.connection = None
        
    def connect(self) -> bool:
        """
        Connect to the SQLite database
        
        Returns:
            bool: True if connection successful
        """
        try:
            self.connection = sqlite3.connect(self.db_path)
            self.connection.row_factory = sqlite3.Row  # Enable column access by name
            logger.info(f"Connected to database: {self.db_path}")
            return True
        except sqlite3.Error as e:
            logger.error(f"Failed to connect to database: {e}")
            return False
            
    def disconnect(self):
        """
        Disconnect from the SQLite database
        """
        if self.connection:
            self.connection.close()
            self.connection = None
            logger.info("Disconnected from database")
            
    def create_weather_table(self) -> bool:
        """
        Create the weather table with appropriate schema
        
        Returns:
            bool: True if table created successfully
        """
        try:
            cursor = self.connection.cursor()
            
            # Drop table if exists (for fresh start)
            cursor.execute("DROP TABLE IF EXISTS weather")
            
            # Create weather table
            create_table_query = """
            CREATE TABLE weather (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                city TEXT NOT NULL,
                date DATE NOT NULL,
                temperature REAL NOT NULL,
                humidity INTEGER NOT NULL,
                rainfall REAL DEFAULT 0,
                wind_speed REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
            
            cursor.execute(create_table_query)
            
            # Commit the transaction
            self.connection.commit()
            logger.info("Weather table created successfully")
            
            # Create index for better query performance
            cursor.execute("CREATE INDEX idx_city_date ON weather(city, date)")
            cursor.execute("CREATE INDEX idx_date ON weather(date)")
            self.connection.commit()
            logger.info("Database indexes created")
            
            return True
            
        except sqlite3.Error as e:
            logger.error(f"Failed to create weather table: {e}")
            return False
            
    def load_csv_to_database(self, csv_file_path: str) -> bool:
        """
        Load weather data from CSV file into the database
        
        Args:
            csv_file_path (str): Path to the CSV file
            
        Returns:
            bool: True if data loaded successfully
        """
        try:
            # Check if CSV file exists
            if not os.path.exists(csv_file_path):
                logger.error(f"CSV file not found: {csv_file_path}")
                return False
                
            # Read CSV file
            df = pd.read_csv(csv_file_path)
            logger.info(f"Read {len(df)} records from CSV file")
            
            # Validate required columns
            required_columns = ['city', 'date', 'temperature', 'humidity', 'rainfall', 'wind_speed']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                logger.error(f"Missing required columns: {missing_columns}")
                return False
                
            # Clean and validate data
            df = self._clean_data(df)
            
            # Insert data into database
            cursor = self.connection.cursor()
            
            for _, row in df.iterrows():
                insert_query = """
                INSERT INTO weather (city, date, temperature, humidity, rainfall, wind_speed)
                VALUES (?, ?, ?, ?, ?, ?)
                """
                
                cursor.execute(insert_query, (
                    row['city'],
                    row['date'],
                    row['temperature'],
                    row['humidity'],
                    row['rainfall'],
                    row['wind_speed']
                ))
            
            # Commit all insertions
            self.connection.commit()
            logger.info(f"Successfully loaded {len(df)} records into database")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to load CSV data: {e}")
            return False
            
    def _clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and validate the weather data
        
        Args:
            df (pd.DataFrame): Raw weather data
            
        Returns:
            pd.DataFrame: Cleaned weather data
        """
        logger.info("Cleaning weather data...")
        
        # Remove any duplicate records
        initial_count = len(df)
        df = df.drop_duplicates(subset=['city', 'date'])
        if len(df) < initial_count:
            logger.info(f"Removed {initial_count - len(df)} duplicate records")
        
        # Fill missing rainfall values with 0
        df['rainfall'] = df['rainfall'].fillna(0)
        
        # Ensure temperature is numeric
        df['temperature'] = pd.to_numeric(df['temperature'], errors='coerce')
        
        # Ensure humidity is integer and within valid range (0-100)
        df['humidity'] = pd.to_numeric(df['humidity'], errors='coerce')
        df['humidity'] = df['humidity'].clip(0, 100)
        
        # Ensure wind_speed is numeric and non-negative
        df['wind_speed'] = pd.to_numeric(df['wind_speed'], errors='coerce')
        df['wind_speed'] = df['wind_speed'].clip(lower=0)
        
        # Remove any rows with NaN values in critical columns
        df = df.dropna(subset=['city', 'date', 'temperature', 'humidity', 'wind_speed'])
        
        logger.info(f"Data cleaning completed. {len(df)} records remaining")
        return df
        
    def execute_query(self, query: str, params: tuple = None) -> List[Dict]:
        """
        Execute a SQL query and return results
        
        Args:
            query (str): SQL query string
            params (tuple): Query parameters
            
        Returns:
            List[Dict]: Query results
        """
        try:
            cursor = self.connection.cursor()
            
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
                
            results = cursor.fetchall()
            
            # Convert to list of dictionaries
            return [dict(row) for row in results]
            
        except sqlite3.Error as e:
            logger.error(f"Query execution failed: {e}")
            return []
            
    def run_example_queries(self) -> Dict[str, List[Dict]]:
        """
        Run example SQL queries to demonstrate data analysis
        
        Returns:
            Dict[str, List[Dict]]: Results of example queries
        """
        queries = {}
        
        logger.info("Running example SQL queries...")
        
        # 1. Average temperature per city
        query1 = """
        SELECT 
            city,
            ROUND(AVG(temperature), 2) as avg_temperature,
            COUNT(*) as record_count
        FROM weather 
        GROUP BY city 
        ORDER BY avg_temperature DESC
        """
        
        queries['avg_temperature_per_city'] = self.execute_query(query1)
        logger.info("✓ Average temperature per city query completed")
        
        # 2. Total rainfall per month (assuming we have multiple dates)
        query2 = """
        SELECT 
            strftime('%Y-%m', date) as month,
            ROUND(SUM(rainfall), 2) as total_rainfall,
            COUNT(DISTINCT city) as cities_count
        FROM weather 
        GROUP BY strftime('%Y-%m', date)
        ORDER BY month DESC
        """
        
        queries['total_rainfall_per_month'] = self.execute_query(query2)
        logger.info("✓ Total rainfall per month query completed")
        
        # 3. Max/min humidity per city
        query3 = """
        SELECT 
            city,
            MAX(humidity) as max_humidity,
            MIN(humidity) as min_humidity,
            ROUND(AVG(humidity), 1) as avg_humidity
        FROM weather 
        GROUP BY city 
        ORDER BY avg_humidity DESC
        """
        
        queries['humidity_stats_per_city'] = self.execute_query(query3)
        logger.info("✓ Humidity statistics per city query completed")
        
        # 4. Cities with highest wind speed
        query4 = """
        SELECT 
            city,
            MAX(wind_speed) as max_wind_speed,
            ROUND(AVG(wind_speed), 2) as avg_wind_speed
        FROM weather 
        GROUP BY city 
        ORDER BY max_wind_speed DESC
        LIMIT 5
        """
        
        queries['windiest_cities'] = self.execute_query(query4)
        logger.info("✓ Windiest cities query completed")
        
        # 5. Weather summary (overall statistics)
        query5 = """
        SELECT 
            COUNT(*) as total_records,
            COUNT(DISTINCT city) as unique_cities,
            COUNT(DISTINCT date) as unique_dates,
            ROUND(AVG(temperature), 2) as global_avg_temp,
            ROUND(AVG(humidity), 1) as global_avg_humidity,
            ROUND(SUM(rainfall), 2) as total_rainfall
        FROM weather
        """
        
        queries['weather_summary'] = self.execute_query(query5)
        logger.info("✓ Weather summary query completed")
        
        return queries
        
    def print_query_results(self, queries: Dict[str, List[Dict]]):
        """
        Print the results of example queries in a formatted way
        
        Args:
            queries (Dict[str, List[Dict]]): Query results
        """
        print("\n" + "="*60)
        print("DATABASE ANALYSIS RESULTS")
        print("="*60)
        
        # 1. Average temperature per city
        print("\n1. AVERAGE TEMPERATURE PER CITY:")
        print("-" * 40)
        for row in queries['avg_temperature_per_city']:
            print(f"{row['city']:<15} {row['avg_temperature']:>8.1f}°C ({row['record_count']} records)")
            
        # 2. Total rainfall per month
        print("\n2. TOTAL RAINFALL PER MONTH:")
        print("-" * 40)
        for row in queries['total_rainfall_per_month']:
            print(f"{row['month']:<10} {row['total_rainfall']:>8.1f}mm ({row['cities_count']} cities)")
            
        # 3. Humidity statistics per city
        print("\n3. HUMIDITY STATISTICS PER CITY:")
        print("-" * 40)
        print(f"{'City':<15} {'Min':<6} {'Max':<6} {'Avg':<6}")
        for row in queries['humidity_stats_per_city']:
            print(f"{row['city']:<15} {row['min_humidity']:>5}% {row['max_humidity']:>5}% {row['avg_humidity']:>5.1f}%")
            
        # 4. Windiest cities
        print("\n4. TOP 5 WINDIEST CITIES:")
        print("-" * 40)
        for row in queries['windiest_cities']:
            print(f"{row['city']:<15} Max: {row['max_wind_speed']:>6.1f} m/s, Avg: {row['avg_wind_speed']:>6.1f} m/s")
            
        # 5. Weather summary
        print("\n5. OVERALL WEATHER SUMMARY:")
        print("-" * 40)
        summary = queries['weather_summary'][0]
        print(f"Total Records: {summary['total_records']}")
        print(f"Unique Cities: {summary['unique_cities']}")
        print(f"Unique Dates: {summary['unique_dates']}")
        print(f"Global Avg Temperature: {summary['global_avg_temp']:.1f}°C")
        print(f"Global Avg Humidity: {summary['global_avg_humidity']:.1f}%")
        print(f"Total Rainfall: {summary['total_rainfall']:.1f}mm")

def load_weather_data(csv_file: str = None, db_file: str = None) -> bool:
    """
    Main function to load weather data into SQLite database
    
    Args:
        csv_file (str): Path to CSV file
        db_file (str): Path to database file
        
    Returns:
        bool: True if successful
    """
    # Default values
    if csv_file is None:
        csv_file = os.path.join('data', 'raw', 'weather_raw.csv')
        
    if db_file is None:
        db_file = 'weather.db'
    
    # Initialize database
    db = WeatherDatabase(db_file)
    
    try:
        # Connect to database
        if not db.connect():
            return False
            
        # Create weather table
        if not db.create_weather_table():
            return False
            
        # Load CSV data
        if not db.load_csv_to_database(csv_file):
            return False
            
        # Run example queries
        logger.info("Running example queries...")
        queries = db.run_example_queries()
        
        # Print results
        db.print_query_results(queries)
        
        logger.info("Weather data loading completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"Failed to load weather data: {e}")
        return False
        
    finally:
        db.disconnect()

if __name__ == "__main__":
    print("Weather Data SQL Integration Module")
    print("=" * 40)
    
    success = load_weather_data()
    
    if success:
        print("\n✅ Weather data loading completed successfully!")
        print("Check the 'weather.db' file for the SQLite database.")
    else:
        print("\n❌ Weather data loading failed!")
        print("Please check if the CSV file exists and is properly formatted.")