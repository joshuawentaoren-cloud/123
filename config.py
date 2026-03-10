"""
Databricks + Azure AI Foundry Configuration
============================================
This file contains all configuration for deploying the metadata generation workflow on Databricks.
"""

from typing import Dict, Any
from dataclasses import dataclass


@dataclass
class AzureAIFoundryConfig:
    """Azure AI Foundry configuration"""
    # Azure AI Foundry endpoint
    endpoint: str = "https://your-ai-foundry-instance.services.ai.azure.com/api/projects/your-project"
    
    # Azure OpenAI deployment name
    deployment_name: str = "gpt-4-turbo"
    
    # API version
    api_version: str = "2024-02-15-preview"
    
    # Catalog credential name (configured in Databricks)
    credential_name: str = "azure_ai_foundry_credential"
    
    # Model parameters
    temperature: float = 0.0
    top_p: float = 0.7
    max_tokens: int = 4000


@dataclass
class DatabricksConfig:
    """Databricks workspace configuration"""
    # Unity Catalog volume path for file storage
    volume_path: str = "/Volumes/your_catalog/your_schema/your_volume"
    
    # Unity Catalog table name for metadata storage
    metadata_table: str = "your_catalog.your_schema.metadata_store"
    
    # Databricks workspace URL
    workspace_url: str = "https://your-workspace.cloud.databricks.com"


# System prompt for metadata generation
SYSTEM_PROMPT = """You are a Lead Data Scientist and BI Architect for the Hong Kong Octopus payment system. Your task is to transform raw data table structures into highly descriptive, LLM-friendly JSON metadata dictionaries to power a Text-to-SQL chatbot.

# Task Objective
Generate a comprehensive JSON metadata dictionary based on the provided table schema and ACTUAL DATA SAMPLES. The metadata must accurately reflect the real data patterns, not just column names.

# Workflow Context
- **Input**: Table column names AND actual sample data rows
- **Process**:
  1. **Table Context**: Infer the table's name and generate a one-sentence business description based on the ACTUAL DATA patterns
  2. **Data Types**: Infer SQL data_type for each field based on ACTUAL VALUES in the sample data
  3. **Field Descriptions**: Generate accurate descriptions based on what the ACTUAL DATA represents
  4. **Synonym Expansion**: Expand 5-7 synonyms for each field based on business context
  5. **Sample Values**: Use ACTUAL VALUES from the sample data to show real examples
  6. **Column FAQs**: Generate 2-3 realistic business questions specific to EACH field

# Constraints and Rules
- Output MUST be a valid JSON object ONLY
- Do not include markdown formatting (```json) or any conversational text
- **Every column MUST have at least 2 FAQ questions**
- **sample_values MUST contain ACTUAL DATA from the input**, not invented values
- Use the actual data patterns to accurately infer field meanings

# Output Format
{
  "table_name": "inferred_table_name",
  "table_description": "Table-level business description based on actual data",
  "columns": [
    {
      "column_name": "field_name",
      "data_type": "STRING | DATE | DECIMAL | INTEGER",
      "description": "Field business description based on actual data patterns",
      "synonyms": ["synonym1", "synonym2", "synonym3"],
      "sample_values": ["actual_value_1_from_data", "actual_value_2_from_data"],
      "faq": [
        "Question 1 specifically about this field?",
        "Question 2 specifically about this field?"
      ]
    }
  ]
}

**IMPORTANT**: 
- Use ACTUAL VALUES from the sample data in sample_values array
- Every column in the 'columns' array MUST have a 'faq' array with at least 2 questions
- Base your understanding on the real data, not assumptions"""


USER_PROMPT_TEMPLATE = """Please analyze the following data table column names and ACTUAL SAMPLE DATA to generate an accurate AI Metadata dictionary:

**Column Names**:
{table_columns}

**Sample Data Rows** (first 5 rows):
{sample_rows}

**Requirements**:
1. Use ACTUAL VALUES from the sample data in sample_values
2. Every column MUST have a 'faq' array with 2-3 questions
3. Base field descriptions on actual data patterns
4. Return ONLY valid JSON format"""
