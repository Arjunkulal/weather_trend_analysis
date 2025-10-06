# Weather Trend Analysis with CSV + SQL + PySpark

A complete end-to-end data pipeline that fetches daily weather data from the OpenWeather API, stores it in CSV and SQLite database, processes it using PySpark, and creates comprehensive visualizations.

## 🌟 Features

- **Data Extraction**: Fetch weather data from OpenWeather API with error handling
- **SQL Integration**: Store data in SQLite database with example analytical queries
- **Big Data Processing**: Use PySpark for scalable data transformation and trend analysis
- **Rich Visualizations**: Generate multiple charts and a comprehensive dashboard
- **End-to-End Pipeline**: Automated workflow from data extraction to visualization

## 📁 Project Structure

```
weather_trend_analysis/
├── data/
│   ├── raw/                    # Raw weather data (CSV)
│   └── processed/              # Processed data (CSV files from PySpark)
├── reports/                    # Generated visualizations (PNG files)
├── src/                        # Source code modules
│   ├── extract.py             # Data extraction from API
│   ├── load.py                # SQL database integration
│   ├── transform.py           # PySpark data transformation
│   └── visualize.py           # Data visualization
├── requirements.txt           # Python dependencies
├── main.py                   # Main pipeline orchestrator
├── weather.db               # SQLite database (created after running)
├── weather_analysis.log    # Execution log (created after running)
└── README.md               # This file
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- Java 8 or higher (required for PySpark)
- OpenWeather API key (free from [openweathermap.org](https://openweathermap.org/api))

### Installation

1. **Clone/Download the project:**
   ```bash
   cd weather_trend_analysis
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up your OpenWeather API key:**
   
   **Option 1 - Environment Variable (Recommended):**
   ```bash
   # Windows (PowerShell)
   $env:OPENWEATHER_API_KEY="your_actual_api_key_here"
   
   # Windows (Command Prompt)
   set OPENWEATHER_API_KEY=your_actual_api_key_here
   
   # Linux/Mac
   export OPENWEATHER_API_KEY="your_actual_api_key_here"
   ```
   
   **Option 2 - Create .env file:**
   ```bash
   echo "OPENWEATHER_API_KEY=your_actual_api_key_here" > .env
   ```

4. **Run the complete pipeline:**
   ```bash
   python main.py
   ```

## 📊 Pipeline Steps

### Step 1: Data Extraction (`extract.py`)
- Fetches weather data from OpenWeather API for 10 major cities
- Retrieves: city, date, temperature, humidity, rainfall, wind_speed
- Handles API errors and rate limiting
- Saves raw data to `data/raw/weather_raw.csv`

### Step 2: SQL Integration (`load.py`)
- Creates SQLite database `weather.db`
- Creates optimized weather table with indexes
- Loads CSV data into database
- Runs example analytical queries:
  - Average temperature per city
  - Total rainfall per month
  - Max/min humidity statistics
  - Windiest cities analysis

### Step 3: Data Transformation (`transform.py`)
- Initializes PySpark session for big data processing
- Reads data from SQLite or CSV
- Handles missing values and data cleaning
- Computes trends:
  - **Weekly trends**: Average temperature, total rainfall, average humidity per city
  - **Monthly trends**: Comprehensive monthly statistics
  - **City summaries**: Overall statistics per city
- Saves processed data to `data/processed/` directory

### Step 4: Visualization (`visualize.py`)
- Creates multiple visualization sets:
  - **Temperature Trends**: Line charts, box plots, heatmaps
  - **Rainfall Analysis**: Bar charts, scatter plots, distributions
  - **Humidity Trends**: Time series, correlation analysis
  - **Comprehensive Dashboard**: Multi-panel overview with statistics

## 🔧 Individual Module Usage

You can also run individual modules for specific tasks:

### Extract Weather Data Only
```python
from src.extract import extract_weather_data

# Extract data for custom cities
cities = ['Paris', 'London', 'Tokyo']
extract_weather_data(
    api_key='your_api_key',
    cities=cities,
    output_file='custom_weather.csv'
)
```

### SQL Analysis Only
```python
from src.load import load_weather_data

# Load existing CSV into database
load_weather_data(
    csv_file='data/raw/weather_raw.csv',
    db_file='custom_weather.db'
)
```

