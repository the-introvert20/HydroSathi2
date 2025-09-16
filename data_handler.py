import pandas as pd
import numpy as np
import re
from typing import Dict, List, Tuple, Optional
import os

class GroundwaterDataHandler:
    """Handles structured groundwater data queries from CSV files"""
    
    def __init__(self, data_dir: str = "."):
        self.data_dir = data_dir
        self.data_cache = {}
        self.load_data()
        
    def load_data(self):
        """Load all CSV files into memory"""
        csv_files = {
            "2022-23": "cleaned_groundwater_data_2022-23.csv",
            "2023-24": "cleaned_groundwater_data_2023-24.csv", 
            "2024-25": "cleaned_groundwater_data_2024-25.csv"
        }
        
        for year, filename in csv_files.items():
            filepath = os.path.join(self.data_dir, filename)
            if os.path.exists(filepath):
                try:
                    df = pd.read_csv(filepath)
                    # Clean column names
                    df.columns = df.columns.str.strip().str.lower()
                    # Standardize state names
                    df['state'] = df['state'].str.upper().str.strip()
                    self.data_cache[year] = df
                    print(f"Loaded {filename}: {len(df)} records")
                except Exception as e:
                    print(f"Error loading {filename}: {e}")
    
    def get_state_data(self, state: str, year: str = "2024-25") -> Optional[pd.Series]:
        """Get data for a specific state and year"""
        if year not in self.data_cache:
            return None
            
        df = self.data_cache[year]
        state_upper = state.upper().strip()
        
        # Try exact match first
        match = df[df['state'] == state_upper]
        if not match.empty:
            return match.iloc[0]
            
        # Try partial match
        match = df[df['state'].str.contains(state_upper, na=False)]
        if not match.empty:
            return match.iloc[0]
            
        return None
    
    def get_metric_value(self, state: str, metric: str, year: str = "2024-25") -> Optional[float]:
        """Get specific metric value for a state"""
        data = self.get_state_data(state, year)
        if data is None:
            return None
            
        # Clean metric name
        metric_clean = metric.lower().strip().replace(" ", "_")
        
        # Try direct column match
        if metric_clean in data.index:
            return data[metric_clean]
            
        # Try partial matches for common metrics
        metric_mappings = {
            'recharge': 'annual_groundwater_recharge_total_ham',
            'extraction': 'total_groundwater_extraction_ham',
            'rainfall': 'rainfall_total_mm',
            'availability': 'net_groundwater_availability_future_total_ham',
            'stage': 'groundwater_extraction_stage_total_percent'
        }
        
        for key, col in metric_mappings.items():
            if key in metric_clean and col in data.index:
                return data[col]
                
        return None
    
    def get_classification(self, extraction_stage: float) -> str:
        """Classify groundwater status based on extraction stage"""
        if extraction_stage is None or pd.isna(extraction_stage):
            return "Unknown"
        elif extraction_stage <= 70:
            return "Safe"
        elif extraction_stage <= 90:
            return "Semi-Critical"
        elif extraction_stage <= 100:
            return "Critical"
        else:
            return "Over-Exploited"
    
    def compare_years(self, state: str, metric: str) -> Dict[str, float]:
        """Compare metric across years for a state"""
        results = {}
        for year in self.data_cache.keys():
            value = self.get_metric_value(state, metric, year)
            if value is not None:
                results[year] = value
        return results
    
    def get_top_states(self, metric: str, year: str = "2024-25", top_n: int = 5) -> List[Tuple[str, float]]:
        """Get top N states for a specific metric"""
        if year not in self.data_cache:
            return []
            
        df = self.data_cache[year]
        metric_clean = metric.lower().strip().replace(" ", "_")
        
        # Find the correct column
        metric_col = None
        metric_mappings = {
            'recharge': 'annual_groundwater_recharge_total_ham',
            'extraction': 'total_groundwater_extraction_ham',
            'rainfall': 'rainfall_total_mm',
            'availability': 'net_groundwater_availability_future_total_ham'
        }
        
        for key, col in metric_mappings.items():
            if key in metric_clean and col in df.columns:
                metric_col = col
                break
                
        if metric_col is None:
            return []
            
        # Get top states
        top_states = df.nlargest(top_n, metric_col)[['state', metric_col]]
        return [(row['state'], row[metric_col]) for _, row in top_states.iterrows()]

