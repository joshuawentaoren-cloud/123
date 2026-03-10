# Databricks + Azure AI Foundry 部署指南

## 📋 概述

这个指南将帮助你将 AI Metadata 生成工作流部署到 Databricks，使用 Azure AI Foundry 作为 AI 服务。

---

## 🗂️ 文件清单

### 核心代码文件（可直接用于 Databricks）

| 文件 | 用途 | 是否需要修改 |
|------|------|-------------|
| `requirements.txt` | Python 依赖包 | ✅ 需要安装 |
| `config.py` | 配置文件 | ✅ 需要修改配置参数 |
| `state.py` | 数据结构定义 | ❌ 无需修改 |
| `read_table_node.py` | 读取数据表 | ❌ 无需修改 |
| `generate_metadata_node.py` | 生成 metadata（核心） | ⚠️ 可能需要调整认证方式 |
| `format_result_node.py` | 格式化输出 | ❌ 无需修改 |
| `graph.py` | 工作流编排 | ❌ 无需修改 |

### 辅助文件

| 文件 | 用途 |
|------|------|
| `notebook_example.py` | Databricks Notebook 示例代码 |
| `job_config.json` | Databricks Job 配置示例 |

---

## 🚀 部署步骤

### 步骤 1：准备 Azure AI Foundry

#### 1.1 创建 Azure AI Foundry 项目

```bash
# 在 Azure Portal 或 Azure CLI 中创建
az ml workspace create \
  --name your-ai-foundry-workspace \
  --resource-group your-resource-group \
  --location eastasia
```

#### 1.2 部署 GPT-4 模型

```bash
# 在 AI Foundry 中部署 GPT-4
az ml online-endpoint create \
  --name gpt-4-endpoint \
  --resource-group your-resource-group \
  --workspace-name your-ai-foundry-workspace

az ml online-deployment create \
  --name gpt-4-turbo \
  --endpoint-name gpt-4-endpoint \
  --model-name gpt-4 \
  --model-version turbo \
  --workspace-name your-ai-foundry-workspace
```

#### 1.3 获取端点信息

记录以下信息：
- **Endpoint URL**: `https://your-workspace.services.ai.azure.com/api/projects/your-project`
- **Deployment Name**: `gpt-4-turbo`
- **API Version**: `2024-02-15-preview`

---

### 步骤 2：配置 Databricks

#### 2.1 创建 Unity Catalog Volume（用于存储数据文件）

```sql
-- 在 Databricks SQL 或 Notebook 中执行
CREATE VOLUME IF NOT EXISTS your_catalog.your_schema.your_volume
COMMENT 'Volume for storing data files';
```

#### 2.2 配置 Azure AI Foundry 凭证

**方法 A：使用 Databricks Secrets（推荐）**

```python
# 在 Databricks Notebook 中
dbutils.secrets.createScope(scope="azure_ai_foundry")

# 添加 secrets
dbutils.secrets.put(
    scope="azure_ai_foundry", 
    key="endpoint", 
    string_value="https://your-workspace.services.ai.azure.com/api/projects/your-project"
)

dbutils.secrets.put(
    scope="azure_ai_foundry",
    key="deployment_name",
    string_value="gpt-4-turbo"
)
```

**方法 B：使用 Azure AD 应用凭证**

```python
# 在 Databricks 中配置 Azure AD App
# 1. 在 Azure AD 中注册应用
# 2. 授予应用访问 AI Foundry 的权限
# 3. 在 Databricks 中配置 Service Principal
```

#### 2.3 安装 Python 依赖

**方法 A：在 Notebook 中安装**

```python
# 在 Databricks Notebook 第一个 cell
%pip install langgraph>=0.0.40
%pip install langchain>=0.1.0
%pip install langchain-openai>=0.0.5
%pip install azure-identity>=1.15.0
%pip install azure-ai-ml>=1.12.0
%pip install pandas>=2.0.0
%pip install openpyxl>=3.1.0
%pip install jinja2>=3.1.0
```

**方法 B：创建 Cluster Policy**

