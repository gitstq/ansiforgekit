# AnsiForgeKit

零依賴 Python 3 ANSI 跳脫序列工具：產生顏色/樣式（SGR）、移動游標、清屏、去除 ANSI 還原純文字、計算可見寬度（中文等寬字元按 2 欄）。

> 原名 AnsiKit 已被占用，故改名 AnsiForgeKit。

## 功能

- **樣式**：`style(text, fg=..., bg=..., styles=[...])`，顏色可為名稱（`red`、`bright_cyan`）、256 色索引、`#ff8000` 十六進位或 `(r,g,b)` 真彩色；樣式含 bold/dim/italic/underline/blink/reverse/hidden/strikethrough。
- **快捷函式**：`bold`、`italic`、`underline`、`red`、`green` 等；底層 `sgr(*codes)`、`fg256/bg256`、`fg_rgb/bg_rgb`、`parse_hex`。
- **游標與螢幕**：`cursor_up/down/left/right`、`move_to(row,col)`、`clear_screen/clear_line`、`hide_cursor/show_cursor`、`save_cursor/restore_cursor`、`set_title`、`hyperlink`（OSC 8）。
- **解析**：`strip_ansi` 去除 CSI/OSC/字元集等全部跳脫序列；`has_ansi`、`find_sequences`、`describe` 列出序列明細。
- **可見寬度**：`visible_width`（東亞寬字元 2 欄、組合字元 0 欄、Tab 按 8 欄對齊、多行取最長行）、`pad_visible`（左/右/置中補齊）、`truncate_visible`（按欄截斷並保留樣式重設）。

## 用法

```python
from ansiforgekit import style, bold, strip_ansi, visible_width, pad_visible

print(style("警告", fg="bright_yellow", styles=["bold"]))
print(style("橙色", fg="#ff8000"))
print(strip_ansi(bold("hi")))          # hi
print(visible_width("中文a"))           # 5
print(pad_visible(style("hi", fg="red"), 6))  # 可見寬度 6
```

## CLI

```bash
python3 ansiforgekit.py style --fg red --style bold hello
python3 ansiforgekit.py style --fg '#ff8000' 橙色
printf '\033[32mok\033[0m\n' | python3 ansiforgekit.py strip
python3 ansiforgekit.py width 中文abc        # 7
python3 ansiforgekit.py pad 10 --align center hi
python3 ansiforgekit.py truncate 5 "hello world"
python3 ansiforgekit.py codes
python3 ansiforgekit.py demo
python3 ansiforgekit.py link https://example.com 範例
```

## 測試

```bash
python3 -m unittest discover -s tests -v
```

## 授權

MIT，見 [LICENSE](LICENSE)。
