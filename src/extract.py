"""
Data Extraction Module - extract.py
Fetches daily weather data from OpenWeather API and saves to CSV
"""

import requests
import pandas as pd
import os
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class WeatherExtractor:
    """
    Weather data extractor that fetches data from OpenWeather API
    """
    
    def __init__(self, api_key: str, base_url: str = "http://api.openweathermap.org/data/2.5/weather"):
        """
        Initialize the WeatherExtractor
        
        Args:
            api_key (str): OpenWeather API key
            base_url (str): Base URL for OpenWeather API
        """
        self.api_key = api_key
        self.base_url = base_url
        self.session = requests.Session()
        
    def fetch_weather_data(self, city: str, retries: int = 3) -> Optional[Dict]:
        """
        Fetch weather data for a specific city
        
        Args:
            city (str): Name of the city
            retries (int): Number of retry attempts for failed requests
            
        Returns:
            Dict: Weather data or None if failed
        """
        params = {
            'q': city,
            'appid': self.api_key,
            'units': 'metric'  # Get temperature in Celsius
        }
        
        for attempt in range(retries):
            try:
                logger.info(f"Fetching weather data for {city} (attempt {attempt + 1})")
                response = self.session.get(self.base_url, params=params, timeout=10)
                response.raise_for_status()
                
                data = response.json()
                
                # Extract relevant weather information
                weather_data = {
                    'city': city,
                    'date': datetime.now().strftime('%Y-%m-%d'),
                    'temperature': data['main']['temp'],
                    'humidity': data['main']['humidity'],
                    'rainfall': data.get('rain', {}).get('1h', 0),  # Rainfall in last 1h (mm)
                    'wind_speed': data['wind']['speed']
                }
                
                logger.info(f"Successfully fetched data for {city}")
                return weather_data
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request failed for {city} (attempt {attempt + 1}): {e}")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    logger.error(f"Failed to fetch data for {city} after {retries} attempts")
                    
            except KeyError as e:
                logger.error(f"Missing expected data field for {city}: {e}")
                break
                
            except Exception as e:
                logger.error(f"Unexpected error for {city}: {e}")
                break
                
        return None
    
    def fetch_multiple_cities(self, cities: List[str]) -> List[Dict]:
        """
        Fetch weather data for multiple cities
        
        Args:
            cities (List[str]): List of city names
            
        Returns:
            List[Dict]: List of weather data dictionaries
        """
        weather_data = []
        
        for city in cities:
            data = self.fetch_weather_data(city)
            if data:
                weather_data.append(data)
            
            # Add small delay to respect API rate limits
            time.sleep(0.5)
            
        return weather_data
    
    def save_to_csv(self, weather_data: List[Dict], filepath: str) -> bool:
        """
        Save weather data to CSV file
        
        Args:
            weather_data (List[Dict]): List of weather data
            filepath (str): Path to save the CSV file
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if not weather_data:
                logger.warning("No weather data to save")
                return False
                
            # Create DataFrame
            df = pd.DataFrame(weather_data)
            
            # Ensure the directory exists
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            # Save to CSV
            df.to_csv(filepath, index=False)
            logger.info(f"Weather data saved to {filepath}")
            logger.info(f"Saved {len(df)} records")
            
            # Display summary
            print(f"\nData Summary:")
            print(f"Cities: {', '.join(df['city'].unique())}")
            print(f"Date: {df['date'].iloc[0]}")
            print(f"Temperature range: {df['temperature'].min():.1f}°C to {df['temperature'].max():.1f}°C")
            print(f"Average humidity: {df['humidity'].mean():.1f}%")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to save data to CSV: {e}")
            return False

def extract_weather_data(api_key: str = None, cities: List[str] = None, output_file: str = None) -> bool:
    """
    Main function to extract weather data
    
    Args:
        api_key (str): OpenWeather API key
        cities (List[str]): List of cities to fetch data for
        output_file (str): Output CSV file path
        
    Returns:
        bool: True if successful
    """
    # Default values
    if api_key is None:
        api_key = os.getenv('OPENWEATHER_API_KEY', 'your_api_key_here')
        
    if cities is None:
        cities = [
            'New York', 'London', 'Tokyo', 'Paris', 'Sydney',
            'Mumbai', 'São Paulo', 'Cairo', 'Moscow', 'Beijing'
        ]
        
    if output_file is None:
        output_file = os.path.join('data', 'raw', 'weather_raw.csv')
    
    # Validate API key
    if api_key == 'your_api_key_here' or not api_key:
        logger.error("Please set your OpenWeather API key in the OPENWEATHER_API_KEY environment variable")
        logger.error("You can get a free API key from: https://openweathermap.org/api")
        return False
    
    # Initialize extractor
    extractor = WeatherExtractor(api_key)
    
    # Fetch weather data
    logger.info(f"Starting weather data extraction for {len(cities)} cities")
    weather_data = extractor.fetch_multiple_cities(cities)
    
    if not weather_data:
        logger.error("No weather data was successfully fetched")
        return False
    
    # Save to CSV
    success = extractor.save_to_csv(weather_data, output_file)
    
    if success:
        logger.info("Weather data extraction completed successfully!")
    else:
        logger.error("Failed to save weather data")
        
    return success

if __name__ == "__main__":
    # Example usage
    print("Weather Data Extraction Module")
    print("=" * 40)
    
    # You can set your API key as an environment variable:
    # export OPENWEATHER_API_KEY="your_actual_api_key"
    # Or pass it directly to the function
    
    success = extract_weather_data()
    
    if success:
        print("\n✅ Weather data extraction completed successfully!")
        print("Check the 'data/raw/weather_raw.csv' file for the results.")
    else:
        print("\n❌ Weather data extraction failed!")
        print("Please check your API key and internet connection.")