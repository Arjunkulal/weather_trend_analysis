"""
Main Weather Trend Analysis Pipeline
Orchestrates the complete data pipeline: extract → load → transform → visualize
"""

import os
import sys
import logging
from datetime import datetime
from typing import Dict, List, Optional
import time

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # dotenv not installed, skip loading .env file
    pass

# Add src directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

# Import our modules
from src.extract import extract_weather_data
from src.load import load_weather_data
from src.transform import transform_weather_data
from src.visualize import visualize_weather_data

# Set up logging
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('weather_analysis.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class WeatherAnalysisPipeline:
    """
    Complete weather data analysis pipeline orchestrator
    """
    
    def __init__(self, config: Dict = None):
        """
        Initialize the pipeline with configuration
        
        Args:
            config (Dict): Configuration dictionary
        """
        self.config = config or self._get_default_config()
        self.start_time = None
        self.results = {
            'extract': False,
            'load': False,
            'transform': False,
            'visualize': False
        }
        
    def _get_default_config(self) -> Dict:
        """
        Get default configuration for the pipeline
        
        Returns:
            Dict: Default configuration
        """
        return {
            'api_key': os.getenv('OPENWEATHER_API_KEY', 'your_api_key_here'),
            'cities': [
                'New York', 'London', 'Tokyo', 'Paris', 'Sydney',
                'Mumbai', 'São Paulo', 'Cairo', 'Moscow', 'Beijing'
            ],
            'raw_data_file': os.path.join('data', 'raw', 'weather_raw.csv'),
            'database_file': 'weather.db',
            'processed_data_dir': os.path.join('data', 'processed'),
            'reports_dir': 'reports',
            'use_sqlite_for_transform': True,  # Try SQLite first, fallback to CSV
            'create_visualizations': True
        }
        
    def run_pipeline(self) -> bool:
        """
        Run the complete weather analysis pipeline
        
        Returns:
            bool: True if pipeline completed successfully
        """
        self.start_time = datetime.now()
        logger.info("=" * 60)
        logger.info("WEATHER TREND ANALYSIS PIPELINE STARTED")
        logger.info("=" * 60)
        logger.info(f"Start time: {self.start_time}")
        
        try:
            # Step 1: Extract weather data
            if not self._run_extract_step():
                logger.error("Pipeline failed at extraction step")
                return False
                
            # Step 2: Load data into SQLite database
            if not self._run_load_step():
                logger.error("Pipeline failed at load step")
                return False
                
            # Step 3: Transform data using PySpark
            if not self._run_transform_step():
                logger.error("Pipeline failed at transform step")
                return False
                
            # Step 4: Create visualizations
            if self.config['create_visualizations']:
                if not self._run_visualize_step():
                    logger.error("Pipeline failed at visualization step")
                    return False
            else:
                logger.info("Skipping visualization step (disabled in config)")
                
            # Pipeline completed successfully
            self._print_success_summary()
            return True
            
        except Exception as e:
            logger.error(f"Pipeline failed with unexpected error: {e}")
            import traceback
            traceback.print_exc()
            return False
            
        finally:
            self._cleanup()
            
    def _run_extract_step(self) -> bool:
        """
        Run the data extraction step
        
        Returns:
            bool: True if extraction successful
        """
        logger.info("\n" + "▶" * 3 + " STEP 1: DATA EXTRACTION " + "▶" * 3)
        logger.info("Extracting weather data from OpenWeather API...")
        
        start_time = time.time()
        
        try:
            success = extract_weather_data(
                api_key=self.config['api_key'],
                cities=self.config['cities'],
                output_file=self.config['raw_data_file']
            )
            
            elapsed_time = time.time() - start_time
            
            if success:
                logger.info(f"✅ Data extraction completed successfully in {elapsed_time:.2f} seconds")
                self.results['extract'] = True
                
                # Verify output file exists
                if os.path.exists(self.config['raw_data_file']):
                    file_size = os.path.getsize(self.config['raw_data_file'])
                    logger.info(f"Raw data file size: {file_size} bytes")
                else:
                    logger.warning("Raw data file not found after extraction")
                    
                return True
            else:
                logger.error(f"❌ Data extraction failed after {elapsed_time:.2f} seconds")
                return False
                
        except Exception as e:
            logger.error(f"Data extraction step failed: {e}")
            return False
            
    def _run_load_step(self) -> bool:
        """
        Run the data loading step
        
        Returns:
            bool: True if loading successful
        """
        logger.info("\n" + "▶" * 3 + " STEP 2: DATA LOADING " + "▶" * 3)
        logger.info("Loading weather data into SQLite database...")
        
        start_time = time.time()
        
        try:
            success = load_weather_data(
                csv_file=self.config['raw_data_file'],
                db_file=self.config['database_file']
            )
            
            elapsed_time = time.time() - start_time
            
            if success:
                logger.info(f"✅ Data loading completed successfully in {elapsed_time:.2f} seconds")
                self.results['load'] = True
                
                # Verify database file exists
                if os.path.exists(self.config['database_file']):
                    file_size = os.path.getsize(self.config['database_file'])
                    logger.info(f"Database file size: {file_size} bytes")
                else:
                    logger.warning("Database file not found after loading")
                    
                return True
            else:
                logger.error(f"❌ Data loading failed after {elapsed_time:.2f} seconds")
                return False
                
        except Exception as e:
            logger.error(f"Data loading step failed: {e}")
            return False
            
    def _run_transform_step(self) -> bool:
        """
        Run the data transformation step
        
        Returns:
            bool: True if transformation successful
        """
        logger.info("\n" + "▶" * 3 + " STEP 3: DATA TRANSFORMATION " + "▶" * 3)
        logger.info("Transforming weather data using PySpark...")
        
        start_time = time.time()
        
        try:
            # Determine input source
            input_source = "sqlite" if self.config['use_sqlite_for_transform'] else "csv"
            
            success = transform_weather_data(
                input_source=input_source,
                csv_path=self.config['raw_data_file'],
                db_path=self.config['database_file'],
                output_dir=self.config['processed_data_dir']
            )
            
            elapsed_time = time.time() - start_time
            
            if success:
                logger.info(f"✅ Data transformation completed successfully in {elapsed_time:.2f} seconds")
                self.results['transform'] = True
                
                # Verify processed files exist
                processed_files = [
                    'weekly_trends.csv',
                    'monthly_trends.csv',
                    'city_summary.csv'
                ]
                
                for filename in processed_files:
                    filepath = os.path.join(self.config['processed_data_dir'], filename)
                    if os.path.exists(filepath):
                        file_size = os.path.getsize(filepath)
                        logger.info(f"Created {filename}: {file_size} bytes")
                    else:
                        logger.warning(f"Processed file not found: {filename}")
                        
                return True
            else:
                logger.error(f"❌ Data transformation failed after {elapsed_time:.2f} seconds")
                return False
                
        except Exception as e:
            logger.error(f"Data transformation step failed: {e}")
            return False
            
    def _run_visualize_step(self) -> bool:
        """
        Run the data visualization step
        
        Returns:
            bool: True if visualization successful
        """
        logger.info("\n" + "▶" * 3 + " STEP 4: DATA VISUALIZATION " + "▶" * 3)
        logger.info("Creating weather data visualizations...")
        
        start_time = time.time()
        
        try:
            success = visualize_weather_data(
                data_dir=self.config['processed_data_dir'],
                output_dir=self.config['reports_dir']
            )
            
            elapsed_time = time.time() - start_time
            
            if success:
                logger.info(f"✅ Data visualization completed successfully in {elapsed_time:.2f} seconds")
                self.results['visualize'] = True
                
                # Verify visualization files exist
                visualization_files = [
                    'temperature_trends_by_city.png',
                    'rainfall_analysis.png',
                    'humidity_trends.png',
                    'weather_dashboard.png'
                ]
                
                for filename in visualization_files:
                    filepath = os.path.join(self.config['reports_dir'], filename)
                    if os.path.exists(filepath):
                        file_size = os.path.getsize(filepath)
                        logger.info(f"Created {filename}: {file_size} bytes")
                    else:
                        logger.warning(f"Visualization file not found: {filename}")
                        
                return True
            else:
                logger.error(f"❌ Data visualization failed after {elapsed_time:.2f} seconds")
                return False
                
        except Exception as e:
            logger.error(f"Data visualization step failed: {e}")
            return False
            
    def _print_success_summary(self):
        """
        Print pipeline success summary
        """
        end_time = datetime.now()
        total_duration = end_time - self.start_time
        
        logger.info("\n" + "=" * 60)
        logger.info("WEATHER TREND ANALYSIS PIPELINE COMPLETED")
        logger.info("=" * 60)
        logger.info(f"Start time: {self.start_time}")
        logger.info(f"End time: {end_time}")
        logger.info(f"Total duration: {total_duration}")
        
        print("\n🎉 PIPELINE EXECUTION SUMMARY 🎉")
        print("=" * 50)
        
        # Step results
        steps = [
            ("Data Extraction", self.results['extract']),
            ("Data Loading", self.results['load']),
            ("Data Transformation", self.results['transform']),
            ("Data Visualization", self.results['visualize'])
        ]
        
        for step_name, success in steps:
            status = "✅ SUCCESS" if success else "❌ FAILED"
            print(f"{step_name:<20} {status}")
            
        print("\n📊 OUTPUT FILES CREATED:")
        print("-" * 30)
        
        # List output files
        outputs = [
            ("Raw Weather Data", self.config['raw_data_file']),
            ("SQLite Database", self.config['database_file']),
            ("Weekly Trends", os.path.join(self.config['processed_data_dir'], 'weekly_trends.csv')),
            ("Monthly Trends", os.path.join(self.config['processed_data_dir'], 'monthly_trends.csv')),
            ("City Summary", os.path.join(self.config['processed_data_dir'], 'city_summary.csv')),
        ]
        
        if self.results['visualize']:
            outputs.extend([
                ("Temperature Trends", os.path.join(self.config['reports_dir'], 'temperature_trends_by_city.png')),
                ("Rainfall Analysis", os.path.join(self.config['reports_dir'], 'rainfall_analysis.png')),
                ("Humidity Trends", os.path.join(self.config['reports_dir'], 'humidity_trends.png')),
                ("Weather Dashboard", os.path.join(self.config['reports_dir'], 'weather_dashboard.png')),
            ])
        
        for desc, filepath in outputs:
            exists = "✓" if os.path.exists(filepath) else "✗"
            print(f"{exists} {desc}: {filepath}")
            
        print(f"\n⏱️  Total execution time: {total_duration}")
        print(f"📋 Log file: weather_analysis.log")
        
        # Usage instructions
        print(f"\n📖 NEXT STEPS:")
        print("1. Check the 'reports/' folder for weather visualizations")
        print("2. Explore the SQLite database 'weather.db' for custom queries")
        print("3. Use processed CSV files in 'data/processed/' for further analysis")
        print("4. Review 'weather_analysis.log' for detailed execution logs")
        
    def _cleanup(self):
        """
        Perform any necessary cleanup
        """
        logger.info("Pipeline cleanup completed")

def main():
    """
    Main function to run the weather analysis pipeline
    """
    print("🌤️  Weather Trend Analysis Pipeline")
    print("=" * 40)
    
    # Check for API key
    api_key = os.getenv('OPENWEATHER_API_KEY')
    if not api_key or api_key == 'your_api_key_here':
        print("\n⚠️  WARNING: OpenWeather API key not found!")
        print("Please set your API key in one of these ways:")
        print("1. Set environment variable: OPENWEATHER_API_KEY=your_key")
        print("2. Create a .env file with: OPENWEATHER_API_KEY=your_key")
        print("3. Get a free API key from: https://openweathermap.org/api")
        print("\nThe pipeline will use a placeholder key and may fail at extraction step.")
        print("Press Enter to continue anyway, or Ctrl+C to exit...")
        input()
    
    # Initialize and run pipeline
    pipeline = WeatherAnalysisPipeline()
    success = pipeline.run_pipeline()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()