"""
Read table node for Databricks
"""
import os
import pandas as pd
from typing import List, Dict, Any
from langchain_core.runnables import RunnableConfig
from state import ReadTableInput, ReadTableOutput


def read_table_node(state: ReadTableInput, config: RunnableConfig) -> ReadTableOutput:
    """
    Read data table structure from DBFS or Unity Catalog Volume
    
    Args:
        state: Input state with file path
        config: Runnable configuration
        
    Returns:
        ReadTableOutput with columns and sample rows
    """
    file_path = state.table_file_path
    
    # Determine file type and read
    if file_path.endswith('.csv'):
        df = pd.read_csv(file_path)
    elif file_path.endswith(('.xlsx', '.xls')):
        df = pd.read_excel(file_path, engine='openpyxl')
    else:
        raise ValueError(f"Unsupported file format: {file_path}")
    
    # Extract column name list
    table_columns = df.columns.tolist()
    
    # Extract sample rows (first 5 rows)
    sample_df = df.head(5)
    sample_rows = []
    
    for idx in range(len(sample_df)):
        row_dict = {}
        for col in table_columns:
            value = sample_df.iloc[idx][col]
            # Handle NaN values
            is_nan = False
            try:
                if isinstance(value, float):
                    is_nan = pd.isna(value)
            except Exception:
                is_nan = False
            
            if is_nan:
                row_dict[col] = None
            else:
                row_dict[col] = value
        sample_rows.append(row_dict)
    
    return ReadTableOutput(table_columns=table_columns, sample_rows=sample_rows)
