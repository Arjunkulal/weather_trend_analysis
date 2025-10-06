"""
Visualization Module - visualize.py
Creates weather trend visualizations using matplotlib and seaborn
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import logging
from typing import Optional, List, Dict, Tuple
from datetime import datetime
import warnings

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Set matplotlib and seaborn style
plt.style.use('default')
sns.set_palette("husl")

class WeatherVisualizer:
    """
    Weather data visualizer using matplotlib and seaborn
    """
    
    def __init__(self, output_dir: str = "reports"):
        """
        Initialize the WeatherVisualizer
        
        Args:
            output_dir (str): Directory to save visualization files
        """
        self.output_dir = output_dir
        self.weekly_data = None
        self.monthly_data = None
        self.city_data = None
        
        # Create output directory
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Set up matplotlib configuration
        plt.rcParams['figure.figsize'] = (12, 8)
        plt.rcParams['font.size'] = 10
        plt.rcParams['axes.titlesize'] = 14
        plt.rcParams['axes.labelsize'] = 12
        plt.rcParams['xtick.labelsize'] = 10
        plt.rcParams['ytick.labelsize'] = 10
        plt.rcParams['legend.fontsize'] = 10
        
    def load_processed_data(self, data_dir: str = None) -> bool:
        """
        Load processed weather data from CSV files
        
        Args:
            data_dir (str): Directory containing processed CSV files
            
        Returns:
            bool: True if data loaded successfully
        """
        if data_dir is None:
            data_dir = os.path.join('data', 'processed')
            
        try:
            # File paths
            weekly_file = os.path.join(data_dir, 'weekly_trends.csv')
            monthly_file = os.path.join(data_dir, 'monthly_trends.csv')
            city_file = os.path.join(data_dir, 'city_summary.csv')
            
            # Load data if files exist
            if os.path.exists(weekly_file):
                self.weekly_data = pd.read_csv(weekly_file)
                logger.info(f"Loaded weekly trends data: {len(self.weekly_data)} records")
                
            if os.path.exists(monthly_file):
                self.monthly_data = pd.read_csv(monthly_file)
                logger.info(f"Loaded monthly trends data: {len(self.monthly_data)} records")
                
            if os.path.exists(city_file):
                self.city_data = pd.read_csv(city_file)
                logger.info(f"Loaded city summary data: {len(self.city_data)} records")
                
            # Check if at least one dataset was loaded
            if all(data is None for data in [self.weekly_data, self.monthly_data, self.city_data]):
                logger.error(f"No processed data files found in {data_dir}")
                return False
                
            return True
            
        except Exception as e:
            logger.error(f"Failed to load processed data: {e}")
            return False
            
    def plot_temperature_trends_by_city(self) -> bool:
        """
        Create temperature trend plots by city
        
        Returns:
            bool: True if plots created successfully
        """
        try:
            if self.monthly_data is None:
                logger.warning("No monthly data available for temperature trends")
                return False
                
            logger.info("Creating temperature trend plots by city...")
            
            # Create figure with subplots
            fig, axes = plt.subplots(2, 2, figsize=(16, 12))
            fig.suptitle('Weather Temperature Trends by City', fontsize=16, fontweight='bold')
            
            # 1. Monthly average temperature by city (line plot)
            ax1 = axes[0, 0]
            cities = self.monthly_data['city'].unique()[:8]  # Limit to 8 cities for readability
            
            for city in cities:
                city_data = self.monthly_data[self.monthly_data['city'] == city]
                ax1.plot(city_data['year_month'], city_data['avg_temperature'], 
                        marker='o', linewidth=2, label=city)
            
            ax1.set_title('Monthly Average Temperature by City')
            ax1.set_xlabel('Month')
            ax1.set_ylabel('Temperature (°C)')
            ax1.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
            ax1.grid(True, alpha=0.3)
            ax1.tick_params(axis='x', rotation=45)
            
            # 2. Temperature distribution by city (box plot)
            ax2 = axes[0, 1]
            temp_data_for_box = []
            city_labels = []
            
            for city in cities:
                city_temps = self.monthly_data[self.monthly_data['city'] == city]['avg_temperature']
                temp_data_for_box.append(city_temps)
                city_labels.append(city)
            
            ax2.boxplot(temp_data_for_box, labels=city_labels)
            ax2.set_title('Temperature Distribution by City')
            ax2.set_xlabel('City')
            ax2.set_ylabel('Temperature (°C)')
            ax2.tick_params(axis='x', rotation=45)
            ax2.grid(True, alpha=0.3)
            
            # 3. Temperature range (max-min) by city
            ax3 = axes[1, 0]
            if self.city_data is not None:
                city_summary = self.city_data.head(10)
                temp_range = city_summary['max_temperature'] - city_summary['min_temperature']
                
                bars = ax3.bar(city_summary['city'], temp_range, 
                              color=plt.cm.viridis(temp_range / temp_range.max()))
                ax3.set_title('Temperature Range by City (Max - Min)')
                ax3.set_xlabel('City')
                ax3.set_ylabel('Temperature Range (°C)')
                ax3.tick_params(axis='x', rotation=45)
                ax3.grid(True, alpha=0.3, axis='y')
                
                # Add value labels on bars
                for bar, value in zip(bars, temp_range):
                    ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                            f'{value:.1f}°C', ha='center', va='bottom', fontsize=9)
            
            # 4. Average temperature heatmap by city and month
            ax4 = axes[1, 1]
            if len(self.monthly_data) > 0:
                # Create pivot table for heatmap
                pivot_data = self.monthly_data.pivot_table(
                    values='avg_temperature', 
                    index='city', 
                    columns='year_month', 
                    aggfunc='mean'
                )
                
                sns.heatmap(pivot_data, annot=True, fmt='.1f', cmap='coolwarm', 
                           ax=ax4, cbar_kws={'label': 'Temperature (°C)'})
                ax4.set_title('Temperature Heatmap: City vs Month')
                ax4.set_xlabel('Month')
                ax4.set_ylabel('City')
            
            plt.tight_layout()
            
            # Save plot
            output_file = os.path.join(self.output_dir, 'temperature_trends_by_city.png')
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            plt.close()
            
            logger.info(f"Temperature trend plots saved to {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create temperature trend plots: {e}")
            return False
            
    def plot_rainfall_analysis(self) -> bool:
        """
        Create rainfall analysis plots
        
        Returns:
            bool: True if plots created successfully
        """
        try:
            if self.monthly_data is None:
                logger.warning("No monthly data available for rainfall analysis")
                return False
                
            logger.info("Creating rainfall analysis plots...")
            
            fig, axes = plt.subplots(2, 2, figsize=(16, 12))
            fig.suptitle('Weather Rainfall Analysis', fontsize=16, fontweight='bold')
            
            # 1. Monthly total rainfall by city
            ax1 = axes[0, 0]
            cities = self.monthly_data['city'].unique()[:8]
            
            for city in cities:
                city_data = self.monthly_data[self.monthly_data['city'] == city]
                ax1.bar(city_data['year_month'], city_data['total_rainfall'], 
                       alpha=0.7, label=city)
            
            ax1.set_title('Monthly Total Rainfall by City')
            ax1.set_xlabel('Month')
            ax1.set_ylabel('Rainfall (mm)')
            ax1.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
            ax1.tick_params(axis='x', rotation=45)
            ax1.grid(True, alpha=0.3, axis='y')
            
            # 2. Total rainfall by city (bar chart)
            ax2 = axes[0, 1]
            if self.city_data is not None:
                city_rainfall = self.city_data.sort_values('total_rainfall', ascending=False).head(10)
                bars = ax2.bar(city_rainfall['city'], city_rainfall['total_rainfall'],
                              color=plt.cm.Blues(city_rainfall['total_rainfall'] / city_rainfall['total_rainfall'].max()))
                ax2.set_title('Total Rainfall by City')
                ax2.set_xlabel('City')
                ax2.set_ylabel('Total Rainfall (mm)')
                ax2.tick_params(axis='x', rotation=45)
                ax2.grid(True, alpha=0.3, axis='y')
                
                # Add value labels
                for bar, value in zip(bars, city_rainfall['total_rainfall']):
                    ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                            f'{value:.1f}mm', ha='center', va='bottom', fontsize=9)
            
            # 3. Rainfall vs Temperature scatter plot
            ax3 = axes[1, 0]
            if self.city_data is not None:
                scatter = ax3.scatter(self.city_data['avg_temperature'], self.city_data['total_rainfall'],
                                    s=100, alpha=0.7, c=self.city_data['avg_humidity'], 
                                    cmap='viridis')
                ax3.set_title('Rainfall vs Temperature (Color: Humidity)')
                ax3.set_xlabel('Average Temperature (°C)')
                ax3.set_ylabel('Total Rainfall (mm)')
                ax3.grid(True, alpha=0.3)
                
                # Add colorbar
                cbar = plt.colorbar(scatter, ax=ax3)
                cbar.set_label('Average Humidity (%)')
                
                # Add city labels for interesting points
                for _, row in self.city_data.iterrows():
                    ax3.annotate(row['city'], (row['avg_temperature'], row['total_rainfall']),
                               xytext=(5, 5), textcoords='offset points', fontsize=8, alpha=0.8)
            
            # 4. Rainfall distribution histogram
            ax4 = axes[1, 1]
            if len(self.monthly_data) > 0:
                rainfall_data = self.monthly_data['total_rainfall']
                ax4.hist(rainfall_data, bins=20, edgecolor='black', alpha=0.7, color='skyblue')
                ax4.axvline(rainfall_data.mean(), color='red', linestyle='--', 
                           label=f'Mean: {rainfall_data.mean():.1f}mm')
                ax4.axvline(rainfall_data.median(), color='orange', linestyle='--',
                           label=f'Median: {rainfall_data.median():.1f}mm')
                ax4.set_title('Distribution of Monthly Rainfall')
                ax4.set_xlabel('Rainfall (mm)')
                ax4.set_ylabel('Frequency')
                ax4.legend()
                ax4.grid(True, alpha=0.3)
            
            plt.tight_layout()
            
            # Save plot
            output_file = os.path.join(self.output_dir, 'rainfall_analysis.png')
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            plt.close()
            
            logger.info(f"Rainfall analysis plots saved to {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create rainfall analysis plots: {e}")
            return False
            
    def plot_humidity_trends(self) -> bool:
        """
        Create humidity trend analysis plots
        
        Returns:
            bool: True if plots created successfully
        """
        try:
            logger.info("Creating humidity trend plots...")
            
            fig, axes = plt.subplots(2, 2, figsize=(16, 12))
            fig.suptitle('Weather Humidity Trends Analysis', fontsize=16, fontweight='bold')
            
            # 1. Monthly humidity trends by city
            ax1 = axes[0, 0]
            if self.monthly_data is not None:
                cities = self.monthly_data['city'].unique()[:6]
                
                for city in cities:
                    city_data = self.monthly_data[self.monthly_data['city'] == city]
                    ax1.plot(city_data['year_month'], city_data['avg_humidity'],
                           marker='s', linewidth=2, label=city)
                
                ax1.set_title('Monthly Average Humidity by City')
                ax1.set_xlabel('Month')
                ax1.set_ylabel('Humidity (%)')
                ax1.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
                ax1.grid(True, alpha=0.3)
                ax1.tick_params(axis='x', rotation=45)
            
            # 2. Humidity statistics by city
            ax2 = axes[0, 1]
            if self.city_data is not None:
                city_humidity = self.city_data.sort_values('avg_humidity', ascending=False).head(10)
                
                x_pos = range(len(city_humidity))
                ax2.bar(x_pos, city_humidity['avg_humidity'], alpha=0.7, color='lightblue', label='Average')
                ax2.scatter(x_pos, city_humidity['max_humidity'], color='red', s=50, label='Maximum', zorder=5)
                ax2.scatter(x_pos, city_humidity['min_humidity'], color='blue', s=50, label='Minimum', zorder=5)
                
                ax2.set_title('Humidity Statistics by City')
                ax2.set_xlabel('City')
                ax2.set_ylabel('Humidity (%)')
                ax2.set_xticks(x_pos)
                ax2.set_xticklabels(city_humidity['city'], rotation=45)
                ax2.legend()
                ax2.grid(True, alpha=0.3, axis='y')
            
            # 3. Humidity vs Temperature correlation
            ax3 = axes[1, 0]
            if self.city_data is not None:
                scatter = ax3.scatter(self.city_data['avg_temperature'], self.city_data['avg_humidity'],
                                    s=self.city_data['total_rainfall']*2, alpha=0.6,
                                    c=self.city_data['avg_wind_speed'], cmap='plasma')
                ax3.set_title('Humidity vs Temperature\n(Size: Rainfall, Color: Wind Speed)')
                ax3.set_xlabel('Average Temperature (°C)')
                ax3.set_ylabel('Average Humidity (%)')
                ax3.grid(True, alpha=0.3)
                
                # Add colorbar
                cbar = plt.colorbar(scatter, ax=ax3)
                cbar.set_label('Wind Speed (m/s)')
                
                # Add trend line
                z = np.polyfit(self.city_data['avg_temperature'], self.city_data['avg_humidity'], 1)
                p = np.poly1d(z)
                ax3.plot(self.city_data['avg_temperature'], p(self.city_data['avg_temperature']),
                        "--", alpha=0.8, color='red', linewidth=2)
            
            # 4. Weekly humidity variation
            ax4 = axes[1, 1]
            if self.weekly_data is not None and len(self.weekly_data) > 0:
                # Create box plot for humidity by week (if we have multiple weeks)
                weeks = sorted(self.weekly_data['week'].unique())
                if len(weeks) > 1:
                    humidity_by_week = [self.weekly_data[self.weekly_data['week'] == week]['avg_humidity'] 
                                      for week in weeks[:10]]  # Limit to 10 weeks
                    ax4.boxplot(humidity_by_week, labels=weeks[:10])
                    ax4.set_title('Weekly Humidity Distribution')
                    ax4.set_xlabel('Week Number')
                    ax4.set_ylabel('Humidity (%)')
                else:
                    # If only one week, show humidity by city
                    cities = self.weekly_data['city'].unique()[:8]
                    humidity_values = [self.weekly_data[self.weekly_data['city'] == city]['avg_humidity'].iloc[0]
                                     for city in cities]
                    ax4.bar(cities, humidity_values, color='lightgreen', alpha=0.7)
                    ax4.set_title('Average Humidity by City (Current Week)')
                    ax4.set_xlabel('City')
                    ax4.set_ylabel('Humidity (%)')
                    ax4.tick_params(axis='x', rotation=45)
                
                ax4.grid(True, alpha=0.3)
            
            plt.tight_layout()
            
            # Save plot
            output_file = os.path.join(self.output_dir, 'humidity_trends.png')
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            plt.close()
            
            logger.info(f"Humidity trend plots saved to {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create humidity trend plots: {e}")
            return False
            
    def create_comprehensive_dashboard(self) -> bool:
        """
        Create a comprehensive weather dashboard
        
        Returns:
            bool: True if dashboard created successfully
        """
        try:
            logger.info("Creating comprehensive weather dashboard...")
            
            fig = plt.figure(figsize=(20, 12))
            gs = fig.add_gridspec(3, 4, hspace=0.3, wspace=0.3)
            
            fig.suptitle('Weather Analysis Dashboard', fontsize=20, fontweight='bold')
            
            if self.city_data is not None:
                # 1. Top cities by temperature
                ax1 = fig.add_subplot(gs[0, 0])
                top_temp_cities = self.city_data.nlargest(8, 'avg_temperature')
                ax1.barh(top_temp_cities['city'], top_temp_cities['avg_temperature'], color='orangered')
                ax1.set_title('Warmest Cities')
                ax1.set_xlabel('Avg Temperature (°C)')
                
                # 2. Top cities by rainfall
                ax2 = fig.add_subplot(gs[0, 1])
                top_rain_cities = self.city_data.nlargest(8, 'total_rainfall')
                ax2.barh(top_rain_cities['city'], top_rain_cities['total_rainfall'], color='steelblue')
                ax2.set_title('Rainiest Cities')
                ax2.set_xlabel('Total Rainfall (mm)')
                
                # 3. Humidity distribution
                ax3 = fig.add_subplot(gs[0, 2])
                ax3.hist(self.city_data['avg_humidity'], bins=15, color='lightgreen', alpha=0.7, edgecolor='black')
                ax3.set_title('Humidity Distribution')
                ax3.set_xlabel('Average Humidity (%)')
                ax3.set_ylabel('Number of Cities')
                
                # 4. Wind speed analysis
                ax4 = fig.add_subplot(gs[0, 3])
                windiest_cities = self.city_data.nlargest(8, 'avg_wind_speed')
                ax4.bar(range(len(windiest_cities)), windiest_cities['avg_wind_speed'], color='gray')
                ax4.set_title('Windiest Cities')
                ax4.set_ylabel('Avg Wind Speed (m/s)')
                ax4.set_xticks(range(len(windiest_cities)))
                ax4.set_xticklabels(windiest_cities['city'], rotation=45)
            
            # 5. Temperature vs Humidity scatter (large plot)
            if self.city_data is not None:
                ax5 = fig.add_subplot(gs[1, :2])
                scatter = ax5.scatter(self.city_data['avg_temperature'], self.city_data['avg_humidity'],
                                    s=self.city_data['total_rainfall']*3, alpha=0.6,
                                    c=self.city_data['avg_wind_speed'], cmap='viridis')
                ax5.set_title('Climate Relationship: Temperature vs Humidity\n(Size: Rainfall, Color: Wind Speed)')
                ax5.set_xlabel('Average Temperature (°C)')
                ax5.set_ylabel('Average Humidity (%)')
                ax5.grid(True, alpha=0.3)
                
                # Add city labels for extreme points
                for _, row in self.city_data.iterrows():
                    if (row['avg_temperature'] > self.city_data['avg_temperature'].quantile(0.8) or
                        row['avg_temperature'] < self.city_data['avg_temperature'].quantile(0.2) or
                        row['total_rainfall'] > self.city_data['total_rainfall'].quantile(0.8)):
                        ax5.annotate(row['city'], (row['avg_temperature'], row['avg_humidity']),
                                   xytext=(5, 5), textcoords='offset points', fontsize=8)
                
                cbar = plt.colorbar(scatter, ax=ax5)
                cbar.set_label('Wind Speed (m/s)')
            
            # 6. Monthly trends (if available)
            if self.monthly_data is not None:
                ax6 = fig.add_subplot(gs[1, 2:])
                top_cities = self.city_data.nlargest(5, 'avg_temperature')['city'].tolist()
                
                for city in top_cities:
                    city_data = self.monthly_data[self.monthly_data['city'] == city]
                    if len(city_data) > 0:
                        ax6.plot(city_data['year_month'], city_data['avg_temperature'],
                               marker='o', linewidth=2, label=city)
                
                ax6.set_title('Temperature Trends (Top 5 Warmest Cities)')
                ax6.set_xlabel('Month')
                ax6.set_ylabel('Temperature (°C)')
                ax6.legend()
                ax6.grid(True, alpha=0.3)
                ax6.tick_params(axis='x', rotation=45)
            
            # 7. Summary statistics table
            ax7 = fig.add_subplot(gs[2, :])
            ax7.axis('off')
            
            if self.city_data is not None:
                stats_data = [
                    ['Metric', 'Value'],
                    ['Total Cities Analyzed', f"{len(self.city_data)}"],
                    ['Avg Global Temperature', f"{self.city_data['avg_temperature'].mean():.1f}°C"],
                    ['Temperature Range', f"{self.city_data['min_temperature'].min():.1f}°C to {self.city_data['max_temperature'].max():.1f}°C"],
                    ['Avg Global Humidity', f"{self.city_data['avg_humidity'].mean():.1f}%"],
                    ['Total Rainfall (All Cities)', f"{self.city_data['total_rainfall'].sum():.1f}mm"],
                    ['Avg Wind Speed', f"{self.city_data['avg_wind_speed'].mean():.1f} m/s"],
                    ['Driest City', f"{self.city_data.loc[self.city_data['total_rainfall'].idxmin(), 'city']} ({self.city_data['total_rainfall'].min():.1f}mm)"],
                    ['Wettest City', f"{self.city_data.loc[self.city_data['total_rainfall'].idxmax(), 'city']} ({self.city_data['total_rainfall'].max():.1f}mm)"],
                ]
                
                table = ax7.table(cellText=stats_data[1:], colLabels=stats_data[0],
                                cellLoc='center', loc='center', bbox=[0.2, 0.3, 0.6, 0.4])
                table.auto_set_font_size(False)
                table.set_fontsize(10)
                table.scale(1, 2)
                
                # Style the table
                for i in range(len(stats_data)):
                    for j in range(2):
                        cell = table[(i, j)]
                        if i == 0:  # Header row
                            cell.set_facecolor('#4CAF50')
                            cell.set_text_props(weight='bold', color='white')
                        else:
                            cell.set_facecolor('#f0f0f0' if i % 2 == 0 else 'white')
            
            # Save dashboard
            output_file = os.path.join(self.output_dir, 'weather_dashboard.png')
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            plt.close()
            
            logger.info(f"Comprehensive dashboard saved to {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create comprehensive dashboard: {e}")
            import traceback
            traceback.print_exc()
            return False

def visualize_weather_data(data_dir: str = None, output_dir: str = None) -> bool:
    """
    Main function to create weather data visualizations
    
    Args:
        data_dir (str): Directory containing processed data
        output_dir (str): Directory to save visualizations
        
    Returns:
        bool: True if visualization successful
    """
    # Default values
    if data_dir is None:
        data_dir = os.path.join('data', 'processed')
        
    if output_dir is None:
        output_dir = 'reports'
    
    # Initialize visualizer
    visualizer = WeatherVisualizer(output_dir)
    
    try:
        # Load processed data
        if not visualizer.load_processed_data(data_dir):
            return False
            
        logger.info("Creating weather visualizations...")
        
        # Create visualizations
        success_count = 0
        total_plots = 4
        
        if visualizer.plot_temperature_trends_by_city():
            success_count += 1
            
        if visualizer.plot_rainfall_analysis():
            success_count += 1
            
        if visualizer.plot_humidity_trends():
            success_count += 1
            
        if visualizer.create_comprehensive_dashboard():
            success_count += 1
        
        logger.info(f"Successfully created {success_count}/{total_plots} visualization sets")
        
        if success_count > 0:
            print(f"\n✅ Weather visualizations completed!")
            print(f"Created {success_count} visualization files in '{output_dir}' directory:")
            print("  - temperature_trends_by_city.png")
            print("  - rainfall_analysis.png")
            print("  - humidity_trends.png")
            print("  - weather_dashboard.png")
            return True
        else:
            logger.error("Failed to create any visualizations")
            return False
            
    except Exception as e:
        logger.error(f"Weather visualization failed: {e}")
        return False

# Add numpy import for trend line
import numpy as np

if __name__ == "__main__":
    print("Weather Data Visualization Module")
    print("=" * 40)
    
    success = visualize_weather_data()
    
    if success:
        print("\n✅ Weather data visualization completed successfully!")
        print("Check the 'reports/' directory for the visualization files.")
    else:
        print("\n❌ Weather data visualization failed!")
        print("Please check if the processed data files exist.")