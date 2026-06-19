# LangGraph 学习计划表

> 适用人群：有 Python 基础，了解 LLM / LangChain 基本概念
> 预计总时长：约 **4 周**（每天 1-2 小时）
> 目标：能用 LangGraph 独立构建 Agent 工作流

---

## 第 1 周：基础概念与环境

### Day 1-2：理解 LangGraph 是什么

| 内容 | 说明 |
|------|------|
| 核心概念 | State（状态）、Node（节点）、Edge（边）、Graph（图） |
| 对比 LangChain | LangChain = 线性 Chain；LangGraph = 有向图，支持循环/分支 |
| 典型场景 | 多步 Agent、人机协作、RAG 增强、多 Agent 协作 |

**动手**：阅读 [LangGraph 官方文档概览](https://langchain-ai.github.io/langgraph/)

### Day 3-4：搭建开发环境

```bash
pip install langgraph langchain langchain-openai
# 或者用 Anthropic
pip install langchain-anthropic
```

**动手**：配置 API Key，跑通第一个 `StateGraph` Hello World

### Day 5-7：核心概念深入

| 概念 | 要点 |
|------|------|
| **State** | 图中流转的数据，用 `TypedDict` / `Pydantic` 定义 |
| **Node** | 处理函数，接收 State → 返回 State 更新 |
| **Edge** | 普通边（固定跳转）、条件边（动态路由） |
| **Compile** | 将图编译为可运行的 `Runnable` |

**动手练习**：构建一个简单的两节点图 — "生成回答 → 检查回答质量 → 通过则结束，否则重试"

---

## 第 2 周：核心技能

### Day 8-10：条件路由与循环

```python
from langgraph.graph import StateGraph, END

# 学习重点
- add_conditional_edges()  # 根据状态决定下一步
- 循环控制（最大迭代次数、状态标记）
```

**动手练习**：做一个「AI 代码审查员」
- 节点1：读取代码 → 节点2：审查问题 → 条件判断：有问题则返回修改，无问题则通过

### Day 11-12：Tool Use 集成

| 内容 | 说明 |
|------|------|
| 工具定义 | `@tool` 装饰器 / `StructuredTool` |
| 工具绑定 | `llm.bind_tools(tools)` |
| ToolNode | LangGraph 内置工具执行节点 |

**动手练习**：构建一个能调用搜索 API 和计算器的 Agent

### Day 13-14：Checkpoint 与持久化

| 内容 | 说明 |
|------|------|
| MemorySaver | 内存中保存状态（开发用） |
| SqliteSaver | SQLite 持久化（生产用） |
| 断点恢复 | `thread_id` 机制 |

**动手练习**：实现多轮对话记忆 + 中断恢复

---

## 第 3 周：进阶实践

### Day 15-17：Human-in-the-Loop

```python
# 关键 API
graph.interrupt()  # 暂停等待人工确认
```

| 模式 | 场景 |
|------|------|
| 审批模式 | 敏感操作前等待人工批准 |
| 编辑模式 | 人工修改 AI 输出后再继续 |
| 多轮交互 | 收集多步用户输入 |

**动手练习**：做一个「邮件助手」— AI 起草 → 人工审核修改 → 发送

### Day 18-19：子图与并行

| 概念 | 说明 |
|------|------|
| SubGraph | 图嵌套图，模块化设计 |
| Send API | 动态并行分发任务 |
| 扇出/扇入 | 拆分任务 → 并行执行 → 汇总结果 |

**动手练习**：做一个「多源研究 Agent」— 同时搜索多个数据源 → 汇总分析

### Day 20-21：流式输出

| 模式 | 说明 |
|------|------|
| `.stream()` | Token 级流式返回 |
| `.astream()` | 异步流式 |
| `stream_mode` | `values` / `updates` / `messages` |

---

## 第 4 周：实战项目

### Day 22-24：综合项目（二选一）

**项目 A：个人 AI 研究助手**
- 用户输入研究主题
- 自动分解为子问题（子图并行搜索）
- 每个子问题调用搜索工具 → 汇总
- 生成研究报告，人工审核后输出

**项目 B：客服 Agent**
- 理解用户意图 → 分类路由
- FAQ 查询 / 订单查询 / 人工转接
- 多轮对话 + 记忆
- 关键操作人工确认（退款等）

### Day 25-26：生产化

| 内容 | 说明 |
|------|------|
| LangGraph Platform | 部署到 LangGraph Cloud |
| 自托管 | FastAPI + LangGraph Server |
| 监控 | LangSmith 追踪调用链 |

### Day 27-28：回顾与总结

- 整理知识点脑图
- 把实战项目部署上线
- 阅读 LangGraph 源码关键模块（`graph/state.py`、`pregel/`）

---

## 推荐资源

| 类型 | 链接 |
|------|------|
| 官方文档 | [langchain-ai.github.io/langgraph](https://langchain-ai.github.io/langgraph/) |
| 教程 | LangGraph Quick Start + How-To Guides |
| 视频 | LangChain 官方 YouTube 频道 |
| 示例仓库 | github.com/langchain-ai/langgraph/tree/main/examples |
| 进阶论文 | 了解 Pregel（Google 图计算框架，LangGraph 的灵感来源） |

---

## 学习检查清单

- [ ] 能解释 StateGraph、Node、Edge 的关系
- [ ] 能手写条件路由（conditional_edges）
- [ ] 能集成工具调用（ToolNode）
- [ ] 能实现 Human-in-the-Loop
- [ ] 理解 checkpoint 持久化机制
- [ ] 能用 Send API 做并行分发
- [ ] 能流式输出（stream）
- [ ] 完成一个完整的 Agent 实战项目
