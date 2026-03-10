# Databricks Notebook - AI Metadata Generation
# ================================================
# This notebook demonstrates how to use the AI Metadata generation workflow
# in Databricks with Azure AI Foundry

# COMMAND ----------
# DBTITLE 1,Install Dependencies
%pip install langgraph>=0.0.40
%pip install langchain>=0.1.0
%pip install langchain-openai>=0.0.5
%pip install azure-identity>=1.15.0
%pip install azure-ai-ml>=1.12.0
%pip install pandas>=2.0.0
%pip install openpyxl>=3.1.0
%pip install jinja2>=3.1.0

# COMMAND ----------
# DBTITLE 1,Configuration
# Azure AI Foundry Configuration
AZURE_AI_FOUNDRY_ENDPOINT = "https://your-workspace.services.ai.azure.com/api/projects/your-project"
DEPLOYMENT_NAME = "gpt-4-turbo"
API_VERSION = "2024-02-15-preview"

# Databricks Volume path for input files
VOLUME_PATH = "/Volumes/your_catalog/your_schema/your_volume"

# COMMAND ----------
# DBTITLE 1,Import Libraries
import json
import pandas as pd
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from jinja2 import Template

# LangGraph and LangChain
from langgraph.graph import StateGraph, END
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

# Azure
from azure.identity import DefaultAzureCredential

# COMMAND ----------
# DBTITLE 1,Define State Classes
class GlobalState(BaseModel):
    """Global state definition"""
    table_file_path: str = Field(..., description="Path to the data table file")
    table_columns: List[str] = Field(default=[], description="Extracted table column name list")
    sample_rows: List[Dict[str, Any]] = Field(default=[], description="Sample rows from the table")
    raw_metadata: str = Field(default="", description="Raw metadata JSON string")
    final_metadata: Dict[str, Any] = Field(default={}, description="Formatted final metadata")

class GraphInput(BaseModel):
    """Workflow input"""
    table_file_path: str = Field(..., description="Path to the data table file")

class GraphOutput(BaseModel):
    """Workflow output"""
    final_metadata: Dict[str, Any] = Field(..., description="Generated AI Metadata dictionary")

class ReadTableInput(BaseModel):
    """File reading node input"""
    table_file_path: str = Field(..., description="Path to the data table file")

class ReadTableOutput(BaseModel):
    """File reading node output"""
    table_columns: List[str] = Field(..., description="Extracted table column name list")
    sample_rows: List[Dict[str, Any]] = Field(default=[], description="Sample rows from the table")

class GenerateMetadataInput(BaseModel):
    """Metadata generation node input"""
    table_columns: List[str] = Field(..., description="Table column name list")
    sample_rows: List[Dict[str, Any]] = Field(default=[], description="Sample rows from the table")

class GenerateMetadataOutput(BaseModel):
    """Metadata generation node output"""
    raw_metadata: str = Field(..., description="Raw metadata JSON string")

class FormatResultInput(BaseModel):
    """Result formatting node input"""
    raw_metadata: str = Field(..., description="Raw metadata JSON string")

class FormatResultOutput(BaseModel):
    """Result formatting node output"""
    final_metadata: Dict[str, Any] = Field(..., description="Formatted final metadata")

# COMMAND ----------
# DBTITLE 1,Define Prompts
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
}"""

USER_PROMPT_TEMPLATE = """Please analyze the following data table column names and ACTUAL SAMPLE DATA to generate an accurate AI Metadata dictionary:

**Column Names**:
{{ table_columns }}

**Sample Data Rows** (first 5 rows):
{{ sample_rows }}

