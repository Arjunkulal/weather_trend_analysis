"""
Data Transformation Module - transform.py
Uses PySpark to process weather data and compute trends
"""

import os
import logging
from typing import Optional, Dict, List
from datetime import datetime, timedelta
import pandas as pd

# PySpark imports
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import (
    col, avg, sum as spark_sum, max as spark_max, min as spark_min,
    count, round as spark_round, date_format, year, month, weekofyear,
    when, isnan, isnull, desc, asc
)
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType, 
    IntegerType, DateType, TimestampType
)

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class WeatherTransformer:
    """
    PySpark-based weather data transformer for trend analysis
    """
    
    def __init__(self, app_name: str = "WeatherTrendAnalysis"):
        """
        Initialize the WeatherTransformer
        
        Args:
            app_name (str): Name of the Spark application
        """
        self.app_name = app_name
        self.spark = None
        self.weather_df = None
        
    def initialize_spark(self) -> bool:
        """
        Initialize Spark session with appropriate configuration (Windows-compatible)
        
        Returns:
            bool: True if initialization successful
        """
        try:
            # Set Hadoop home to avoid Windows-specific issues
            import sys
            if sys.platform.startswith('win'):
                os.environ.setdefault('HADOOP_HOME', os.path.join(os.path.expanduser('~'), 'hadoop'))
                # Create a minimal hadoop directory structure if it doesn't exist
                hadoop_dir = os.environ['HADOOP_HOME']
                bin_dir = os.path.join(hadoop_dir, 'bin')
                os.makedirs(bin_dir, exist_ok=True)
                
            self.spark = SparkSession.builder \
                .appName(self.app_name) \
                .config("spark.sql.adaptive.enabled", "true") \
                .config("spark.sql.adaptive.coalescePartitions.enabled", "true") \
                .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer") \
                .config("spark.sql.warehouse.dir", os.path.join(os.getcwd(), "spark-warehouse")) \
                .config("spark.hadoop.fs.defaultFS", "file:///") \
                .getOrCreate()
                
            # Set log level to reduce verbose output
            self.spark.sparkContext.setLogLevel("WARN")
            
            logger.info(f"Spark session initialized: {self.spark.version}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Spark session: {e}")
            return False
            
    def stop_spark(self):
        """
        Stop the Spark session
        """
        if self.spark:
            self.spark.stop()
            logger.info("Spark session stopped")
            
    def load_data_from_csv(self, csv_path: str) -> bool:
        """
        Load weather data from CSV file into Spark DataFrame
        
        Args:
            csv_path (str): Path to the CSV file
            
        Returns:
            bool: True if data loaded successfully
        """
        try:
            if not os.path.exists(csv_path):
                logger.error(f"CSV file not found: {csv_path}")
                return False
                
            # Define schema for better performance
            schema = StructType([
                StructField("city", StringType(), True),
                StructField("date", StringType(), True),
                StructField("temperature", DoubleType(), True),
                StructField("humidity", IntegerType(), True),
                StructField("rainfall", DoubleType(), True),
                StructField("wind_speed", DoubleType(), True)
            ])
            
            # Load CSV with schema
            self.weather_df = self.spark.read \
                .option("header", "true") \
                .schema(schema) \
                .csv(csv_path)
                
            logger.info(f"Loaded {self.weather_df.count()} records from CSV")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to load CSV data: {e}")
            return False
            
    def load_data_from_sqlite(self, db_path: str, table_name: str = "weather") -> bool:
        """
        Load weather data from SQLite database into Spark DataFrame
        
        Args:
            db_path (str): Path to SQLite database
            table_name (str): Name of the table to read
            
        Returns:
            bool: True if data loaded successfully
        """
        try:
            if not os.path.exists(db_path):
                logger.error(f"Database file not found: {db_path}")
                return False
                
            # Create JDBC URL for SQLite
            jdbc_url = f"jdbc:sqlite:{db_path}"
            
            # Load data from SQLite
            self.weather_df = self.spark.read \
                .format("jdbc") \
                .option("url", jdbc_url) \
                .option("dbtable", table_name) \
                .option("driver", "org.sqlite.JDBC") \
                .load()
                
            # Select only the columns we need (exclude id and created_at)
            self.weather_df = self.weather_df.select(
                "city", "date", "temperature", "humidity", "rainfall", "wind_speed"
            )
            
            logger.info(f"Loaded {self.weather_df.count()} records from SQLite")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to load SQLite data: {e}")
            logger.info("Falling back to CSV data loading...")
            return False
            
    def clean_and_prepare_data(self) -> bool:
        """
        Clean and prepare weather data for analysis
        
        Returns:
            bool: True if data preparation successful
        """
        try:
            if self.weather_df is None:
                logger.error("No data loaded. Please load data first.")
                return False
                
            logger.info("Cleaning and preparing weather data...")
            
            # Convert date string to date type
            self.weather_df = self.weather_df.withColumn(
                "date", 
                col("date").cast(DateType())
            )
            
            # Handle missing values
            self.weather_df = self.weather_df.fillna({
                'rainfall': 0.0,
                'temperature': 0.0,
                'humidity': 50,
                'wind_speed': 0.0
            })
            
            # Remove any rows with null cities or dates
            self.weather_df = self.weather_df.filter(
                col("city").isNotNull() & 
                col("date").isNotNull()
            )
            
            # Add derived columns for analysis
            self.weather_df = self.weather_df \
                .withColumn("year", year(col("date"))) \
                .withColumn("month", month(col("date"))) \
                .withColumn("week", weekofyear(col("date"))) \
                .withColumn("year_month", date_format(col("date"), "yyyy-MM"))
            
            # Show data summary
            logger.info("Data preparation completed")
            logger.info(f"Records after cleaning: {self.weather_df.count()}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to clean and prepare data: {e}")
            return False
            
    def compute_weekly_trends(self) -> Optional[DataFrame]:
        """
        Compute weekly weather trends per city
        
        Returns:
            DataFrame: Weekly trends data
        """
        try:
            logger.info("Computing weekly weather trends...")
            
            weekly_trends = self.weather_df.groupBy("city", "year", "week") \
                .agg(
                    spark_round(avg("temperature"), 2).alias("avg_temperature"),
                    spark_round(spark_sum("rainfall"), 2).alias("total_rainfall"),
                    spark_round(avg("humidity"), 1).alias("avg_humidity"),
                    spark_round(avg("wind_speed"), 2).alias("avg_wind_speed"),
                    count("*").alias("record_count")
                ) \
                .orderBy("city", "year", "week")
                
            logger.info(f"Computed weekly trends for {weekly_trends.count()} city-week combinations")
            
            return weekly_trends
            
        except Exception as e:
            logger.error(f"Failed to compute weekly trends: {e}")
            return None
            
    def compute_monthly_trends(self) -> Optional[DataFrame]:
        """
        Compute monthly weather trends per city
        
        Returns:
            DataFrame: Monthly trends data
        """
        try:
            logger.info("Computing monthly weather trends...")
            
            monthly_trends = self.weather_df.groupBy("city", "year_month") \
                .agg(
                    spark_round(avg("temperature"), 2).alias("avg_temperature"),
                    spark_round(spark_sum("rainfall"), 2).alias("total_rainfall"),
                    spark_round(avg("humidity"), 1).alias("avg_humidity"),
                    spark_round(avg("wind_speed"), 2).alias("avg_wind_speed"),
                    spark_max("temperature").alias("max_temperature"),
                    spark_min("temperature").alias("min_temperature"),
                    count("*").alias("record_count")
                ) \
                .orderBy("city", "year_month")
                
            logger.info(f"Computed monthly trends for {monthly_trends.count()} city-month combinations")
            
            return monthly_trends
            
        except Exception as e:
            logger.error(f"Failed to compute monthly trends: {e}")
            return None
            
    def compute_city_summary(self) -> Optional[DataFrame]:
        """
        Compute overall summary statistics per city
        
        Returns:
            DataFrame: City summary data
        """
        try:
            logger.info("Computing city summary statistics...")
            
            city_summary = self.weather_df.groupBy("city") \
                .agg(
                    spark_round(avg("temperature"), 2).alias("avg_temperature"),
                    spark_max("temperature").alias("max_temperature"),
                    spark_min("temperature").alias("min_temperature"),
                    spark_round(spark_sum("rainfall"), 2).alias("total_rainfall"),
                    spark_round(avg("humidity"), 1).alias("avg_humidity"),
                    spark_max("humidity").alias("max_humidity"),
                    spark_min("humidity").alias("min_humidity"),
                    spark_round(avg("wind_speed"), 2).alias("avg_wind_speed"),
                    spark_max("wind_speed").alias("max_wind_speed"),
                    count("*").alias("total_records")
                ) \
                .orderBy(desc("avg_temperature"))
                
            logger.info(f"Computed summary for {city_summary.count()} cities")
            
            return city_summary
            
        except Exception as e:
            logger.error(f"Failed to compute city summary: {e}")
            return None
            
    def save_to_csv(self, df: DataFrame, output_path: str, filename: str) -> bool:
        """
        Save DataFrame to CSV file (with fallback to pandas)
        
        Args:
            df (DataFrame): Spark DataFrame to save
            output_path (str): Output directory path
            filename (str): Output filename
            
        Returns:
            bool: True if save successful
        """
        try:
            # Ensure output directory exists
            os.makedirs(output_path, exist_ok=True)
            
            final_csv = os.path.join(output_path, filename + ".csv")
            
            # Try PySpark method first
            try:
                temp_path = os.path.join(output_path, f"temp_{filename}")
                
                # Coalesce to single partition for single CSV file
                df.coalesce(1) \
                    .write \
                    .mode("overwrite") \
                    .option("header", "true") \
                    .csv(temp_path)
                    
                # Find the actual CSV file (Spark creates a directory with part files)
                csv_files = [f for f in os.listdir(temp_path) if f.startswith("part-") and f.endswith(".csv")]
                
                if csv_files:
                    # Move the CSV file to final location
                    actual_csv = os.path.join(temp_path, csv_files[0])
                    import shutil
                    shutil.move(actual_csv, final_csv)
                    
                    # Clean up temp directory
                    shutil.rmtree(temp_path)
                    
                    logger.info(f"Saved DataFrame to {final_csv} using PySpark")
                    return True
                else:
                    raise Exception("No CSV files found in PySpark output")
                    
            except Exception as spark_error:
                logger.warning(f"PySpark save failed: {spark_error}")
                logger.info("Falling back to pandas save method...")
                
                # Fallback: Convert to pandas and save
                pandas_df = df.toPandas()
                pandas_df.to_csv(final_csv, index=False)
                
                logger.info(f"Saved DataFrame to {final_csv} using pandas fallback")
                return True
                
        except Exception as e:
            logger.error(f"Failed to save DataFrame to CSV: {e}")
            return False
            
    def display_trends_summary(self, weekly_df: DataFrame, monthly_df: DataFrame, city_df: DataFrame):
        """
        Display summary of computed trends
        
        Args:
            weekly_df (DataFrame): Weekly trends data
            monthly_df (DataFrame): Monthly trends data
            city_df (DataFrame): City summary data
        """
        print("\n" + "="*60)
        print("WEATHER TRENDS ANALYSIS SUMMARY")
        print("="*60)
        
        # City summary
        print("\nCITY TEMPERATURE RANKINGS:")
        print("-" * 40)
        city_pandas = city_df.toPandas()
        for _, row in city_pandas.head(10).iterrows():
            print(f"{row['city']:<15} Avg: {row['avg_temperature']:>6.1f}°C (Range: {row['min_temperature']:.1f}°C - {row['max_temperature']:.1f}°C)")
        
        # Monthly trends sample
        if monthly_df.count() > 0:
            print("\nSAMPLE MONTHLY TRENDS:")
            print("-" * 40)
            monthly_pandas = monthly_df.toPandas()
            for _, row in monthly_pandas.head(5).iterrows():
                print(f"{row['city']:<15} {row['year_month']}: {row['avg_temperature']:>6.1f}°C, {row['total_rainfall']:>6.1f}mm")
        
        # Weekly trends sample
        if weekly_df.count() > 0:
            print("\nSAMPLE WEEKLY TRENDS:")
            print("-" * 40)
            weekly_pandas = weekly_df.toPandas()
            for _, row in weekly_pandas.head(5).iterrows():
                print(f"{row['city']:<15} Week {row['week']}: {row['avg_temperature']:>6.1f}°C, {row['avg_humidity']:>5.1f}%")

