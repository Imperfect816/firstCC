"""
02 — 条件路由与循环：AI 代码审查员
====================================
学习目标：
- 复杂的条件路由
- 循环控制（最大迭代保护）
- 多节点流程

运行：python 02_conditional_routing.py
"""

import os
from typing import TypedDict, Literal
from dotenv import load_dotenv

load_dotenv()

from langgraph.graph import StateGraph, END


# ============================================================
# State 定义
# ============================================================
class CodeReviewState(TypedDict):
    code: str
    issues: list[str]
    severity: str          # "none" | "minor" | "major"
    max_iterations: int
    current_iteration: int


# ============================================================
# Nodes — 模拟各阶段处理
# ============================================================
def analyze_node(state: CodeReviewState) -> dict:
    """节点1：分析代码问题"""
    code = state["code"]

    # 模拟分析逻辑
    issues = []
    if "TODO" in code:
        issues.append("发现未完成的 TODO")
    if len(code) < 50:
        issues.append("代码过短，可能缺少完整逻辑")
    if "pass" in code:
        issues.append("存在空的 pass 语句")

    print(f"   [分析] 发现 {len(issues)} 个问题: {issues}")
    return {"issues": issues}


def classify_node(state: CodeReviewState) -> dict:
    """节点2：分类问题严重程度"""
    issues = state["issues"]

    if not issues:
        severity = "none"
    elif len(issues) <= 1:
        severity = "minor"
    else:
        severity = "major"

    print(f"  [Stats] [分类] 严重程度: {severity}")
    return {"severity": severity}


def fix_node(state: CodeReviewState) -> dict:
    """节点3：自动修复"""
    iteration = state.get("current_iteration", 0) + 1
    print(f"  [Fix] [修复] 尝试修复（第 {iteration} 次）...")
    # 模拟修复：每次移除一个问题
    return {
        "code": state["code"].replace("TODO", "DONE").replace("pass", "# 实现中..."),
        "current_iteration": iteration,
    }


def report_node(state: CodeReviewState) -> dict:
    """节点4：生成报告"""
    severity = state["severity"]
    issues = state["issues"]
    if severity == "none":
        report = "[OK] 代码审查通过，未发现问题。"
    else:
        report = f"[WARN] 审查完成，严重程度: {severity}，问题数: {len(issues)}"
    print(f"  [Report] [报告] {report}")
    return {}


# ============================================================
# 路由逻辑
# ============================================================
def route_after_classify(state: CodeReviewState) -> str:
    """分类后决定走向"""
    if state["severity"] == "none":
        return "report"     # 没问题 → 直接出报告
    elif state["severity"] == "minor":
        return "fix"        # 小问题 → 修一次就够
    else:
        return "fix"        # 大问题 → 也要修


def route_after_fix(state: CodeReviewState) -> str:
    """修复后决定：重分析还是结束"""
    if state.get("current_iteration", 0) >= state["max_iterations"]:
        print(f"  [WARN] 达到最大迭代次数 ({state['max_iterations']})，停止修复")
        return "report"
    return "analyze"        # 重新分析


# ============================================================
# 构建 Graph
# ============================================================
def build_graph():
    graph = StateGraph(CodeReviewState)

    graph.add_node("analyze", analyze_node)
    graph.add_node("classify", classify_node)
    graph.add_node("fix", fix_node)
    graph.add_node("report", report_node)

    graph.set_entry_point("analyze")

    # analyze → classify（固定边）
    graph.add_edge("analyze", "classify")

    # classify → 条件路由
    graph.add_conditional_edges(
        "classify",
        route_after_classify,
        {"report": "report", "fix": "fix"}
    )

    # fix → 条件路由（循环的关键）
    graph.add_conditional_edges(
        "fix",
        route_after_fix,
        {"analyze": "analyze", "report": "report"}
    )

    # report → 结束
    graph.add_edge("report", END)

    return graph.compile()


if __name__ == "__main__":
    print("=" * 55)
    print("  LangGraph 示例 02：AI 代码审查员")
    print("=" * 55)
    print()

    app = build_graph()

    bad_code = """
def my_func():
    # TODO: 实现主要逻辑
    pass
"""

    print(f" 待审查代码:\n{bad_code}")
    print("-" * 55)

    result = app.invoke({
        "code": bad_code.strip(),
        "issues": [],
        "severity": "",
        "max_iterations": 3,
        "current_iteration": 0,
    })

    print("-" * 55)
    print(f"[Stats] 最终严重程度: {result['severity']}")
    print(f"[Stats] 修复迭代次数: {result['current_iteration']}")
    print()
    print("[OK] 条件路由 + 循环控制已掌握！")
    print("接下来运行: python 03_tool_agent.py")