**Requirements**:
1. Use ACTUAL VALUES from the sample data in sample_values
2. Every column MUST have a 'faq' array with 2-3 questions
3. Base field descriptions on actual data patterns
4. Return ONLY valid JSON format"""

# COMMAND ----------
# DBTITLE 1,Define Node Functions
def read_table_node(state: ReadTableInput, config: RunnableConfig) -> ReadTableOutput:
    """Read data table from DBFS or Volume"""
    file_path = state.table_file_path
    
    # Determine file type and read
    if file_path.endswith('.csv'):
        df = pd.read_csv(file_path)
    elif file_path.endswith(('.xlsx', '.xls')):
        df = pd.read_excel(file_path, engine='openpyxl')
    else:
        raise ValueError(f"Unsupported file format: {file_path}")
    
    # Extract columns and sample rows
    table_columns = df.columns.tolist()
    sample_df = df.head(5)
    sample_rows = []
    
    for idx in range(len(sample_df)):
        row_dict = {}
        for col in table_columns:
            value = sample_df.iloc[idx][col]
            is_nan = False
            try:
                if isinstance(value, float):
                    is_nan = pd.isna(value)
            except Exception:
                is_nan = False
            
            row_dict[col] = None if is_nan else value
        sample_rows.append(row_dict)
    
    return ReadTableOutput(table_columns=table_columns, sample_rows=sample_rows)


def generate_metadata_node(state: GenerateMetadataInput, config: RunnableConfig) -> GenerateMetadataOutput:
    """Generate AI Metadata using Azure AI Foundry"""
    # Initialize Azure OpenAI client
    llm = AzureChatOpenAI(
        azure_endpoint=AZURE_AI_FOUNDRY_ENDPOINT,
        azure_deployment=DEPLOYMENT_NAME,
        api_version=API_VERSION,
        temperature=0.0,
        max_tokens=4000,
        top_p=0.7,
    )
    
    # Render user prompt
    up_tpl = Template(USER_PROMPT_TEMPLATE)
    user_prompt = up_tpl.render({
        "table_columns": state.table_columns,
        "sample_rows": state.sample_rows
    })
    
    # Build messages
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=user_prompt)
    ]
    
    # Invoke LLM
    response = llm.invoke(messages)
    
    return GenerateMetadataOutput(raw_metadata=response.content)


def format_result_node(state: FormatResultInput, config: RunnableConfig) -> FormatResultOutput:
    """Format and validate metadata JSON"""
    try:
        # Clean potential Markdown markers
        cleaned = state.raw_metadata.strip()
        
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        
        final_metadata = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse JSON: {e}")
    
    return FormatResultOutput(final_metadata=final_metadata)

# COMMAND ----------
# DBTITLE 1,Build Workflow Graph
# Create state graph
builder = StateGraph(GlobalState, input_schema=GraphInput, output_schema=GraphOutput)

# Add nodes
builder.add_node("read_table", read_table_node)
builder.add_node("generate_metadata", generate_metadata_node)
builder.add_node("format_result", format_result_node)

# Set entry point
builder.set_entry_point("read_table")

# Add edges
builder.add_edge("read_table", "generate_metadata")
builder.add_edge("generate_metadata", "format_result")
builder.add_edge("format_result", END)

# Compile graph
metadata_workflow = builder.compile()

# COMMAND ----------
# DBTITLE 1,Main Function
def generate_ai_metadata(file_path: str) -> dict:
    """
    Generate AI Metadata from a data table file
    
    Args:
        file_path: Path to the data table file (DBFS or Volume)
        
    Returns:
        Dictionary containing the AI Metadata
    """
    input_data = {"table_file_path": file_path}
    result = metadata_workflow.invoke(input_data)
    return result['final_metadata']

# COMMAND ----------
# DBTITLE 1,Example Usage
# Example 1: Generate metadata from Excel file
file_path = f"{VOLUME_PATH}/octopus_transactions.xlsx"

try:
    metadata = generate_ai_metadata(file_path)
    
    # Display result
    print("✅ Successfully generated AI Metadata!\n")
    print(f"Table Name: {metadata['table_name']}")
    print(f"Table Description: {metadata['table_description']}")
    print(f"\nNumber of Columns: {len(metadata['columns'])}")
    
    # Show detailed JSON
    print("\n" + "="*80)
    print("Complete Metadata:")
    print("="*80)
    print(json.dumps(metadata, indent=2, ensure_ascii=False))
    
except FileNotFoundError:
    print(f"❌ File not found: {file_path}")
    print(f"Please upload your data file to: {VOLUME_PATH}")
    
except Exception as e:
    print(f"❌ Error: {str(e)}")

# COMMAND ----------
# DBTITLE 1,Save to Unity Catalog (Optional)
# Convert metadata to DataFrame
if 'metadata' in locals():
    metadata_df = spark.createDataFrame(
        [(metadata['table_name'], json.dumps(metadata))],
        ["table_name", "metadata_json"]
    )
    
    # Save to Unity Catalog table
    metadata_df.write.saveAsTable(
        "your_catalog.your_schema.ai_metadata_results",
        mode="overwrite"
    )
    
    print("✅ Metadata saved to Unity Catalog table!")

# COMMAND ----------
# DBTITLE 1,Batch Processing (Optional)
# Process multiple files
def batch_generate_metadata(file_paths: List[str]) -> List[dict]:
    """
    Generate metadata for multiple files
    
    Args:
        file_paths: List of file paths
        
    Returns:
        List of metadata dictionaries
    """
    results = []
    
    for file_path in file_paths:
        try:
            metadata = generate_ai_metadata(file_path)
            results.append({
                "file_path": file_path,
                "status": "success",
                "metadata": metadata
            })
        except Exception as e:
            results.append({
                "file_path": file_path,
                "status": "error",
                "error": str(e)
            })
    
    return results

# Example batch processing
file_list = [
    f"{VOLUME_PATH}/table1.xlsx",
    f"{VOLUME_PATH}/table2.csv",
    f"{VOLUME_PATH}/table3.xlsx"
]

# Uncomment to run
# batch_results = batch_generate_metadata(file_list)
# for result in batch_results:
#     print(f"{result['file_path']}: {result['status']}")

# COMMAND ----------
# DBTITLE 1,Validation and Quality Check
def validate_metadata(metadata: dict) -> dict:
    """
    Validate the generated metadata
    
    Args:
        metadata: Generated metadata dictionary
        
    Returns:
        Validation result with issues found
    """
    issues = []
    
    # Check required fields
    if not metadata.get('table_name'):
        issues.append("Missing table_name")
    
    if not metadata.get('table_description'):
        issues.append("Missing table_description")
    
    if not metadata.get('columns'):
        issues.append("Missing columns array")
    else:
        # Check each column
        for i, col in enumerate(metadata['columns']):
            if not col.get('column_name'):
                issues.append(f"Column {i}: Missing column_name")
            
            if not col.get('faq') or len(col.get('faq', [])) < 2:
                issues.append(f"Column {i} ({col.get('column_name')}): Less than 2 FAQ items")
            
            if not col.get('synonyms') or len(col.get('synonyms', [])) < 3:
                issues.append(f"Column {i} ({col.get('column_name')}): Less than 3 synonyms")
    
    return {
        "is_valid": len(issues) == 0,
        "issues": issues,
        "column_count": len(metadata.get('columns', [])),
        "total_faqs": sum(len(col.get('faq', [])) for col in metadata.get('columns', []))
    }

# Validate the generated metadata
if 'metadata' in locals():
    validation = validate_metadata(metadata)
    
    print("\n📋 Validation Result:")
    print(f"Valid: {'✅' if validation['is_valid'] else '❌'}")
    print(f"Column Count: {validation['column_count']}")
    print(f"Total FAQs: {validation['total_faqs']}")
    
    if validation['issues']:
        print("\nIssues Found:")
        for issue in validation['issues']:
            print(f"  - {issue}")
    else:
        print("\n✅ All quality checks passed!")
