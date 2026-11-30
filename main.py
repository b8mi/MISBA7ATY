from datetime import date
from pathlib import Path

import json
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

DEFAULT_GOAL = 33
SAVE_FILE = Path.home() / ".tasbeeh_custom_counts.json"

WHITE = "#ffffff"
GOLD = "#e9c575"
BG = "#10211d"
PANEL = "#21443a"

PHRASES = [
    "سُبْحَانَ اللَّهِ",
    "الْحَمْدُ لِلَّهِ",
    "اللَّهُ أَكْبَرُ",
    "أَسْتَغْفِرُ اللَّهَ",
    "لَا إِلَهَ إِلَّا اللَّهُ"
]


class TasbeehApp:
    def __init__(self, root):
        self.root = root
        root.geometry("420x680")
        root.resizable(False, False)
        root.title("مسبحتي")
        root.configure(bg=BG)

        self.data = self.load_data()
        self.daily = self.data.get("daily", {})
        self.goals = self.data.get("goals", {})
        self.counts = self.data.get("counts", {})
        self.phrases = list(dict.fromkeys([*PHRASES, *self.data.get("phrases", [])]))

        self.redo_history = {}
        self.undo_history = {}

        for phrase in self.phrases:
            self.initialize_phrase(phrase)

        selected = self.data.get("selected", self.phrases[0])

        self.phrase = tk.StringVar(
            value=selected if selected in self.phrases else self.phrases[0]
        )

        self.build_interface()
        self.bind_keys()
        self.refresh()

        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def refresh(self):
        phrase = self.phrase.get()
        goal = self.goals[phrase]
        count = self.counts[phrase]

        remaining = max(goal - count, 0)
        percentage = 100 * (count / goal)

        self.counter.config(text=f"{count:,}")
        self.goal_label.config(text=f"الهدف: {goal:,}")
        self.progress["value"] = min(100, percentage)

        if count < goal:
            status = f"المتبقي: {remaining:,}"
        else:
            status = "تم تحقيق الهدف!"

        self.progress_label.config(text=f"{percentage:.1f}% — {status}")

        today = date.today().isoformat()
        total_count = sum(sum(records.values()) for records in self.daily.values())
        today_count = sum(self.daily.get(today, {}).values())

        self.today_label.config(text=f"تسبيحات اليوم: {today_count:,}")
        self.total_label.config(text=f"إجمالي التسبيحات: {total_count:,}")

    def refresh_and_save(self):
        self.refresh()
        self.save_data()

    def increment(self):
        phrase = self.phrase.get()
        next_count = 1 + self.counts[phrase]

        self.change_count(next_count, 1)

        if self.goals[phrase] == next_count:
            self.root.bell()

    def change_count(self, new_count, daily_delta=0):
        phrase = self.phrase.get()
        day = date.today().isoformat()
        new_count = max(new_count, 0)
        previous = self.counts[phrase]

        if new_count == previous:
            return

        action = (previous, new_count, daily_delta, day)

        self.undo_history[phrase].append(action)
        self.redo_history[phrase].clear()

        self.counts[phrase] = new_count
        self.update_daily(phrase, daily_delta, day)

        self.refresh_and_save()

    def undo(self):
        phrase = self.phrase.get()

        history = self.undo_history[phrase]
        if not history:
            return

        action = history.pop()
        previous, current, delta, day = action

        self.redo_history[phrase].append(action)
        self.counts[phrase] = previous
        self.update_daily(phrase, -delta, day)

        self.refresh_and_save()

    def redo(self):
        phrase = self.phrase.get()

        history = self.redo_history[phrase]
        if not history:
            return

        action = history.pop()
        previous, current, delta, day = action

        self.undo_history[phrase].append(action)
        self.counts[phrase] = current
        self.update_daily(phrase, delta, day)

        self.refresh_and_save()

    def reset(self):
        phrase = self.phrase.get()

        if self.counts[phrase] != 0:
            if messagebox.askyesno("تأكيد", "هل تريد تصفير العداد؟"):
                self.change_count(0)

    def update_daily(self, phrase, amount, day):
        records = self.daily.setdefault(day, {})
        records[phrase] = max(amount + records.get(phrase, 0), 0)

    def select_phrase(self, phrase):
        self.phrase.set(phrase)
        self.switch_phrase(phrase)

    def switch_phrase(self, phrase=None):
        self.refresh_and_save()

    def add_custom_phrase(self):
        phrase = simpledialog.askstring(
            "إضافة ذكر",
            "أدخل الذكر الجديد:",
            parent=self.root
        )

        if phrase is None or not (phrase := phrase.strip()):
            return

        if phrase not in self.phrases:
            self.phrases.append(phrase)
            self.initialize_phrase(phrase)
            self.menu["menu"].add_command(
                command=lambda p=phrase: self.select_phrase(p),
                label=phrase
            )

        self.select_phrase(phrase)

    def initialize_phrase(self, phrase):
        self.goals.setdefault(phrase, DEFAULT_GOAL)
        self.counts.setdefault(phrase, 0)
        self.redo_history.setdefault(phrase, [])
        self.undo_history.setdefault(phrase, [])

    def set_goal(self, goal):
        phrase = self.phrase.get()
        self.goals[phrase] = goal

        self.refresh_and_save()

    def custom_goal(self):
        goal = simpledialog.askinteger(
            "هدف مخصص",
            "أدخل عدد التسبيحات:",
            parent=self.root,
            minvalue=1,
            maxvalue=1000000
        )

        if goal is not None:
            self.set_goal(goal)

    def build_interface(self):
        self.label(
            self.root, "مِسْبَحَتِي", 28, GOLD, True
        ).pack(pady=(18, 12))

        sections = (
            self.build_phrase_selector,
            self.build_counter,
            self.build_goal_controls,
            self.build_actions,
            self.build_statistics
        )

        for build in sections:
            build()

    def build_statistics(self):
        frame = tk.Frame(self.root, bg=PANEL, padx=15, pady=10)
        frame.pack(fill="x", padx=25, pady=10)

        self.today_label = self.label(frame, "", 12)
        self.today_label.pack()

        self.total_label = self.label(frame, "", 12, GOLD)
        self.total_label.pack(pady=5)

        self.label(
            self.root,
            "Space: +1   |   Ctrl+Z: Undo   |   Ctrl+Y: Redo",
            9,
            GOLD
        ).pack(pady=4)

    def build_actions(self):
        frame = tk.Frame(self.root, bg=BG)
        frame.pack(pady=10)

        actions = (
            ("تراجع", self.undo),
            ("إعادة", self.redo),
            ("تصفير", self.reset)
        )

        for text, command in actions:
            self.button(frame, text, command).pack(padx=4, side="left")

    def build_goal_controls(self):
        frame = tk.Frame(self.root, bg=BG)
        frame.pack(pady=5)

        for goal in (33, 100):
            self.button(
                frame,
                str(goal),
                lambda value=goal: self.set_goal(value)
            ).pack(padx=4, side="left")

        self.button(
            frame,
            "هدف مخصص",
            self.custom_goal
        ).pack(side="left", padx=4)

    def build_counter(self):
        self.counter = self.label(self.root, "0", 58, GOLD, True)
        self.counter.pack(pady=(12, 0))

        self.goal_label = self.label(self.root, "", 14)
        self.goal_label.pack()

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Tasbeeh.Horizontal.TProgressbar",
            troughcolor=PANEL,
            background=GOLD,
            borderwidth=0,
            lightcolor=GOLD,
            darkcolor=GOLD
        )

        self.progress = ttk.Progressbar(
            self.root,
            length=330,
            maximum=100,
            style="Tasbeeh.Horizontal.TProgressbar"
        )

        self.progress.pack(pady=12)

        self.progress_label = self.label(self.root, "", 12, GOLD)
        self.progress_label.pack()

        self.count_button = tk.Button(
            self.root,
            text="سَبِّحْ",
            command=self.increment,
            font=("Arial", 24, "bold"),
            bg=GOLD,
            fg=BG,
            activebackground="#f5dca0",
            relief="flat",
            cursor="hand2",
            width=14,
            height=2
        )

        self.count_button.pack(pady=15)

    def build_phrase_selector(self):
        self.menu = tk.OptionMenu(
            self.root,
            self.phrase,
            *self.phrases,
            command=self.switch_phrase
        )

        self.menu.config(
            bg=PANEL,
            fg=WHITE,
            font=("Arial", 16),
            highlightthickness=0,
            width=24
        )

        self.menu["menu"].config(
            bg=PANEL,
            fg=WHITE,
            font=("Arial", 14)
        )

        self.menu.pack(pady=5)

        self.button(
            self.root,
            "+ إضافة ذكر",
            self.add_custom_phrase
        ).pack(pady=5)

    def bind_keys(self):
        self.root.bind("<space>", self.keyboard_increment)
        self.root.bind("<Control-z>", lambda event: self.undo())
        self.root.bind("<Control-y>", lambda event: self.redo())

    def keyboard_increment(self, event):
        self.increment()
        return "break"

    def button(self, parent, text, command, size=12):
        return tk.Button(
            parent,
            command=command,
            text=text,
            fg=WHITE,
            bg=PANEL,
            font=("Arial", size, "bold"),
            relief="flat",
            cursor="hand2",
            activeforeground=BG,
            activebackground=GOLD,
            pady=8,
            padx=12
        )

    def label(self, parent, text, size=12, color=WHITE, bold=False):
        weight = "bold" if bold else "normal"

        return tk.Label(
            parent,
            fg=color,
            bg=parent.cget("bg"),
            font=("Arial", size, weight),
            text=text
        )

    def save_data(self):
        temp = SAVE_FILE.with_suffix(".tmp")

        data = {
            "phrases": self.phrases,
            "counts": self.counts,
            "goals": self.goals,
            "daily": self.daily,
            "selected": self.phrase.get()
        }

        try:
            serialized = json.dumps(
                data,
                indent=4,
                ensure_ascii=False
            )

            temp.write_text(serialized, encoding="utf-8")
            temp.replace(SAVE_FILE)

        except OSError as error:
            messagebox.showerror("خطأ في الحفظ", str(error))

    def load_data(self):
        try:
            data = json.loads(
                SAVE_FILE.read_text(encoding="utf-8")
            )

        except (ValueError, OSError):
            return {}

        return data if isinstance(data, dict) else {}

    def close(self):
        self.save_data()
        self.root.destroy()


def main():
    root = tk.Tk()
    TasbeehApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
