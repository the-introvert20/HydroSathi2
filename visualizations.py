import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from typing import Dict, List, Optional

class DataVisualizer:
    """Creates interactive visualizations for groundwater data"""
    
    def __init__(self, data_handler):
        self.data_handler = data_handler
        
    def create_state_comparison_chart(self, metric: str, year: str = "2024-25", top_n: int = 10) -> go.Figure:
        """Create bar chart comparing states for a specific metric"""
        top_states = self.data_handler.get_top_states(metric, year, top_n)
        
        if not top_states:
            return self.create_empty_chart("No data available for the selected metric")
        
        states, values = zip(*top_states)
        
        # Create color scale based on values
        colors = px.colors.sequential.Blues_r
        
        fig = go.Figure(data=[
            go.Bar(
                x=list(states),
                y=list(values),
                marker_color=colors[0],
                text=[f"{v:.1f}" for v in values],
                textposition='auto',
            )
        ])
        
        fig.update_layout(
            title=f"Top {top_n} States - {metric.title()} ({year})",
            xaxis_title="States",
            yaxis_title=self.get_metric_unit(metric),
            template="plotly_dark",
            height=500,
            xaxis_tickangle=-45
        )
        
        return fig
    
    def create_time_series_chart(self, state: str, metric: str) -> go.Figure:
        """Create time series chart for a state's metric across years"""
        comparison_data = self.data_handler.compare_years(state, metric)
        
        if not comparison_data:
            return self.create_empty_chart(f"No historical data available for {state}")
        
        years = list(comparison_data.keys())
        values = list(comparison_data.values())
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=years,
            y=values,
            mode='lines+markers',
            name=f"{state} - {metric}",
            line=dict(color='#1f77b4', width=3),
            marker=dict(size=8)
        ))
        
        fig.update_layout(
            title=f"{metric.title()} Trend for {state}",
            xaxis_title="Year",
            yaxis_title=self.get_metric_unit(metric),
            template="plotly_dark",
            height=400
        )
        
        return fig
    
    def create_classification_pie_chart(self, year: str = "2024-25") -> go.Figure:
        """Create pie chart showing groundwater classification distribution"""
        if year not in self.data_handler.data_cache:
            return self.create_empty_chart("Data not available for selected year")
        
        df = self.data_handler.data_cache[year]
        
        # Calculate classifications
        classifications = []
        for _, row in df.iterrows():
            stage = row.get('groundwater_extraction_stage_total_percent', None)
            if pd.notna(stage):
                classification = self.data_handler.get_classification(stage)
                classifications.append(classification)
        
        if not classifications:
            return self.create_empty_chart("No classification data available")
        
        # Count classifications
        class_counts = pd.Series(classifications).value_counts()
        
        # Define colors for each classification
        colors = {
            'Safe': '#2E8B57',
            'Semi-Critical': '#FFD700', 
            'Critical': '#FF6347',
            'Over-Exploited': '#DC143C',
            'Unknown': '#808080'
        }
        
        fig = go.Figure(data=[go.Pie(
            labels=class_counts.index,
            values=class_counts.values,
            marker_colors=[colors.get(label, '#808080') for label in class_counts.index],
            textinfo='label+percent',
            textfont_size=12
        )])
        
        fig.update_layout(
            title=f"Groundwater Status Classification Distribution ({year})",
            template="plotly_dark",
            height=500
        )
        
        return fig
    
    def create_state_metrics_dashboard(self, state: str, year: str = "2024-25") -> go.Figure:
        """Create multi-metric dashboard for a specific state"""
        state_data = self.data_handler.get_state_data(state, year)
        
        if state_data is None:
            return self.create_empty_chart(f"No data available for {state}")
        
        # Key metrics to display
        metrics = {
            'Rainfall (mm)': state_data.get('rainfall_total_mm', 0),
            'Recharge (HAM)': state_data.get('annual_groundwater_recharge_total_ham', 0),
            'Extraction (HAM)': state_data.get('total_groundwater_extraction_ham', 0),
            'Availability (HAM)': state_data.get('net_groundwater_availability_future_total_ham', 0)
        }
        
        # Create subplots
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=list(metrics.keys()),
            specs=[[{"type": "indicator"}, {"type": "indicator"}],
                   [{"type": "indicator"}, {"type": "indicator"}]]
        )
        
        positions = [(1,1), (1,2), (2,1), (2,2)]
        colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']
        
        for i, (metric, value) in enumerate(metrics.items()):
            row, col = positions[i]
            fig.add_trace(
                go.Indicator(
                    mode="number",
                    value=value,
                    title={"text": metric},
                    number={'font': {'color': colors[i], 'size': 24}},
                    domain={'row': row-1, 'column': col-1}
                ),
                row=row, col=col
            )
        
        fig.update_layout(
            title=f"Key Metrics for {state} ({year})",
            template="plotly_dark",
            height=600
        )
        
        return fig
    
    def create_india_map_visualization(self, metric: str, year: str = "2024-25") -> go.Figure:
        """Create choropleth map of India showing metric values by state"""
        if year not in self.data_handler.data_cache:
            return self.create_empty_chart("Data not available for selected year")
        
        df = self.data_handler.data_cache[year]
        
        # Map metric to column name
        metric_mappings = {
            'recharge': 'annual_groundwater_recharge_total_ham',
            'extraction': 'total_groundwater_extraction_ham',
            'rainfall': 'rainfall_total_mm',
            'availability': 'net_groundwater_availability_future_total_ham',
            'stage': 'groundwater_extraction_stage_total_percent'
        }
        
        metric_col = None
        for key, col in metric_mappings.items():
            if key in metric.lower() and col in df.columns:
                metric_col = col
                break
        
        if metric_col is None:
            return self.create_empty_chart("Metric not found in data")
        
        # Create a simple scatter plot as choropleth maps require geographic data
        fig = go.Figure()
        
        # Sort states by metric value
        df_sorted = df.sort_values(metric_col, ascending=False)
        
        fig.add_trace(go.Bar(
            x=df_sorted['state'][:15],  # Top 15 states
            y=df_sorted[metric_col][:15],
            marker_color=px.colors.sequential.Viridis,
            text=df_sorted[metric_col][:15].round(1),
            textposition='auto'
        ))
        
        fig.update_layout(
            title=f"State-wise {metric.title()} Distribution ({year})",
            xaxis_title="States",
            yaxis_title=self.get_metric_unit(metric),
            template="plotly_dark",
            height=600,
            xaxis_tickangle=-45
        )
        
        return fig
    
    def get_metric_unit(self, metric: str) -> str:
        """Get appropriate unit for metric"""
        metric_lower = metric.lower()
        if 'rainfall' in metric_lower:
            return "Millimeters (mm)"
        elif any(term in metric_lower for term in ['recharge', 'extraction', 'availability']):
            return "Hectare-Meters (HAM)"
        elif 'stage' in metric_lower or 'percent' in metric_lower:
            return "Percentage (%)"
        else:
            return "Value"
    
    def create_empty_chart(self, message: str) -> go.Figure:
        """Create empty chart with message"""
        fig = go.Figure()
        fig.add_annotation(
            text=message,
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=16, color="white")
        )
        fig.update_layout(
            template="plotly_dark",
            height=400,
            xaxis=dict(visible=False),
            yaxis=dict(visible=False)
        )
        return fig
