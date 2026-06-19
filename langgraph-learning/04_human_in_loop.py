"""
04 — Human-in-the-Loop：人机协作
================================
学习目标：
- graph.interrupt() 暂停等待人工输入
- Command(resume=...) 恢复执行
- 审批 / 编辑两种模式

运行：python 04_human_in_loop.py
"""

import os
from typing import TypedDict
from dotenv import load_dotenv

load_dotenv()

from langgraph.graph import StateGraph, END
from langgraph.types import interrupt, Command


# ============================================================
# State 定义
# ============================================================
class EmailState(TypedDict):
    recipient: str
    subject: str
    draft: str
    approved: bool
    edits: str
    final: str


# ============================================================
# Nodes
# ============================================================
def draft_node(state: EmailState) -> dict:
    """节点1：AI 起草邮件"""
    recipient = state["recipient"]
    subject = state["subject"]

    draft = f"""亲爱的 {recipient}：

关于「{subject}」的邮件草稿：

这是我们团队的最新进展汇报。项目进展顺利，各项指标均达到预期。

如有任何问题，欢迎随时联系。

此致
敬礼"""
    print(f"    [起草] 已生成「{subject}」的草稿")
    return {"draft": draft}


def review_node(state: EmailState) -> dict:
    """节点2：人工审核 — 暂停等待用户决策"""
    # ★ interrupt() 会暂停 Graph 执行，把控制权交还调用方
    decision = interrupt({
        "message": "请审核以下邮件草稿",
        "draft": state["draft"],
        "options": [
            {"action": "approve", "label": "[OK] 批准发送"},
            {"action": "edit", "label": "✎ 修改后发送"},
            {"action": "reject", "label": "[REJECT] 取消发送"},
        ]
    })

    if decision["action"] == "approve":
        print(f"  [OK] [审核] 人工批准")
        return {"approved": True}
    elif decision["action"] == "edit":
        print(f"  ✎ [审核] 人工修改: {decision.get('edits', '')}")
        return {"approved": True, "edits": decision.get("edits", "")}
    else:
        print(f"  [REJECT] [审核] 人工拒绝")
        return {"approved": False}


def send_node(state: EmailState) -> dict:
    """节点3：发送邮件"""
    final_text = state["draft"]
    if state.get("edits"):
        final_text += f"\n\n[人工修改]: {state['edits']}"

    print(f"  [Send] [发送] 邮件已发送给 {state['recipient']}")
    print(f"  [Mail] 最终内容:\n{final_text}")
    return {"final": final_text}


def cancel_node(state: EmailState) -> dict:
    """节点4：取消发送"""
    print(f"  [Cancel] [取消] 邮件已取消")
    return {"final": "已取消"}


# ============================================================
# 路由
# ============================================================
def route_after_review(state: EmailState) -> str:
    return "send" if state["approved"] else "cancel"


# ============================================================
# 构建 Graph
# ============================================================
def build_graph():
    graph = StateGraph(EmailState)

    graph.add_node("draft", draft_node)
    graph.add_node("review", review_node)
    graph.add_node("send", send_node)
    graph.add_node("cancel", cancel_node)

    graph.set_entry_point("draft")
    graph.add_edge("draft", "review")
    graph.add_conditional_edges("review", route_after_review, {
        "send": "send",
        "cancel": "cancel",
    })
    graph.add_edge("send", END)
    graph.add_edge("cancel", END)

    return graph.compile()


# ============================================================
# 运行
# ============================================================
if __name__ == "__main__":
    print("=" * 55)
    print("  LangGraph 示例 04：Human-in-the-Loop")
    print("=" * 55)
    print()

    app = build_graph()

    # 初始输入
    config = {"configurable": {"thread_id": "email-001"}}
    initial_state = {
        "recipient": "张经理",
        "subject": "项目进展汇报",
        "draft": "",
        "approved": False,
        "edits": "",
        "final": "",
    }

    print("[Info] 开始起草邮件...")
    print("-" * 55)

    # 第一次运行 — 会停在 review 节点
    # 使用 stream 方式，走到 interrupt 会暂停
    try:
        for event in app.stream(initial_state, config):
            for node_name, node_output in event.items():
                if node_name == "draft":
                    print(f"  草稿完成")
                elif node_name == "review":
                    print()
                    print("  [PAUSE]  执行已暂停，等待人工审核...")
                    print("  ── 模拟人工操作 ──")
    except Exception:
        pass

    # 模拟人工批准
    print()
    print("  [Human] 人工操作: 选择「批准发送」")
    human_decision = Command(resume={"action": "approve"})

    # 恢复执行
    result = app.invoke(human_decision, config)

    print("-" * 55)
    print(f"[Stats] 最终结果: {'已发送' if result.get('final') != '已取消' else '已取消'}")
    print()

    print("[OK] Human-in-the-Loop 已掌握！")
    print("学习建议: 把 action 改成 'edit' 试试看修改模式。")