def transform_weather_data(
    input_source: str = "csv", 
    csv_path: str = None, 
    db_path: str = None,
    output_dir: str = None
) -> bool:
    """
    Main function to transform weather data using PySpark
    
    Args:
        input_source (str): "csv" or "sqlite"
        csv_path (str): Path to CSV file
        db_path (str): Path to SQLite database
        output_dir (str): Output directory for processed data
        
    Returns:
        bool: True if transformation successful
    """
    # Default values
    if csv_path is None:
        csv_path = os.path.join('data', 'raw', 'weather_raw.csv')
        
    if db_path is None:
        db_path = 'weather.db'
        
    if output_dir is None:
        output_dir = os.path.join('data', 'processed')
    
    # Initialize transformer
    transformer = WeatherTransformer()
    
    try:
        # Initialize Spark
        if not transformer.initialize_spark():
            return False
            
        # Load data
        if input_source.lower() == "sqlite":
            if not transformer.load_data_from_sqlite(db_path):
                # Fallback to CSV if SQLite fails
                if not transformer.load_data_from_csv(csv_path):
                    return False
        else:
            if not transformer.load_data_from_csv(csv_path):
                return False
                
        # Clean and prepare data
        if not transformer.clean_and_prepare_data():
            return False
            
        # Compute trends
        weekly_trends = transformer.compute_weekly_trends()
        monthly_trends = transformer.compute_monthly_trends()
        city_summary = transformer.compute_city_summary()
        
        if not all([weekly_trends, monthly_trends, city_summary]):
            logger.error("Failed to compute all trend analyses")
            return False
            
        # Save processed data
        logger.info("Saving processed data to CSV files...")
        
        success = all([
            transformer.save_to_csv(weekly_trends, output_dir, "weekly_trends"),
            transformer.save_to_csv(monthly_trends, output_dir, "monthly_trends"),
            transformer.save_to_csv(city_summary, output_dir, "city_summary")
        ])
        
        if not success:
            logger.error("Failed to save some processed data files")
            return False
            
        # Display summary
        transformer.display_trends_summary(weekly_trends, monthly_trends, city_summary)
        
        logger.info("Weather data transformation completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"Weather data transformation failed: {e}")
        return False
        
    finally:
        transformer.stop_spark()

if __name__ == "__main__":
    print("Weather Data Transformation Module (PySpark)")
    print("=" * 50)
    
    success = transform_weather_data()
    
    if success:
        print("\n✅ Weather data transformation completed successfully!")
        print("Check the 'data/processed/' directory for the processed CSV files:")
        print("  - weekly_trends.csv")
        print("  - monthly_trends.csv") 
        print("  - city_summary.csv")
    else:
        print("\n❌ Weather data transformation failed!")
        print("Please check if the input data exists and PySpark is properly configured.")