```json
{
  "spark_env_vars": {
    "PYSPARK_PYTHON": "dbruntime.python",
    "PIP_REQUIREMENTS": "/dbfs/FileStore/requirements.txt"
  }
}
```

---

### 步骤 3：上传代码文件到 Databricks

#### 3.1 方法 A：使用 DBFS

```python
# 在本地或通过 Databricks CLI
dbfs cp -r databricks/ dbfs:/FileStore/metadata_workflow/
```

#### 3.2 方法 B：使用 Repos（推荐）

1. 将代码推送到 Git 仓库
2. 在 Databricks 中创建 Repo
3. Clone 你的 Git 仓库

#### 3.3 方法 C：直接在 Notebook 中使用

将所有代码复制到一个 Databricks Notebook 中（见 `notebook_example.py`）

---

### 步骤 4：配置参数

修改 `config.py` 中的配置：

```python
@dataclass
class AzureAIFoundryConfig:
    # 修改为你的 AI Foundry 端点
    endpoint: str = "https://your-workspace.services.ai.azure.com/api/projects/your-project"
    
    # 修改为你的部署名称
    deployment_name: str = "gpt-4-turbo"
    
    # API 版本
    api_version: str = "2024-02-15-preview"
```

---

### 步骤 5：测试运行

#### 5.1 在 Notebook 中测试

```python
# 导入工作流
from graph import generate_ai_metadata

# 测试文件路径
file_path = "/Volumes/your_catalog/your_schema/your_volume/test_data.xlsx"

# 生成 metadata
metadata = generate_ai_metadata(file_path)

# 查看结果
import json
print(json.dumps(metadata, indent=2, ensure_ascii=False))
```

#### 5.2 验证结果

检查生成的 metadata 是否包含：
- ✅ table_name
- ✅ table_description
- ✅ columns（每个都有 description, synonyms, sample_values, faq）

---

### 步骤 6：创建 Databricks Job（可选）

#### 6.1 创建 Job 配置

```json
{
  "name": "AI Metadata Generation Job",
  "email_notifications": {},
  "timeout_seconds": 3600,
  "max_concurrent_runs": 1,
  "tasks": [
    {
      "task_key": "generate_metadata",
      "description": "Generate AI Metadata from data tables",
      "notebook_task": {
        "notebook_path": "/Repos/your-repo/metadata_workflow/notebook_example",
        "base_parameters": {
          "file_path": "/Volumes/your_catalog/your_schema/your_volume/data.xlsx"
        }
      },
      "existing_cluster_id": "your-cluster-id",
      "max_retries": 2
    }
  ]
}
```

#### 6.2 创建 Job

```bash
# 使用 Databricks CLI
databricks jobs create --json-file job_config.json
```

---

## 🔑 认证方式详解

### 方式 1：Azure Default Credential（推荐）

这是最简单的方式，Databricks 会自动使用正确的认证：

```python
from azure.identity import DefaultAzureCredential

credential = DefaultAzureCredential()
token = credential.get_token("https://cognitiveservices.azure.com/.default")
```

**优点**：
- ✅ 自动适配 Databricks 环境
- ✅ 支持 Service Principal
- ✅ 支持 Managed Identity

**适用场景**：
- Databricks 工作区已配置 Azure AD 集成
- 已授予工作区访问 AI Foundry 的权限

---

### 方式 2：Azure AD Application（企业级）

使用 Service Principal 进行认证：

```python
from azure.identity import ClientSecretCredential

credential = ClientSecretCredential(
    tenant_id="your-tenant-id",
    client_id="your-client-id",
    client_secret="your-client-secret"
)
```

**步骤**：
1. 在 Azure AD 中注册应用
2. 创建客户端密钥
3. 授予应用访问 AI Foundry 的权限
4. 在 Databricks Secrets 中存储凭证

**配置代码**：

```python
# 从 Databricks Secrets 读取
tenant_id = dbutils.secrets.get(scope="azure_ai_foundry", key="tenant_id")
client_id = dbutils.secrets.get(scope="azure_ai_foundry", key="client_id")
client_secret = dbutils.secrets.get(scope="azure_ai_foundry", key="client_secret")

credential = ClientSecretCredential(
    tenant_id=tenant_id,
    client_id=client_id,
    client_secret=client_secret
)
```

