"""
01 — Hello Graph：StateGraph 基础
==================================
学习目标：
- 用 TypedDict 定义 State
- 创建 Node（处理函数）
- 用 add_edge / add_conditional_edges 连接节点
- compile() 并运行

运行：python 01_hello_graph.py
"""

import os
from typing import TypedDict
from dotenv import load_dotenv

load_dotenv()

from langgraph.graph import StateGraph, END


# ============================================================
# 第 1 步：定义 State —— 在图中流转的数据
# ============================================================
class AgentState(TypedDict):
    """图中每个节点读取和写入的数据结构"""
    task: str           # 用户输入的任务
    draft: str          # AI 生成的草稿
    review: str         # 审查结果: "pass" / "fail"
    iteration: int      # 当前重试次数


# ============================================================
# 第 2 步：定义 Node —— 处理 State 的函数
# ============================================================
def writer_node(state: AgentState) -> dict:
    """节点1：写草稿"""
    task = state["task"]
    iteration = state.get("iteration", 0)

    if iteration == 0:
        draft = f"关于「{task}」的初稿：这是一个精彩的开始。"
    else:
        draft = f"关于「{task}」的修改稿（第{iteration}次修改）：更加完善了。"

    print(f"    [Writer] 生成草稿 (第{iteration}次)")
    return {"draft": draft, "iteration": iteration + 1}


def reviewer_node(state: AgentState) -> dict:
    """节点2：审查草稿"""
    draft = state["draft"]
    iteration = state.get("iteration", 0)

    # 模拟审查：前两次不通过，第三次通过
    if iteration < 2:
        review = "fail"
        print(f"   [Reviewer] 审查不通过，需要修改 (第{iteration}次)")
    else:
        review = "pass"
        print(f"  [OK] [Reviewer] 审查通过！")

    return {"review": review}


# ============================================================
# 第 3 步：条件路由 —— 根据 State 决定下一步
# ============================================================
def route_after_review(state: AgentState) -> str:
    """根据审查结果决定走向"""
    if state["review"] == "pass":
        return "end"
    else:
        return "rewrite"


# ============================================================
# 第 4 步：构建 Graph
# ============================================================
def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    # 添加节点
    graph.add_node("writer", writer_node)
    graph.add_node("reviewer", reviewer_node)

    # 设置入口
    graph.set_entry_point("writer")

    # writer → reviewer（固定边）
    graph.add_edge("writer", "reviewer")

    # reviewer → 条件路由
    graph.add_conditional_edges(
        "reviewer",
        route_after_review,
        {
            "rewrite": "writer",   # 不通过 → 回 writer 重写
            "end": END,            # 通过 → 结束
        }
    )

    return graph.compile()


# ============================================================
# 第 5 步：运行
# ============================================================
if __name__ == "__main__":
    print("=" * 55)
    print("  LangGraph 示例 01：Hello Graph — 审查重试图")
    print("=" * 55)
    print()

    app = build_graph()

    # 用 invoke 运行一次完整的图
    result = app.invoke({"task": "写一篇 AI 科普", "iteration": 0})

    print()
    print("[Stats] 最终状态：")
    print(f"   草稿: {result['draft']}")
    print(f"   审查: {result['review']}")
    print(f"   总迭代: {result['iteration']}")

    print()
    print("[OK] 运行成功！你已理解了 StateGraph 的核心概念。")
    print("接下来运行: python 02_conditional_routing.py")
