"""
Main graph definition for Databricks metadata generation workflow
"""
from langgraph.graph import StateGraph, END
from state import (
    GlobalState,
    GraphInput,
    GraphOutput
)
from read_table_node import read_table_node
from generate_metadata_node import generate_metadata_node
from format_result_node import format_result_node


# Create state graph with input and output schemas
builder = StateGraph(GlobalState, input_schema=GraphInput, output_schema=GraphOutput)

# Add nodes
builder.add_node("read_table", read_table_node)
builder.add_node("generate_metadata", generate_metadata_node)
builder.add_node("format_result", format_result_node)

# Set entry point
builder.set_entry_point("read_table")

# Add edges (linear workflow)
builder.add_edge("read_table", "generate_metadata")
builder.add_edge("generate_metadata", "format_result")
builder.add_edge("format_result", END)

# Compile graph
metadata_workflow = builder.compile()


# ============================================
# Convenience function for Databricks usage
# ============================================

def generate_ai_metadata(file_path: str) -> dict:
    """
    Generate AI Metadata from a data table file
    
    This is the main entry point for Databricks notebooks and jobs.
    
    Args:
        file_path: Path to the data table file (DBFS or Volume path)
        
    Returns:
        Dictionary containing the AI Metadata
        
    Example:
        >>> metadata = generate_ai_metadata("/Volumes/catalog/schema/table.xlsx")
        >>> print(metadata['table_name'])
    """
    # Create input
    input_data = {"table_file_path": file_path}
    
    # Run workflow
    result = metadata_workflow.invoke(input_data)
    
    return result['final_metadata']


# ============================================
# Databricks Job/Notebook Example
# ============================================

if __name__ == "__main__":
    # Example usage in Databricks notebook
    
    # File path in Unity Catalog Volume
    file_path = "/Volumes/your_catalog/your_schema/your_volume/octopus_transactions.xlsx"
    
    # Generate metadata
    metadata = generate_ai_metadata(file_path)
    
    # Print result
    import json
    print(json.dumps(metadata, indent=2, ensure_ascii=False))
    
    # Optional: Save to Unity Catalog table
    # spark.createDataFrame([metadata]).write.saveAsTable("your_catalog.your_schema.metadata_results")
