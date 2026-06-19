# LangGraph 学习项目

## 环境搭建

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Key
cp .env.example .env
# 编辑 .env 填入你的 API Key

# 3. 运行示例
python 01_hello_graph.py
```

## 学习路径

| 文件 | 对应学习计划 | 知识点 |
|------|-------------|--------|
| `01_hello_graph.py` | Day 1-4 | StateGraph, Node, Edge，基础构建 |
| `02_conditional_routing.py` | Day 5-7 | 条件边、循环、重试模式 |
| `03_tool_agent.py` | Day 11-12 | ToolNode, 工具绑定, Agent |
| `04_human_in_loop.py` | Day 15-17 | interrupt, 人机协作 |
| `05_subgraph_parallel.py` | Day 18-19 | 子图、Send API, 并行 |

## 推荐模型

- **Claude Sonnet 4.6** (via Anthropic) — 性价比最高
- **Claude Opus 4.8** — 复杂推理任务
- **GPT-4o** — 备选
