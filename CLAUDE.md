# 番茄钟 (Pomodoro Timer)

桌面番茄钟，Python + Tkinter 实现，零外部依赖。

## 运行

```bash
python main.py
```

## 文件

| 文件 | 说明 |
|---|---|
| `main.py` | 主程序（UI、计时器状态机、通知） |
| `settings.json` | 用户配置，首次运行后自动生成 |
| `stats.json` | 每日番茄统计，按日期键存储 |

## 架构

- **状态机**：`FOCUS → SHORT_BREAK → FOCUS → ...`，每 N 个番茄后进入 `LONG_BREAK`
- **计时器**：`root.after(1000, _tick)` 递归调度，暂停时 `after_cancel` 取消
- **通知**：`subprocess.Popen` 启动 PowerShell BalloonTip，非阻塞
- **提示音**：`winsound.Beep()`
- **进度条**：`tk.Canvas` 手绘圆角矩形（两端 oval + 中间 rectangle）

## 依赖

- Python 3.8+（仅标准库）
- Windows 10 / 11（系统通知依赖 PowerShell + System.Windows.Forms）
