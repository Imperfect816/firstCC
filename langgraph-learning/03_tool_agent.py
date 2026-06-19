"""
03 — Tool Agent：带工具的 AI Agent
==================================
学习目标：
- 定义 Tool（搜索 + 计算器）
- ToolNode 的使用
- LLM 与工具的结合

运行前需设置 ANTHROPIC_API_KEY 或 OPENAI_API_KEY
运行：python 03_tool_agent.py
"""

import os
from typing import TypedDict, Annotated, Literal
from dotenv import load_dotenv

load_dotenv()

from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.graph.message import add_messages


# ============================================================
# 第 1 步：定义工具
# ============================================================
@tool
def search(query: str) -> str:
    """在知识库中搜索信息。用于查找事实、概念、数据等。"""
    # 模拟搜索
    fake_db = {
        "北京": "北京市，中国首都，人口约2188万（2024年）。",
        "python": "Python 是一种解释型高级编程语言，由 Guido van Rossum 于1991年发布。",
        "langgraph": "LangGraph 是 LangChain 推出的图计算框架，用于构建有状态的多步 Agent 工作流。",
        "番茄钟": "番茄工作法由 Francesco Cirillo 于1980年代提出，每25分钟专注 + 5分钟休息为一个番茄钟。",
    }
    for key, value in fake_db.items():
        if key in query.lower():
            return value
    return f"未找到关于「{query}」的信息。"


@tool
def calculator(expression: str) -> str:
    """执行数学计算。输入一个数学表达式，返回计算结果。"""
    try:
        result = eval(expression)
        return f"计算结果: {expression} = {result}"
    except Exception as e:
        return f"计算错误: {e}"


tools = [search, calculator]


# ============================================================
# 第 2 步：State 定义
# ============================================================
class AgentState(TypedDict):
    messages: Annotated[list, add_messages]  # 对话历史
    next: str                                 # 下一步走向


# ============================================================
# 第 3 步：LLM 节点
# ============================================================
def get_llm():
    """获取 LLM 实例（支持 Anthropic / OpenAI）"""
    if os.getenv("ANTHROPIC_API_KEY"):
        return ChatAnthropic(model="claude-sonnet-4-6", temperature=0)
    elif os.getenv("OPENAI_API_KEY"):
        return ChatOpenAI(model="gpt-4o", temperature=0)
    else:
        raise RuntimeError("请设置 ANTHROPIC_API_KEY 或 OPENAI_API_KEY")


def agent_node(state: AgentState) -> dict:
    """LLM 节点：决定调用哪个工具还是直接回复"""
    llm = get_llm()
    llm_with_tools = llm.bind_tools(tools)

    response = llm_with_tools.invoke(
        [SystemMessage(content="你是一个有用的助手。使用工具来回答问题。")]
        + state["messages"]
    )

    return {"messages": [response]}


def should_continue(state: AgentState) -> Literal["tools", "end"]:
    """判断 LLM 是否要求调用工具"""
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "end"


# ============================================================
# 第 4 步：构建 Graph
# ============================================================
def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools))

    graph.set_entry_point("agent")

    # agent → 条件路由
    graph.add_conditional_edges(
        "agent",
        should_continue,
        {"tools": "tools", "end": END}
    )

    # tools → agent（工具结果返回给 LLM）
    graph.add_edge("tools", "agent")

    return graph.compile()


# ============================================================
# 运行
# ============================================================
if __name__ == "__main__":
    if not (os.getenv("ANTHROPIC_API_KEY") or os.getenv("OPENAI_API_KEY")):
        print("[WARN]  请先在 .env 文件中设置 API Key")
        print("   然后运行: python 03_tool_agent.py")
        exit(1)

    print("=" * 55)
    print("  LangGraph 示例 03：Tool Agent")
    print("=" * 55)
    print()

    app = build_graph()

    # 测试问题（会触发工具调用）
    questions = [
        "北京有多少人口？请用计算器算一下 2188 除以 10 等于多少。",
    ]

    for q in questions:
        print(f"[User] 用户: {q}")
        print("-" * 55)

        result = app.invoke({"messages": [HumanMessage(content=q)]})

        # 打印最终回复
        final_msg = result["messages"][-1]
        print(f"[AI] AI: {final_msg.content}")
        print("=" * 55)
        print()

    print("[OK] Tool Agent 已掌握！")
    print("接下来运行: python 04_human_in_loop.py")
