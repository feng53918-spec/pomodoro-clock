import tkinter as tk
from tkinter import messagebox
import json
import os
import subprocess
import threading
import winsound
from datetime import date

STATES = {'FOCUS': '专注中', 'SHORT_BREAK': '短休息', 'LONG_BREAK': '长休息'}
COLORS = {'FOCUS': '#C0392B', 'SHORT_BREAK': '#27AE60', 'LONG_BREAK': '#2471A3'}
DEFAULT_SETTINGS = {'focus': 25, 'short_break': 5, 'long_break': 15, 'pomodoros_before_long': 4}
_STATE_KEY = {'FOCUS': 'focus', 'SHORT_BREAK': 'short_break', 'LONG_BREAK': 'long_break'}
BG = '#FEFEFE'

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE_DIR, 'settings.json')
STATS_FILE = os.path.join(BASE_DIR, 'stats.json')
CREATE_NO_WINDOW = 0x08000000


class PomodoroApp:
    def __init__(self, root):
        self.root = root
        self.root.title('番茄钟')
        self.root.resizable(False, False)
        self.root.configure(bg=BG)

        self.settings = self._load_json(SETTINGS_FILE, DEFAULT_SETTINGS, merge=True)
        self.stats = self._load_json(STATS_FILE, {})

        self.state = 'FOCUS'
        self.cycle_count = 0
        self.running = False
        self._after_id = None
        self._last_state_key = None
        self._init_timer()
        self._build_ui()
        self._center_window()
        self._refresh()
        self._update_count_label()

    # ── data ──────────────────────────────────────────────────────────────

    def _load_json(self, path, default, merge=False):
        try:
            with open(path, encoding='utf-8') as f:
                data = json.load(f)
            return {**default, **data} if merge else data
        except Exception:
            return default.copy()

    def _save_json(self, path, data):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _today_count(self):
        return self.stats.get(str(date.today()), 0)

    def _add_pomodoro(self):
        today = str(date.today())
        self.stats[today] = self.stats.get(today, 0) + 1
        self._save_json(STATS_FILE, self.stats)
        self._update_count_label()

    def _update_count_label(self):
        count = self._today_count()
        dots = '🍅' * min(count, 10) + ('…' if count > 10 else '')
        self.count_lbl.config(text=f'今日完成  {dots}  {count} 个' if count else '今日完成  0 个')

    # ── timer ─────────────────────────────────────────────────────────────

    def _init_timer(self):
        self.remaining = self.settings[_STATE_KEY[self.state]] * 60

    def _tick(self):
        if not self.running:
            return
        if self.remaining > 0:
            self.remaining -= 1
            self._refresh()
            self._after_id = self.root.after(1000, self._tick)
        else:
            self._on_complete()

    def _on_complete(self):
        self.running = False
        self.start_btn.config(text='开始')
        self._play_sound()

        if self.state == 'FOCUS':
            self.cycle_count += 1
            completed = self.cycle_count
            self._add_pomodoro()
            if completed >= self.settings['pomodoros_before_long']:
                self.cycle_count = 0
                self.state = 'LONG_BREAK'
                self._notify('长休息开始', f'完成 {self.settings["pomodoros_before_long"]} 个番茄！休息 {self.settings["long_break"]} 分钟。')
            else:
                self.state = 'SHORT_BREAK'
                self._notify('短休息开始', f'第 {completed} 个番茄完成！休息 {self.settings["short_break"]} 分钟。')
        else:
            self.state = 'FOCUS'
            self._notify('专注开始', f'开始第 {self.cycle_count + 1} 个番茄，加油！')

        self._init_timer()
        self._refresh()

    def toggle(self):
        if self.running:
            self.running = False
            if self._after_id:
                self.root.after_cancel(self._after_id)
            self.start_btn.config(text='继续')
        else:
            self.running = True
            self.start_btn.config(text='暂停')
            self._tick()

    def reset(self):
        self.running = False
        if self._after_id:
            self.root.after_cancel(self._after_id)
        self.state = 'FOCUS'
        self.cycle_count = 0
        self._last_state_key = None
        self._init_timer()
        self.start_btn.config(text='开始')
        self._refresh()
        self._update_count_label()

    # ── notifications ─────────────────────────────────────────────────────

    def _play_sound(self):
        try:
            for freq, dur in [(880, 250), (1100, 250), (880, 350)]:
                winsound.Beep(freq, dur)
        except Exception:
            pass

    def _notify(self, title, body):
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms;"
            "$n = New-Object System.Windows.Forms.NotifyIcon;"
            "$n.Icon = [System.Drawing.SystemIcons]::Information;"
            f"$n.BalloonTipTitle = '{title}';"
            f"$n.BalloonTipText = '{body}';"
            "$n.Visible = $true;"
            "$n.ShowBalloonTip(4000);"
            "Start-Sleep -Milliseconds 4500;"
            "$n.Dispose()"
        )
        def _run():
            try:
                proc = subprocess.Popen(
                    ['powershell', '-WindowStyle', 'Hidden', '-NonInteractive', '-Command', ps],
                    creationflags=CREATE_NO_WINDOW
                )
                proc.wait()
            except Exception:
                pass
        threading.Thread(target=_run, daemon=True).start()

    # ── UI ────────────────────────────────────────────────────────────────

    def _build_ui(self):
        tk.Frame(self.root, bg=BG, height=24).pack()

        self.state_lbl = tk.Label(
            self.root, text='', font=('Microsoft YaHei UI', 12, 'bold'), bg=BG
        )
        self.state_lbl.pack()

        self.time_lbl = tk.Label(
            self.root, text='', font=('Courier New', 64, 'bold'), bg=BG, fg='#2C3E50'
        )
        self.time_lbl.pack(pady=(2, 0))

        self._bar_w, self._bar_h = 300, 10
        self.bar = tk.Canvas(
            self.root, width=self._bar_w, height=self._bar_h, bg=BG, highlightthickness=0
        )
        self.bar.pack(pady=(10, 6))
        self._build_bar_bg()

        self.count_lbl = tk.Label(
            self.root, text='', font=('Microsoft YaHei UI', 10), bg=BG, fg='#95A5A6'
        )
        self.count_lbl.pack(pady=(4, 18))

        btn_frame = tk.Frame(self.root, bg=BG)
        btn_frame.pack()

        self.start_btn = tk.Button(
            btn_frame, text='开始', width=9, font=('Microsoft YaHei UI', 11),
            fg='white', activeforeground='white', relief='flat', bd=0,
            cursor='hand2', command=self.toggle
        )
        self.start_btn.grid(row=0, column=0, padx=6, ipady=7)

        tk.Button(
            btn_frame, text='重置', width=9, font=('Microsoft YaHei UI', 11),
            bg='#ECF0F1', fg='#555', activebackground='#D5D8DC', activeforeground='#333',
            relief='flat', bd=0, cursor='hand2', command=self.reset
        ).grid(row=0, column=1, padx=6, ipady=7)

        tk.Button(
            self.root, text='⚙  设置', font=('Microsoft YaHei UI', 9),
            bg=BG, fg='#BDC3C7', activebackground=BG, activeforeground='#7F8C8D',
            relief='flat', bd=0, cursor='hand2', command=self._open_settings
        ).pack(pady=(14, 24))

    def _build_bar_bg(self):
        c, w, h, r = self.bar, self._bar_w, self._bar_h, self._bar_h // 2
        bg = '#E8EAED'
        c.create_oval(0, 0, h, h, fill=bg, outline='', tags='bg')
        c.create_rectangle(r, 0, w - r, h, fill=bg, outline='', tags='bg')
        c.create_oval(w - h, 0, w, h, fill=bg, outline='', tags='bg')

    def _draw_bar(self, ratio):
        c, w, h = self.bar, self._bar_w, self._bar_h
        c.delete('fg')
        r = h // 2
        color = COLORS[self.state]
        fw = max(int(w * ratio), 0)
        if fw > 0:
            c.create_oval(0, 0, h, h, fill=color, outline='', tags='fg')
            if fw > h:
                c.create_rectangle(r, 0, fw - r, h, fill=color, outline='', tags='fg')
                c.create_oval(fw - h, 0, fw, h, fill=color, outline='', tags='fg')

    def _refresh(self):
        m, s = divmod(self.remaining, 60)
        self.time_lbl.config(text=f'{m:02d}:{s:02d}')

        state_key = (self.state, self.cycle_count)
        if state_key != self._last_state_key:
            color = COLORS[self.state]
            label = STATES[self.state]
            if self.state == 'FOCUS':
                label += f'  ·  第 {self.cycle_count + 1} 个番茄'
            self.state_lbl.config(text=label, fg=color)
            self.start_btn.config(bg=color, activebackground=color)
            self._last_state_key = state_key

        total = self.settings[_STATE_KEY[self.state]] * 60
        self._draw_bar(self.remaining / total if total else 0)

    def _center_window(self):
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        ww = self.root.winfo_width()
        wh = self.root.winfo_height()
        self.root.geometry(f'+{(sw - ww) // 2}+{(sh - wh) // 2 - 60}')

    def _open_settings(self):
        dlg = tk.Toplevel(self.root)
        dlg.title('设置')
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.configure(bg=BG)

        fields = [
            ('专注时长（分钟）', 'focus'),
            ('短休息时长（分钟）', 'short_break'),
            ('长休息时长（分钟）', 'long_break'),
            ('几个番茄后长休息', 'pomodoros_before_long'),
        ]
        entries = {}
        for i, (label, key) in enumerate(fields):
            tk.Label(dlg, text=label, font=('Microsoft YaHei UI', 10), bg=BG).grid(
                row=i, column=0, padx=(24, 12), pady=10, sticky='w'
            )
            var = tk.StringVar(value=str(self.settings[key]))
            tk.Entry(dlg, textvariable=var, width=5, font=('Microsoft YaHei UI', 10),
                     justify='center', relief='solid', bd=1).grid(
                row=i, column=1, padx=(0, 24), pady=10
            )
            entries[key] = var

        def save():
            try:
                new = {k: int(v.get()) for k, v in entries.items()}
                if any(v <= 0 for v in new.values()):
                    raise ValueError
                self.settings.update(new)
                self._save_json(SETTINGS_FILE, self.settings)
                self.reset()
                dlg.destroy()
            except ValueError:
                messagebox.showerror('错误', '请输入有效的正整数', parent=dlg)

        color = COLORS[self.state]
        tk.Button(
            dlg, text='保存', command=save, width=12,
            bg=color, fg='white', activebackground=color, activeforeground='white',
            font=('Microsoft YaHei UI', 10), relief='flat', bd=0
        ).grid(row=len(fields), column=0, columnspan=2, pady=(6, 20), ipady=6)


if __name__ == '__main__':
    root = tk.Tk()
    PomodoroApp(root)
    root.mainloop()
