"""
Generate metadata node using Azure AI Foundry and Azure OpenAI SDK
"""
import json
from typing import Optional
from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from azure.identity import DefaultAzureCredential
from state import GenerateMetadataInput, GenerateMetadataOutput
from config import AzureAIFoundryConfig, SYSTEM_PROMPT, USER_PROMPT_TEMPLATE


def get_azure_openai_client(config: AzureAIFoundryConfig) -> AzureChatOpenAI:
    """
    Initialize Azure OpenAI client using Azure AI Foundry credentials
    
    Args:
        config: Azure AI Foundry configuration
        
    Returns:
        AzureChatOpenAI client instance
    """
    # Get Azure credential (works with Databricks catalog credentials)
    credential = DefaultAzureCredential()
    
    # Get access token
    token = credential.get_token("https://cognitiveservices.azure.com/.default")
    
    # Initialize Azure OpenAI client via LangChain
    client = AzureChatOpenAI(
        azure_endpoint=config.endpoint,
        azure_deployment=config.deployment_name,
        api_version=config.api_version,
        temperature=config.temperature,
        max_tokens=config.max_tokens,
        top_p=config.top_p,
    )
    
    return client


def generate_metadata_node(
    state: GenerateMetadataInput, 
    config: RunnableConfig,
    azure_config: Optional[AzureAIFoundryConfig] = None
) -> GenerateMetadataOutput:
    """
    Generate AI Metadata using Azure OpenAI from Azure AI Foundry
    
    Args:
        state: Input state with table columns and sample rows
        config: Runnable configuration
        azure_config: Azure AI Foundry configuration (optional, uses default if not provided)
        
    Returns:
        GenerateMetadataOutput with raw metadata JSON string
    """
    # Use default config if not provided
    if azure_config is None:
        azure_config = AzureAIFoundryConfig()
    
    # Initialize Azure OpenAI client
    llm = get_azure_openai_client(azure_config)
    
    # Render user prompt with actual data
    user_prompt = USER_PROMPT_TEMPLATE.format(
        table_columns=state.table_columns,
        sample_rows=state.sample_rows
    )
    
    # Build messages
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=user_prompt)
    ]
    
    # Invoke LLM
    response = llm.invoke(messages)
    
    # Extract raw JSON string
    raw_metadata = response.content
    
    return GenerateMetadataOutput(raw_metadata=raw_metadata)