---

### 方式 3：API Key（最简单但不够安全）

直接使用 API Key：

```python
from langchain_openai import AzureChatOpenAI

client = AzureChatOpenAI(
    azure_endpoint="https://your-workspace.openai.azure.com/",
    api_key="your-api-key",  # 从 Secrets 读取
    api_version="2024-02-15-preview",
    azure_deployment="gpt-4-turbo"
)
```

**⚠️ 注意**：不要将 API Key 硬编码在代码中，务必使用 Databricks Secrets：

```python
api_key = dbutils.secrets.get(scope="azure_ai_foundry", key="api_key")
```

---

## 📊 性能优化建议

### 1. 使用 Cluster 自动扩缩

```json
{
  "autoscale": {
    "min_workers": 1,
    "max_workers": 5
  }
}
```

### 2. 启用 Photon 加速

```json
{
  "spark_version": "13.3.x-photon-scala2.12",
  "node_type_id": "Standard_DS3_v2"
}
```

### 3. 缓存依赖

```python
# 在 init script 中预安装依赖
dbfs put dbfs:/databricks/init/install-deps.sh --overwrite <<EOF
#!/bin/bash
/pip install langgraph langchain azure-identity pandas openpyxl
EOF
```

---

## 🐛 常见问题

### Q1: 认证失败 "DefaultAzureCredential failed to retrieve a token"

**解决方案**：
1. 确认 Databricks 工作区已配置 Azure AD 集成
2. 检查是否有权限访问 AI Foundry
3. 尝试使用 Service Principal 认证

### Q2: 找不到文件 "FileNotFoundError"

**解决方案**：
1. 确认文件路径正确（DBFS: `/dbfs/...`，Volume: `/Volumes/...`）
2. 检查文件权限
3. 使用绝对路径

### Q3: JSON 解析失败

**解决方案**：
- 检查 LLM 输出是否包含 Markdown 标记
- 增加错误处理和重试逻辑
- 调整 temperature 参数

### Q4: 超时错误

**解决方案**：
1. 增加 Job timeout 设置
2. 优化模型参数（减少 max_tokens）
3. 使用更快的模型（GPT-3.5）

---

## 📝 最佳实践

### 1. 代码组织

```
/databricks
├── config.py                 # 配置文件
├── state.py                  # 数据结构
├── nodes/                    # 节点实现
│   ├── read_table_node.py
│   ├── generate_metadata_node.py
│   └── format_result_node.py
├── graph.py                  # 工作流编排
└── notebook_example.py       # Notebook 示例
```

### 2. 日志记录

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

logger.info(f"Processing file: {file_path}")
logger.info(f"Generated metadata for {len(metadata['columns'])} columns")
```

### 3. 错误处理

```python
try:
    metadata = generate_ai_metadata(file_path)
except FileNotFoundError as e:
    logger.error(f"File not found: {e}")
    raise
except json.JSONDecodeError as e:
    logger.error(f"Failed to parse metadata: {e}")
    # Retry logic here
except Exception as e:
    logger.error(f"Unexpected error: {e}")
    raise
```

### 4. 结果存储

```python
# 保存到 Unity Catalog 表
import json
from pyspark.sql.types import StructType, StructField, StringType

metadata_df = spark.createDataFrame(
    [(json.dumps(metadata),)],
    ["metadata_json"]
)

metadata_df.write.saveAsTable(
    "your_catalog.your_schema.metadata_results",
    mode="overwrite"
)
```

---

## 🎯 下一步

1. ✅ 上传测试数据文件到 Volume
2. ✅ 在 Notebook 中测试工作流
3. ✅ 验证生成的 metadata 质量
4. ✅ 创建 Databricks Job 实现自动化
5. ✅ 设置监控和告警

---

## 📞 支持

如有问题，请检查：
1. Azure AI Foundry 配置是否正确
2. Databricks 权限是否足够
3. 文件路径是否正确
4. Python 依赖是否安装完整

---

**部署完成后，你就可以在 Databricks 中使用 Azure AI Foundry 生成高质量的 AI Metadata 了！** 🎉
