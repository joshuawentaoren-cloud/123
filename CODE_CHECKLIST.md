# 🎯 Databricks 部署代码清单

## 📦 可以直接使用的代码文件

### ✅ 无需修改的文件

这些文件可以直接复制到 Databricks 使用：

| 文件 | 说明 | 位置 |
|------|------|------|
| **state.py** | 数据结构定义 | `databricks/state.py` |
| **read_table_node.py** | 读取数据表节点 | `databricks/read_table_node.py` |
| **format_result_node.py** | 格式化输出节点 | `databricks/format_result_node.py` |
| **graph.py** | 工作流编排（核心） | `databricks/graph.py` |
| **notebook_example.py** | 完整的 Notebook 示例 | `databricks/notebook_example.py` |

### ⚠️ 需要配置的文件

这些文件需要修改配置参数：

| 文件 | 需要修改的内容 | 位置 |
|------|---------------|------|
| **config.py** | Azure AI Foundry 端点、部署名称 | `databricks/config.py` |
| **requirements.txt** | 可选：添加其他依赖 | `databricks/requirements.txt` |
| **generate_metadata_node.py** | 认证方式（如需要） | `databricks/generate_metadata_node.py` |

---

## 🚀 快速开始

### 方法 1：使用 Notebook（最简单）

**推荐：直接使用 `notebook_example.py`**

1. 在 Databricks 中创建新 Notebook
2. 复制 `notebook_example.py` 的全部内容
3. 修改配置参数：
   ```python
   AZURE_AI_FOUNDRY_ENDPOINT = "https://your-workspace.services.ai.azure.com/api/projects/your-project"
   DEPLOYMENT_NAME = "gpt-4-turbo"
   VOLUME_PATH = "/Volumes/your_catalog/your_schema/your_volume"
   ```
4. 运行 Notebook

### 方法 2：使用模块化代码

1. 将以下文件上传到 Databricks：
   ```
   databricks/
   ├── config.py
   ├── state.py
   ├── read_table_node.py
   ├── generate_metadata_node.py
   ├── format_result_node.py
   └── graph.py
   ```

2. 安装依赖：
   ```bash
   %pip install -r requirements.txt
   ```

3. 导入并使用：
   ```python
   from graph import generate_ai_metadata
   
   metadata = generate_ai_metadata("/path/to/your/file.xlsx")
   ```

---

## 🔑 核心代码详解

### 1. generate_metadata_node.py（核心 - Azure AI Foundry 集成）

**这是最重要的文件，处理 Azure AI Foundry 的集成**

```python
from azure.identity import DefaultAzureCredential
from langchain_openai import AzureChatOpenAI

# 使用 Azure Default Credential（自动适配 Databricks 环境）
credential = DefaultAzureCredential()

# 初始化 Azure OpenAI 客户端
llm = AzureChatOpenAI(
    azure_endpoint=AZURE_AI_FOUNDRY_ENDPOINT,  # 需要配置
    azure_deployment=DEPLOYMENT_NAME,          # 需要配置
    api_version=API_VERSION,
    temperature=0.0,
    max_tokens=4000,
)

# 调用模型
response = llm.invoke(messages)
```

**需要修改的地方**：
- `AZURE_AI_FOUNDRY_ENDPOINT` - 你的 AI Foundry 端点
- `DEPLOYMENT_NAME` - 你的模型部署名称

### 2. graph.py（工作流入口）

**主函数，可以直接在 Databricks 中调用**

```python
def generate_ai_metadata(file_path: str) -> dict:
    """
    Generate AI Metadata from a data table file
    
    这是主要的入口函数，可以在 Databricks Notebook 中直接调用
    """
    input_data = {"table_file_path": file_path}
    result = metadata_workflow.invoke(input_data)
    return result['final_metadata']
```

**使用示例**：
```python
# 在 Databricks Notebook 中
metadata = generate_ai_metadata("/Volumes/catalog/schema/file.xlsx")
print(metadata)
```

---

## 📝 配置清单

### 必须配置的参数

在 `config.py` 或 Notebook 中修改：

```python
# Azure AI Foundry 配置
AZURE_AI_FOUNDRY_ENDPOINT = "https://your-workspace.services.ai.azure.com/api/projects/your-project"
DEPLOYMENT_NAME = "gpt-4-turbo"
API_VERSION = "2024-02-15-preview"

# Databricks Volume 路径
VOLUME_PATH = "/Volumes/your_catalog/your_schema/your_volume"
```

### 认证配置

**方式 1：DefaultAzureCredential（推荐）**
```python
from azure.identity import DefaultAzureCredential
credential = DefaultAzureCredential()
```

**方式 2：Service Principal**
```python
from azure.identity import ClientSecretCredential

credential = ClientSecretCredential(
    tenant_id=dbutils.secrets.get(scope="azure", key="tenant_id"),
    client_id=dbutils.secrets.get(scope="azure", key="client_id"),
    client_secret=dbutils.secrets.get(scope="azure", key="client_secret")
)
```

---

## 📂 文件结构建议

### 方式 A：单一 Notebook（简单）

```
/single_notebook.py
└── 包含所有代码（适合测试和小规模使用）
```

### 方式 B：模块化结构（推荐）

```
/databricks/workspace/
├── config.py                      # 配置文件
├── state.py                       # 数据结构
├── nodes/                         # 节点实现
│   ├── __init__.py
│   ├── read_table_node.py
│   ├── generate_metadata_node.py
│   └── format_result_node.py
├── graph.py                       # 工作流入口
└── notebooks/                     # 使用示例
    └── example_usage.py
```

---

## ✅ 质量检查清单

部署前确认：

- [ ] 已安装所有依赖（`requirements.txt`）
- [ ] 已配置 Azure AI Foundry 端点
- [ ] 已配置模型部署名称
- [ ] 已配置 Databricks Volume 路径
- [ ] 已测试文件读取功能
- [ ] 已测试 LLM 调用功能
- [ ] 已验证生成的 metadata 格式

---

## 🎯 最简部署方案

如果你只想快速测试，只需：

1. **复制 `notebook_example.py` 到 Databricks**
2. **修改 3 个参数**：
   ```python
   AZURE_AI_FOUNDRY_ENDPOINT = "your-endpoint"
   DEPLOYMENT_NAME = "your-deployment"
   VOLUME_PATH = "your-volume-path"
   ```
3. **运行 Notebook**

就这么简单！🎉

---

## 📊 性能对比

| 部署方式 | 优点 | 缺点 | 推荐场景 |
|---------|------|------|---------|
| **单一 Notebook** | 简单快速 | 不易维护 | 测试、演示 |
| **模块化代码** | 易维护、可扩展 | 需要配置 | 生产环境 |
| **Databricks Job** | 自动化、调度 | 配置复杂 | 定期任务 |

---

## 🆘 需要帮助？

遇到问题时，检查：

1. **认证问题** → 检查 Azure AD 配置和权限
2. **文件读取问题** → 检查 Volume 路径和权限
3. **LLM 调用问题** → 检查端点和部署名称
4. **JSON 解析问题** → 查看错误日志，调整提示词

---

**所有代码都在 `databricks/` 目录下，可以直接用于 Databricks 部署！** 🚀
