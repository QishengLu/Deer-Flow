# 项目修改总结

本文档记录了为使 `deer-flow` 项目能够使用 MCP 工具对本地 Parquet 文件进行自动化根本原因分析 (RCA) 而所做的修改。

## 1. 新增文件

### `parquet_mcp_server.py`
- **目的**: 实现一个模型上下文协议 (MCP) 服务器，向 Agent 暴露 Parquet 文件分析能力。
- **主要功能**:
  - 使用 `FastMCP` 和 `duckdb` 进行高效的数据查询。
  - **工具**:
    - `query_parquet_files`: 对 Parquet 文件执行 SQL 查询。
    - `get_schema`: 获取文件的架构信息（列、类型）。
    - `list_tables_in_directory`: 列出目录中的所有 Parquet 文件及其元数据。
  - **安全性**: 实施 Token 限制 (`TOKEN_LIMIT = 5000`)，防止因查询结果过大导致上下文溢出。

### `run_rca.py`
- **目的**: 一个专用的自动化脚本，用于在无需人工 CLI 交互的情况下执行 RCA 工作流。
- **主要功能**:
  - 配置 Agent 工作流，使用针对 RCA 的详细 Prompt。
  - 设置较高的递归限制，允许进行深度分析。
  - 将完整的执行轨迹保存到 `output.json` 以供审查。
  - **优化**: 包含给 Agent 的具体指令以避免“分析瘫痪”（例如，“DO NOT PLAN”，“JUST DO IT”）。

## 2. 修改的文件

### `conf.yaml`
- **SSL 配置**: 设置 `verify_ssl: false` 以解决由网络/代理问题引起的 `httpcore.ConnectError` 和 `SSL: UNEXPECTED_EOF_WHILE_READING` 错误。
- **MCP 集成**:
  - 添加 `MCP_SERVER` 部分以注册 `parquet-tools` 服务器。
  - 配置服务器通过 `uv run parquet_mcp_server.py` 运行。
  - 为 `coder` 和 `researcher` Agent 启用工具。

### `src/workflow.py`
- **MCP 支持**: 更新 `run_agent_workflow_async` 以从 `conf.yaml` 加载 `MCP_SERVER` 设置并将其传递给图配置。

### `src/graph/nodes.py`
- **健壮性**:
  - 添加了 `Tavily` 搜索的错误处理，防止在 API Key 缺失或无效时崩溃。
  - 改进了 `planner_node` 中的 JSON 解析逻辑，以更优雅地处理格式错误的 LLM 响应。

## 3. 主要改进
- **自动化分析**: 系统现在可以在无需用户干预的情况下自主探索、查询和分析本地数据文件。
- **稳定性**: 解决了 SSL 连接问题和 Agent 推理中的无限递归循环。
- **可观测性**: 保存执行轨迹用于调试和性能分析。
