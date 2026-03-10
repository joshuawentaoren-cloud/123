"""
Format result node for Databricks
"""
import json
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from state import FormatResultInput, FormatResultOutput


def format_result_node(state: FormatResultInput, config: RunnableConfig) -> FormatResultOutput:
    """
    Format and validate metadata JSON
    
    Args:
        state: Input state with raw metadata
        config: Runnable configuration
        
    Returns:
        FormatResultOutput with formatted metadata
    """
    # Parse JSON string
    try:
        # Clean potential Markdown markers
        cleaned = state.raw_metadata.strip()
        
        # Remove ```json ... ``` markers
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        
        final_metadata = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse JSON format from LLM output: {e}")
    
    return FormatResultOutput(final_metadata=final_metadata)
