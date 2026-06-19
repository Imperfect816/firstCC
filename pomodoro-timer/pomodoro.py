"""
番茄钟 (Pomodoro Timer) — Python GUI 版
功能：专注计时 + 休息计时 + 任务管理
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading
import time
import winsound
import json
import os
from datetime import datetime, timedelta

# ==================== 配置 ====================
WORK_MIN = 25          # 专注时长（分钟）
BREAK_MIN = 5          # 休息时长（分钟）
LONG_BREAK_MIN = 15    # 长休息时长（每4轮后）
CYCLES_BEFORE_LONG = 4 # 几轮后触发长休息
# 数据文件存放在脚本所在目录
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pomodoro_data.json")

# 颜色主题（绿色系）
COLORS = {
    "bg": "#f5faf7",           # 极浅绿背景
    "frame_bg": "#ffffff",
    "work": "#27ae60",         # 专注 — 翠绿
    "break": "#58d68d",        # 休息 — 柔和绿
    "text": "#1e3b2f",         # 深绿文字
    "sub_text": "#6b8a7a",     # 灰绿次要
    "accent": "#1e8449",       # 强调 — 深绿
    "btn_start": "#27ae60",    # 开始按钮 — 翠绿
    "btn_pause": "#f0a500",    # 暂停 — 暖橙（对比色）
    "btn_reset": "#aab7b0",    # 重置 — 灰绿
    "progress": "#27ae60",     # 进度环
}


# ==================== 数据持久化 ====================
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            # 兼容旧版数据（无 history 字段）
            if "history" not in data:
                data["history"] = []
            return data
    return {"tasks": [], "history": []}
    # tasks: [{"name": str, "pomodoros": int}]
    # history: [{"task": str, "date": "YYYY-MM-DD", "time": "HH:MM", "duration_min": int}]


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ==================== 主应用 ====================
class PomodoroApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🍅 番茄钟")
        self.root.geometry("500x620")
        self.root.minsize(420, 520)
        self.root.configure(bg=COLORS["bg"])

        # 状态
        self.remaining_seconds = WORK_MIN * 60
        self.is_running = False
        self.is_work = True        # True=专注, False=休息
        self.cycles_completed = 0
        self.timer_thread = None
        self.data = load_data()
        self.current_task_index = tk.IntVar(value=-1)

        self.build_ui()
        self.update_display()
        self.refresh_task_list()

        # 窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ==================== UI 搭建 ====================
    def build_ui(self):
        # ---- 标题 ----
        title = tk.Label(
            self.root, text="🍅 番茄钟", font=("Microsoft YaHei", 20, "bold"),
            bg=COLORS["bg"], fg=COLORS["text"]
        )
        title.pack(pady=(20, 5))

        # ---- 状态标签 ----
        self.status_label = tk.Label(
            self.root, text="准备开始", font=("Microsoft YaHei", 12),
            bg=COLORS["bg"], fg=COLORS["sub_text"]
        )
        self.status_label.pack()

        # ---- 当前任务指示器 ----
        self.current_task_indicator = tk.Label(
            self.root, text="📌 未选择任务 — 点击下方任务列表选择",
            font=("Microsoft YaHei", 11),
            bg=COLORS["bg"], fg=COLORS["accent"]
        )
        self.current_task_indicator.pack(pady=(6, 0))

        # ---- 圆形进度条区域 ----
        self.canvas = tk.Canvas(
            self.root, width=240, height=240,
            bg=COLORS["bg"], highlightthickness=0
        )
        self.canvas.pack(pady=(10, 5))

        # ---- 计时数字 ----
        self.timer_label = tk.Label(
            self.root, text="25:00", font=("Consolas", 40, "bold"),
            bg=COLORS["bg"], fg=COLORS["text"]
        )
        self.timer_label.pack(pady=(0, 5))

        # ---- 周期信息 ----
        self.cycle_label = tk.Label(
            self.root, text="第 0 轮", font=("Microsoft YaHei", 10),
            bg=COLORS["bg"], fg=COLORS["sub_text"]
        )
        self.cycle_label.pack(pady=(0, 15))

        # ---- 控制按钮 ----
        btn_frame = tk.Frame(self.root, bg=COLORS["bg"])
        btn_frame.pack(pady=(0, 15))

        self.start_btn = tk.Button(
            btn_frame, text="▶  开始", font=("Microsoft YaHei", 12, "bold"),
            bg=COLORS["btn_start"], fg="white", activebackground="#27ae60",
            relief="flat", padx=20, pady=8, cursor="hand2",
            command=self.start
        )
        self.start_btn.pack(side="left", padx=5)

        self.pause_btn = tk.Button(
            btn_frame, text="⏸  暂停", font=("Microsoft YaHei", 12, "bold"),
            bg=COLORS["btn_pause"], fg="white", activebackground="#e67e22",
            relief="flat", padx=20, pady=8, cursor="hand2",
            command=self.pause,
            state="disabled"
        )
        self.pause_btn.pack(side="left", padx=5)

        self.reset_btn = tk.Button(
            btn_frame, text="↺  重置", font=("Microsoft YaHei", 12, "bold"),
            bg=COLORS["btn_reset"], fg="white", activebackground="#8a9e94",
            relief="flat", padx=20, pady=8, cursor="hand2",
            command=self.reset
        )
        self.reset_btn.pack(side="left", padx=5)

        # ---- 分隔线 ----
        separator = ttk.Separator(self.root, orient="horizontal")
        separator.pack(fill="x", padx=30, pady=(5, 10))

        # ---- 任务管理区域 ----
        task_title_frame = tk.Frame(self.root, bg=COLORS["bg"])
        task_title_frame.pack(fill="x", padx=30)

        tk.Label(
            task_title_frame, text="📋 任务列表", font=("Microsoft YaHei", 13, "bold"),
            bg=COLORS["bg"], fg=COLORS["text"]
        ).pack(side="left")

        add_btn = tk.Button(
            task_title_frame, text="＋ 添加任务", font=("Microsoft YaHei", 9),
            bg=COLORS["accent"], fg="white", relief="flat",
            padx=12, pady=4, cursor="hand2",
            command=self.add_task
        )
        add_btn.pack(side="right")

        # 任务列表（Canvas + 可滚动 Frame，每行独立按钮）
        list_container = tk.Frame(self.root, bg=COLORS["frame_bg"], relief="flat", bd=1)
        list_container.pack(fill="both", expand=True, padx=30, pady=(8, 5))

        self.task_canvas = tk.Canvas(
            list_container, bg=COLORS["frame_bg"],
            highlightthickness=0, height=200
        )
        self.task_scrollbar = tk.Scrollbar(
            list_container, orient="vertical", command=self.task_canvas.yview
        )
        self.task_inner_frame = tk.Frame(self.task_canvas, bg=COLORS["frame_bg"])

        self.task_inner_frame.bind("<Configure>",
            lambda e: self.task_canvas.configure(scrollregion=self.task_canvas.bbox("all")))
        self.task_canvas.create_window((0, 0), window=self.task_inner_frame, anchor="nw",
                                        tags=("inner",))
        self.task_canvas.configure(yscrollcommand=self.task_scrollbar.set)

        self.task_canvas.pack(side="left", fill="both", expand=True, padx=(5, 0), pady=5)
        self.task_scrollbar.pack(side="right", fill="y")

        # 鼠标滚轮支持
        self.task_canvas.bind("<Enter>", lambda e: self.task_canvas.bind_all(
            "<MouseWheel>", lambda ev: self.task_canvas.yview_scroll(
                int(-1 * (ev.delta / 120)), "units")))
        self.task_canvas.bind("<Leave>", lambda e: self.task_canvas.unbind_all("<MouseWheel>"))

        # 底部按钮栏
        task_btn_frame = tk.Frame(self.root, bg=COLORS["bg"])
        task_btn_frame.pack(fill="x", padx=30, pady=(0, 20))

        tk.Button(
            task_btn_frame, text="📊 查看历史", font=("Microsoft YaHei", 10),
            bg="#e8f5e9", fg=COLORS["accent"], relief="flat",
            padx=14, pady=5, cursor="hand2",
            command=self.show_history
        ).pack(side="left")

        # 当前选中任务提示
        self.selected_task_label = tk.Label(
            task_btn_frame, text="", font=("Microsoft YaHei", 9),
            bg=COLORS["bg"], fg=COLORS["sub_text"]
        )
        self.selected_task_label.pack(side="right")

        # 任务行缓存（用于刷新时清理）
        self._task_row_widgets = []

    # ==================== 计时逻辑 ====================
    def start(self):
        if self.is_running:
            return

        # 如果没有选中任务，提醒一下
        if self.is_work and self.current_task_index.get() < 0:
            msg = messagebox.askyesno(
                "提示", "你还没有选择任务，番茄钟不计入任何任务。\n\n是否继续？"
            )
            if not msg:
                return

        self.is_running = True
        self.start_btn.config(state="disabled")
        self.pause_btn.config(state="normal")
        self.reset_btn.config(state="normal")

        if self.is_work:
            self.status_label.config(text="🍅 专注中...", fg=COLORS["work"])
            # 更新任务指示器
            task_idx = self.current_task_index.get()
            if task_idx >= 0 and task_idx < len(self.data["tasks"]):
                task = self.data["tasks"][task_idx]
                self.current_task_indicator.config(
                    text=f"📌 专注中：{task['name']}",
                    fg=COLORS["work"]
                )
            else:
                self.current_task_indicator.config(
                    text="📌 专注中（无任务）",
                    fg=COLORS["work"]
                )
        else:
            self.status_label.config(text="☕ 休息中...", fg=COLORS["break"])
            self.current_task_indicator.config(
                text="☕ 休息中...",
                fg=COLORS["break"]
            )

        self.timer_thread = threading.Thread(target=self._countdown, daemon=True)
        self.timer_thread.start()

    def _countdown(self):
        while self.is_running and self.remaining_seconds > 0:
            time.sleep(1)
            if not self.is_running:
                return
            self.remaining_seconds -= 1
            self.root.after(0, self.update_display)

        if self.is_running:
            self.root.after(0, self._timer_finished)

    def _timer_finished(self):
        self.is_running = False
        self.start_btn.config(state="normal")
        self.pause_btn.config(state="disabled")

        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)

        if self.is_work:
            # 专注完成 → 计入当前任务
            self.cycles_completed += 1
            task_idx = self.current_task_index.get()
            if task_idx >= 0:
                self.data["tasks"][task_idx]["pomodoros"] += 1
                # 写入历史记录
                now = datetime.now()
                self.data["history"].append({
                    "task": self.data["tasks"][task_idx]["name"],
                    "date": now.strftime("%Y-%m-%d"),
                    "time": now.strftime("%H:%M"),
                    "duration_min": WORK_MIN,
                })
                save_data(self.data)
                self.refresh_task_list()

            # 判断接下来是普通休息还是长休息
            if self.cycles_completed % CYCLES_BEFORE_LONG == 0:
                self.is_work = False
                self.remaining_seconds = LONG_BREAK_MIN * 60
                messagebox.showinfo(
                    "🎉 恭喜！",
                    f"已完成 {self.cycles_completed} 轮专注！\n享受 {LONG_BREAK_MIN} 分钟的长休息吧～"
                )
            else:
                self.is_work = False
                self.remaining_seconds = BREAK_MIN * 60
                messagebox.showinfo("✅ 专注完成", "休息一下吧，5 分钟后继续！")
        else:
            # 休息完成 → 进入下一轮专注
            self.is_work = True
            self.remaining_seconds = WORK_MIN * 60
            messagebox.showinfo("☕ 休息结束", "休息时间到，开始新一轮专注吧！")

        self.update_display()

    def pause(self):
        self.is_running = False
        self.start_btn.config(state="normal")
        self.pause_btn.config(state="disabled")
        self.status_label.config(text="⏸ 已暂停", fg=COLORS["sub_text"])
        # 还原任务指示器
        self._restore_task_indicator()

    def reset(self):
        self.is_running = False
        self.start_btn.config(state="normal")
        self.pause_btn.config(state="disabled")
        self.is_work = True
        self.remaining_seconds = WORK_MIN * 60
        self.status_label.config(text="准备开始", fg=COLORS["sub_text"])
        self._restore_task_indicator()
        self.update_display()

    def _restore_task_indicator(self):
        """还原任务指示器到非计时状态"""
        idx = self.current_task_index.get()
        if idx >= 0 and idx < len(self.data["tasks"]):
            task = self.data["tasks"][idx]
            self.current_task_indicator.config(
                text=f"📌 当前任务：{task['name']}  （🍅×{task['pomodoros']}）",
                fg=COLORS["accent"]
            )
        else:
            self.current_task_indicator.config(
                text="📌 未选择任务 — 点击下方任务列表选择",
                fg=COLORS["sub_text"]
            )

    # ==================== 显示更新 ====================
    def update_display(self):
        """更新计时器显示和进度环"""
        minutes = self.remaining_seconds // 60
        seconds = self.remaining_seconds % 60
        self.timer_label.config(text=f"{minutes:02d}:{seconds:02d}")

        # 计算总时长和进度
        if self.is_work:
            total = WORK_MIN * 60
            color = COLORS["work"]
        else:
            # 判断当前休息类型
            if self.cycles_completed % CYCLES_BEFORE_LONG == 0 and self.cycles_completed > 0:
                total = LONG_BREAK_MIN * 60
            else:
                total = BREAK_MIN * 60
            color = COLORS["break"]

        # 更新周期显示
        if self.is_work:
            self.cycle_label.config(text=f"第 {self.cycles_completed} 轮  |  目标 {WORK_MIN} 分钟")
        else:
            if self.cycles_completed % CYCLES_BEFORE_LONG == 0 and self.cycles_completed > 0:
                self.cycle_label.config(text=f"长休息  |  {LONG_BREAK_MIN} 分钟")
            else:
                self.cycle_label.config(text=f"短休息  |  {BREAK_MIN} 分钟")

        if self.is_running:
            if self.is_work:
                self.status_label.config(text="🍅 专注中...", fg=COLORS["work"])
            else:
                self.status_label.config(text="☕ 休息中...", fg=COLORS["break"])

        # 绘制进度环
        self._draw_progress(total, color)

    def _draw_progress(self, total_seconds, color):
        """绘制圆形进度环"""
        self.canvas.delete("all")
        cx, cy = 120, 120
        r = 90
        width = 12

        # 背景环
        self.canvas.create_arc(
            cx - r, cy - r, cx + r, cy + r,
            start=90, extent=360, width=width,
            outline="#d5e8da", style="arc"
        )

        if total_seconds > 0:
            progress = 1 - (self.remaining_seconds / total_seconds)
            extent = 360 * progress
            if extent > 0:
                self.canvas.create_arc(
                    cx - r, cy - r, cx + r, cy + r,
                    start=90, extent=-extent, width=width,
                    outline=color, style="arc"
                )

        # 中心文字
        if self.is_work:
            self.canvas.create_text(cx, cy - 8, text="专注", font=("Microsoft YaHei", 14),
                                    fill=COLORS["text"])
        else:
            self.canvas.create_text(cx, cy - 8, text="休息", font=("Microsoft YaHei", 14),
                                    fill=COLORS["text"])
        pct = int((1 - self.remaining_seconds / max(total_seconds, 1)) * 100)
        self.canvas.create_text(cx, cy + 18, text=f"{pct}%", font=("Consolas", 16),
                                fill=color)

    # ==================== 任务管理 ====================
    def add_task(self):
        name = simpledialog.askstring("添加任务", "请输入任务名称：", parent=self.root)
        if name and name.strip():
            self.data["tasks"].append({"name": name.strip(), "pomodoros": 0})
            save_data(self.data)
            self.refresh_task_list()

    def start_for_task(self, idx):
        """为指定任务开始计时"""
        if self.is_running:
            messagebox.showinfo("提示", "计时器正在运行，请先暂停或等待完成。")
            return
        self.current_task_index.set(idx)
        self._highlight_task_row(idx)
        self.start()

    def _on_task_click(self, idx):
        """单击任务行 → 选中"""
        if self.is_running:
            return  # 计时中不允许切换
        self.current_task_index.set(idx)
        self._highlight_task_row(idx)

    def _on_task_right_click(self, event, idx):
        """右键任务行 → 弹出菜单"""
        self.current_task_index.set(idx)
        self._highlight_task_row(idx)
        menu = tk.Menu(self.root, tearoff=0, font=("Microsoft YaHei", 10))
        menu.add_command(label="▶ 开始此任务", command=lambda: self.start_for_task(idx))
        menu.add_command(label="✎ 重命名", command=self.rename_task)
        menu.add_separator()
        menu.add_command(label="🗑 删除", command=self.delete_task)
        menu.post(event.x_root, event.y_root)

    def _highlight_task_row(self, idx):
        """高亮选中的任务行"""
        for i, widgets in enumerate(self._task_row_widgets):
            row_frame = widgets["frame"]
            if i == idx:
                row_frame.configure(bg="#c8e6d0")  # 浅绿高亮
            else:
                row_frame.configure(bg=COLORS["frame_bg"])
        # 更新底部提示
        if 0 <= idx < len(self.data["tasks"]):
            task = self.data["tasks"][idx]
            self.selected_task_label.config(text=f"已选中: {task['name']}")
            self.current_task_indicator.config(
                text=f"📌 当前任务：{task['name']}  （🍅×{task['pomodoros']}）",
                fg=COLORS["accent"]
            )

    def refresh_task_list(self):
        """刷新任务卡片列表"""
        # 清除旧组件
        for w in self._task_row_widgets:
            w["frame"].destroy()
        self._task_row_widgets.clear()

        if not self.data["tasks"]:
            empty_label = tk.Label(
                self.task_inner_frame,
                text="暂无任务，点击「＋ 添加任务」开始",
                font=("Microsoft YaHei", 10),
                bg=COLORS["frame_bg"], fg=COLORS["sub_text"]
            )
            empty_label.pack(pady=30)
            self._task_row_widgets.append({"frame": empty_label, "button": None})
            return

        for i, task in enumerate(self.data["tasks"]):
            row = tk.Frame(self.task_inner_frame, bg=COLORS["frame_bg"],
                           cursor="hand2", padx=12, pady=8)
            row.pack(fill="x")

            # 左侧：任务名 + 番茄数
            info_frame = tk.Frame(row, bg=COLORS["frame_bg"])
            info_frame.pack(side="left", fill="x", expand=True)

            # 单击选中
            row.bind("<Button-1>", lambda e, idx=i: self._on_task_click(idx))
            info_frame.bind("<Button-1>", lambda e, idx=i: self._on_task_click(idx))

            # 右键菜单
            row.bind("<Button-3>", lambda e, idx=i: self._on_task_right_click(e, idx))
            info_frame.bind("<Button-3>", lambda e, idx=i: self._on_task_right_click(e, idx))

            tk.Label(
                info_frame, text=task["name"],
                font=("Microsoft YaHei", 11, "bold"),
                bg=COLORS["frame_bg"], fg=COLORS["text"]
            ).pack(anchor="w")

            tk.Label(
                info_frame, text=f"🍅 × {task['pomodoros']}",
                font=("Microsoft YaHei", 9),
                bg=COLORS["frame_bg"], fg=COLORS["sub_text"]
            ).pack(anchor="w")

            # 右侧：开始 + 重命名 + 删除
            btn_group = tk.Frame(row, bg=COLORS["frame_bg"])
            btn_group.pack(side="right")

            start_btn = tk.Button(
                btn_group, text="▶ 开始", font=("Microsoft YaHei", 10, "bold"),
                bg=COLORS["btn_start"], fg="white",
                activebackground="#27ae60",
                relief="flat", padx=14, pady=6, cursor="hand2",
                command=lambda idx=i: self.start_for_task(idx)
            )
            start_btn.pack(side="left", padx=(10, 4))

            rename_btn = tk.Button(
                btn_group, text="✎", font=("Microsoft YaHei", 10, "bold"),
                bg="#e8f0eb", fg=COLORS["text"],
                activebackground="#d0dcd3",
                relief="flat", padx=10, pady=6, cursor="hand2",
                command=lambda idx=i: self.rename_task_by_index(idx)
            )
            rename_btn.pack(side="left", padx=2)

            del_btn = tk.Button(
                btn_group, text="✕", font=("Microsoft YaHei", 10, "bold"),
                bg="#fdebd0", fg="#e67e22",
                activebackground="#fad7a0",
                relief="flat", padx=10, pady=6, cursor="hand2",
                command=lambda idx=i: self.delete_task_by_index(idx)
            )
            del_btn.pack(side="left", padx=2)

            # 分隔线（非最后一项）
            if i < len(self.data["tasks"]) - 1:
                sep = tk.Frame(self.task_inner_frame, bg="#d5e8da", height=1)
                sep.pack(fill="x", padx=10)

            self._task_row_widgets.append(
                {"frame": row, "button": start_btn, "rename_button": rename_btn, "del_button": del_btn})

        # 恢复选中高亮
        cur = self.current_task_index.get()
        if 0 <= cur < len(self.data["tasks"]):
            self._highlight_task_row(cur)

    def rename_task(self):
        idx = self.current_task_index.get()
        if idx < 0 or idx >= len(self.data["tasks"]):
            messagebox.showwarning("提示", "请先选中一个任务（点击任务行）")
            return
        self.rename_task_by_index(idx)

    def rename_task_by_index(self, idx):
        """直接按索引重命名任务（供行内按钮调用）"""
        if idx < 0 or idx >= len(self.data["tasks"]):
            return
        old_name = self.data["tasks"][idx]["name"]
        name = simpledialog.askstring(
            "重命名任务", "请输入新名称：",
            initialvalue=old_name,
            parent=self.root
        )
        if name and name.strip():
            new_name = name.strip()
            self.data["tasks"][idx]["name"] = new_name
            for entry in self.data["history"]:
                if entry["task"] == old_name:
                    entry["task"] = new_name
            save_data(self.data)
            self.refresh_task_list()

    def delete_task(self):
        idx = self.current_task_index.get()
        if idx < 0 or idx >= len(self.data["tasks"]):
            messagebox.showwarning("提示", "请先选中一个任务（点击任务行）")
            return
        self.delete_task_by_index(idx)

    def delete_task_by_index(self, idx):
        """直接按索引删除任务（供行内删除按钮调用）"""
        if idx < 0 or idx >= len(self.data["tasks"]):
            return
        task = self.data["tasks"][idx]
        history_count = sum(1 for e in self.data["history"] if e["task"] == task["name"])
        msg = f"确定要删除任务「{task['name']}」吗？\n已完成 {task['pomodoros']} 个番茄"
        if history_count > 0:
            msg += f"\n\n该任务有 {history_count} 条历史记录。\n删除任务后这些记录将保留但无法关联。"
        ok = messagebox.askyesno("确认删除", msg)
        if ok:
            del self.data["tasks"][idx]
            save_data(self.data)
            self.current_task_index.set(-1)
            self.refresh_task_list()
            self.selected_task_label.config(text="")
            self.current_task_indicator.config(
                text="📌 未选择任务 — 点击任务行选择",
                fg=COLORS["sub_text"]
            )

    def on_task_select(self, event):
        """保留接口兼容性（已不再使用 Listbox）"""
        pass

    def on_task_double_click(self, event):
        """保留接口兼容性（已不再使用 Listbox）"""
        pass

    # ==================== 历史记录窗口 ====================
    def show_history(self):
        """打开历史记录窗口"""
        win = tk.Toplevel(self.root)
        win.title("📊 历史记录")
        win.geometry("560x480")
        win.configure(bg=COLORS["bg"])
        win.resizable(True, True)
        win.transient(self.root)
        win.grab_set()

        # 标题
        tk.Label(
            win, text="📊 番茄钟历史记录", font=("Microsoft YaHei", 16, "bold"),
            bg=COLORS["bg"], fg=COLORS["text"]
        ).pack(pady=(15, 10))

        # ---- 筛选栏 ----
        filter_frame = tk.Frame(win, bg=COLORS["bg"])
        filter_frame.pack(fill="x", padx=20, pady=(0, 10))

        self.filter_var = tk.StringVar(value="all")

        tk.Label(
            filter_frame, text="筛选：", font=("Microsoft YaHei", 10),
            bg=COLORS["bg"], fg=COLORS["sub_text"]
        ).pack(side="left")

        today_str = datetime.now().strftime("%Y-%m-%d")
        today_label = f"今天 ({today_str})"

        for label, value in [
            (today_label, "today"),
            ("本周", "week"),
            ("全部", "all"),
        ]:
            tk.Radiobutton(
                filter_frame, text=label, variable=self.filter_var, value=value,
                font=("Microsoft YaHei", 10), bg=COLORS["bg"],
                activebackground=COLORS["bg"],
                command=lambda: self._refresh_history(tree, stats_label)
            ).pack(side="left", padx=(15, 0))

        # ---- 表格 ----
        tree_frame = tk.Frame(win, bg=COLORS["frame_bg"], relief="flat", bd=1)
        tree_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        columns = ("date", "time", "task", "duration")
        tree = ttk.Treeview(
            tree_frame, columns=columns, show="headings",
            selectmode="browse", height=10
        )
        tree.heading("date", text="日期", anchor="center")
        tree.heading("time", text="时间", anchor="center")
        tree.heading("task", text="任务", anchor="w")
        tree.heading("duration", text="时长", anchor="center")

        tree.column("date", width=100, anchor="center")
        tree.column("time", width=70, anchor="center")
        tree.column("task", width=250, anchor="w")
        tree.column("duration", width=80, anchor="center")

        # 滚动条
        v_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=v_scroll.set)
        tree.pack(side="left", fill="both", expand=True, padx=(5, 0), pady=5)
        v_scroll.pack(side="right", fill="y")

        # 奇偶行交替色
        tree.tag_configure("odd", background="#f0f7f2")
        tree.tag_configure("even", background="#ffffff")

        # ---- 统计 ----
        stats_label = tk.Label(
            win, text="", font=("Microsoft YaHei", 11),
            bg=COLORS["bg"], fg=COLORS["text"], justify="center"
        )
        stats_label.pack(pady=(5, 10))

        # ---- 清空按钮 ----
        clear_btn = tk.Button(
            win, text="清空全部历史", font=("Microsoft YaHei", 9),
            bg="#fdebd0", fg="#e67e22", relief="flat",
            padx=12, pady=4, cursor="hand2",
            command=lambda: self._clear_history(win, tree, stats_label)
        )
        clear_btn.pack(pady=(0, 15))

        self._refresh_history(tree, stats_label)

    def _refresh_history(self, tree, stats_label):
        """根据筛选条件刷新历史表格"""
        tree.delete(*tree.get_children())
        filter_mode = self.filter_var.get()
        now = datetime.now()
        today_str = now.strftime("%Y-%m-%d")

        # 计算本周一的日期
        monday = (now - timedelta(days=now.weekday())).strftime("%Y-%m-%d")

        filtered = []
        for entry in self.data["history"]:
            if filter_mode == "today" and entry["date"] != today_str:
                continue
            if filter_mode == "week" and entry["date"] < monday:
                continue
            filtered.append(entry)

        # 倒序显示（最新在上）
        for i, entry in enumerate(reversed(filtered)):
            tag = "odd" if i % 2 else "even"
            tree.insert("", "end", values=(
                entry["date"],
                entry["time"],
                entry["task"],
                f"{entry.get('duration_min', WORK_MIN)} 分钟",
            ), tags=(tag,))

        # 统计
        total = len(filtered)
        total_min = sum(e.get("duration_min", WORK_MIN) for e in filtered)
        unique_tasks = len(set(e["task"] for e in filtered))

        if filter_mode == "today":
            desc = f"今天  "
        elif filter_mode == "week":
            desc = f"本周 ({monday} 起)  "
        else:
            desc = "累计  "

        stats_label.config(
            text=f"{desc}—  共 {total} 个番茄  |  {total_min} 分钟  |  {unique_tasks} 个任务",
            fg=COLORS["text"]
        )

    def _clear_history(self, win, tree, stats_label):
        """清空全部历史记录"""
        ok = messagebox.askyesno(
            "确认清空", "确定要清空全部历史记录吗？\n\n此操作不可撤销！",
            parent=win
        )
        if ok:
            self.data["history"].clear()
            save_data(self.data)
            self._refresh_history(tree, stats_label)
            # 也重置任务番茄计数
            for task in self.data["tasks"]:
                task["pomodoros"] = 0
            save_data(self.data)
            self.refresh_task_list()

    # ==================== 关闭 ====================
    def on_close(self):
        self.is_running = False
        save_data(self.data)
        self.root.destroy()


# ==================== 入口 ====================
if __name__ == "__main__":
    root = tk.Tk()
    app = PomodoroApp(root)
    root.mainloop()