### PySpark Transformation Only
```python
from src.transform import transform_weather_data

# Transform existing data
transform_weather_data(
    input_source='csv',  # or 'sqlite'
    csv_path='data/raw/weather_raw.csv',
    output_dir='custom_processed'
)
```

### Visualization Only
```python
from src.visualize import visualize_weather_data

# Create visualizations from processed data
visualize_weather_data(
    data_dir='data/processed',
    output_dir='custom_reports'
)
```

## 📈 Example SQL Queries

The pipeline includes several example queries. You can run custom queries on the SQLite database:

```sql
-- Connect to weather.db and run queries like:

-- 1. Warmest cities
SELECT city, AVG(temperature) as avg_temp 
FROM weather 
GROUP BY city 
ORDER BY avg_temp DESC;

-- 2. Rainfall patterns
SELECT city, SUM(rainfall) as total_rain
FROM weather 
GROUP BY city 
HAVING total_rain > 0
ORDER BY total_rain DESC;

-- 3. Weather correlations
SELECT 
    city,
    AVG(temperature) as avg_temp,
    AVG(humidity) as avg_humidity,
    AVG(wind_speed) as avg_wind
FROM weather 
GROUP BY city;
```

## 🎨 Generated Visualizations

The pipeline creates several visualization files in the `reports/` directory:

1. **temperature_trends_by_city.png**: Temperature analysis across cities
2. **rainfall_analysis.png**: Rainfall patterns and distributions
3. **humidity_trends.png**: Humidity trends and correlations
4. **weather_dashboard.png**: Comprehensive overview dashboard

## ⚙️ Configuration Options

You can customize the pipeline by modifying the configuration in `main.py`:

```python
config = {
    'api_key': 'your_api_key',
    'cities': ['Custom', 'City', 'List'],
    'raw_data_file': 'custom_raw.csv',
    'database_file': 'custom_weather.db',
    'processed_data_dir': 'custom_processed',
    'reports_dir': 'custom_reports',
    'use_sqlite_for_transform': True,
    'create_visualizations': True
}
```

## 🛠️ Troubleshooting

### Common Issues

1. **API Key Error:**
   ```
   Please set your OpenWeather API key in the OPENWEATHER_API_KEY environment variable
   ```
   **Solution**: Set your API key as described in the setup section.

2. **PySpark Java Error:**
   ```
   Java gateway process exited before sending its port number
   ```
   **Solution**: Install Java 8 or higher and ensure it's in your PATH.

3. **Missing Dependencies:**
   ```
   ModuleNotFoundError: No module named 'pyspark'
   ```
   **Solution**: Run `pip install -r requirements.txt`

4. **Permission Errors:**
   ```
   PermissionError: [Errno 13] Permission denied
   ```
   **Solution**: Ensure you have write permissions to the project directory.

### Performance Tips

- For large datasets, increase PySpark memory: `spark.executor.memory=4g`
- For many cities, consider implementing data batching
- Use SSD storage for better I/O performance with SQLite

## 📝 Extending the Project

### Adding New Data Sources
1. Create a new extractor class in `src/extract.py`
2. Implement the same interface as `WeatherExtractor`
3. Update the pipeline configuration

### Adding New Visualizations
1. Add new plot methods to `WeatherVisualizer` class
2. Call them from the `visualize_weather_data()` function
3. Update the file list in the success summary

### Adding New Transformations
1. Add new methods to `WeatherTransformer` class
2. Create additional trend calculations
3. Save results to new CSV files

## 🤝 Contributing

This project is designed to be educational and extensible. Feel free to:

- Add more weather APIs (e.g., WeatherStack, AccuWeather)
- Implement additional data transformations
- Create new visualization types
- Add more sophisticated statistical analysis
- Implement real-time data streaming

## 📄 License

This project is provided as-is for educational purposes. Please respect the OpenWeather API terms of service when using their data.

## 🙏 Acknowledgments

- [OpenWeather API](https://openweathermap.org/api) for weather data
- [Apache Spark](https://spark.apache.org/) for big data processing
- [Matplotlib](https://matplotlib.org/) and [Seaborn](https://seaborn.pydata.org/) for visualizations
- [Pandas](https://pandas.pydata.org/) for data manipulation

---

## 📞 Support

If you encounter any issues or have questions:

1. Check the `weather_analysis.log` file for detailed error messages
2. Verify all dependencies are installed correctly
3. Ensure your API key is valid and has sufficient quota
4. Check that you have the required permissions for file operations

**Happy Weather Analysis! 🌤️📊**