class QueryClassifier:
    """Classifies queries as structured or unstructured"""
    
    def __init__(self):
        # Keywords that indicate structured queries
        self.structured_keywords = [
            'recharge', 'extraction', 'rainfall', 'availability', 'stage',
            'groundwater', 'water level', 'data', 'statistics', 'numbers',
            'how much', 'what is', 'show me', 'compare', 'top states',
            'delhi', 'mumbai', 'bangalore', 'chennai', 'kolkata', 'hyderabad',
            'maharashtra', 'gujarat', 'rajasthan', 'punjab', 'haryana',
            '2022', '2023', '2024', 'year', 'annual'
        ]
        
        # Keywords that indicate unstructured queries
        self.unstructured_keywords = [
            'policy', 'guideline', 'law', 'regulation', 'act', 'rule',
            'why', 'how to', 'what should', 'explain', 'describe',
            'pollution', 'conservation', 'management', 'treatment',
            'quality', 'contamination', 'protection', 'sustainable'
        ]
    
    def classify_query(self, query: str) -> str:
        """Classify query as 'structured' or 'unstructured'"""
        query_lower = query.lower().strip()
        
        structured_score = sum(1 for keyword in self.structured_keywords 
                             if keyword in query_lower)
        unstructured_score = sum(1 for keyword in self.unstructured_keywords 
                               if keyword in query_lower)
        
        # Check for numeric patterns (years, measurements)
        if re.search(r'\b(20\d{2}|19\d{2})\b', query_lower):
            structured_score += 2
            
        if re.search(r'\b\d+\s*(mcm|ham|mm|percent|%)\b', query_lower):
            structured_score += 2
            
        # State name detection
        indian_states = [
            'andhra pradesh', 'arunachal pradesh', 'assam', 'bihar', 'chhattisgarh',
            'goa', 'gujarat', 'haryana', 'himachal pradesh', 'jharkhand', 'karnataka',
            'kerala', 'madhya pradesh', 'maharashtra', 'manipur', 'meghalaya',
            'mizoram', 'nagaland', 'odisha', 'punjab', 'rajasthan', 'sikkim',
            'tamil nadu', 'telangana', 'tripura', 'uttar pradesh', 'uttarakhand',
            'west bengal', 'delhi', 'chandigarh'
        ]
        
        for state in indian_states:
            if state in query_lower:
                structured_score += 3
                break
        
        return "structured" if structured_score > unstructured_score else "unstructured"
    
    def extract_entities(self, query: str) -> Dict[str, str]:
        """Extract entities like state, year, metric from query"""
        entities = {}
        query_lower = query.lower().strip()
        
        # Extract year
        year_match = re.search(r'\b(20\d{2})\b', query_lower)
        if year_match:
            year = year_match.group(1)
            if year in ['2022', '2023', '2024']:
                entities['year'] = f"{year}-{str(int(year)+1)[2:]}"
        
        # Extract state
        indian_states = {
            'andhra pradesh': 'ANDHRA PRADESH',
            'arunachal pradesh': 'ARUNACHAL PRADESH',
            'assam': 'ASSAM',
            'bihar': 'BIHAR',
            'chhattisgarh': 'CHHATTISGARH',
            'goa': 'GOA',
            'gujarat': 'GUJARAT',
            'haryana': 'HARYANA',
            'himachal pradesh': 'HIMACHAL PRADESH',
            'jharkhand': 'JHARKHAND',
            'karnataka': 'KARNATAKA',
            'kerala': 'KERALA',
            'madhya pradesh': 'MADHYA PRADESH',
            'maharashtra': 'MAHARASHTRA',
            'manipur': 'MANIPUR',
            'meghalaya': 'MEGHALAYA',
            'mizoram': 'MIZORAM',
            'nagaland': 'NAGALAND',
            'odisha': 'ODISHA',
            'punjab': 'PUNJAB',
            'rajasthan': 'RAJASTHAN',
            'sikkim': 'SIKKIM',
            'tamil nadu': 'TAMILNADU',
            'telangana': 'TELANGANA',
            'tripura': 'TRIPURA',
            'uttar pradesh': 'UTTAR PRADESH',
            'uttarakhand': 'UTTARAKHAND',
            'west bengal': 'WEST BENGAL',
            'delhi': 'DELHI',
            'chandigarh': 'CHANDIGARH'
        }
        
        for state_key, state_value in indian_states.items():
            if state_key in query_lower:
                entities['state'] = state_value
                break
        
        # Extract metric
        metric_patterns = {
            'recharge': ['recharge', 'recharg'],
            'extraction': ['extraction', 'extract', 'withdraw'],
            'rainfall': ['rainfall', 'rain', 'precipitation'],
            'availability': ['availability', 'available', 'resource'],
            'stage': ['stage', 'level', 'percent', '%']
        }
        
        for metric, patterns in metric_patterns.items():
            if any(pattern in query_lower for pattern in patterns):
                entities['metric'] = metric
                break
                
        return entities
