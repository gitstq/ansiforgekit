# AnsiForgeKit

零依赖 Python 3 ANSI 转义序列工具：生成颜色/样式（SGR）、移动光标、清屏、去 ANSI 还原纯文本、计算可见宽度（中文等宽字符按 2 列）。

> 原名 AnsiKit 已被占用，故改名 AnsiForgeKit。

## 功能

- **样式**：`style(text, fg=..., bg=..., styles=[...])`，颜色可为名称（`red`、`bright_cyan`）、256 色索引、`#ff8000` 十六进制或 `(r,g,b)` 真彩色；样式含 bold/dim/italic/underline/blink/reverse/hidden/strikethrough。
- **快捷函数**：`bold`、`italic`、`underline`、`red`、`green` 等；底层 `sgr(*codes)`、`fg256/bg256`、`fg_rgb/bg_rgb`、`parse_hex`。
- **光标与屏幕**：`cursor_up/down/left/right`、`move_to(row,col)`、`clear_screen/clear_line`、`hide_cursor/show_cursor`、`save_cursor/restore_cursor`、`set_title`、`hyperlink`（OSC 8）。
- **解析**：`strip_ansi` 去除 CSI/OSC/字符集等全部转义序列；`has_ansi`、`find_sequences`、`describe` 列出序列明细。
- **可见宽度**：`visible_width`（东亚宽字符 2 列、组合字符 0 列、Tab 按 8 列对齐、多行取最长行）、`pad_visible`（左/右/居中补齐）、`truncate_visible`（按列截断并保留样式重置）。

## 用法

```python
from ansiforgekit import style, bold, strip_ansi, visible_width, pad_visible

print(style("警告", fg="bright_yellow", styles=["bold"]))
print(style("橙色", fg="#ff8000"))
print(strip_ansi(bold("hi")))          # hi
print(visible_width("中文a"))           # 5
print(pad_visible(style("hi", fg="red"), 6))  # 可见宽度 6
```

## CLI

```bash
python3 ansiforgekit.py style --fg red --style bold hello
python3 ansiforgekit.py style --fg '#ff8000' 橙色
printf '\033[32mok\033[0m\n' | python3 ansiforgekit.py strip
python3 ansiforgekit.py width 中文abc        # 7
python3 ansiforgekit.py pad 10 --align center hi
python3 ansiforgekit.py truncate 5 "hello world"
python3 ansiforgekit.py describe "$(printf '\033[31mx\033[0m')"
python3 ansiforgekit.py codes
python3 ansiforgekit.py demo
python3 ansiforgekit.py link https://example.com 示例
```

## 测试

```bash
python3 -m unittest discover -s tests -v
```

## 许可

MIT，见 [LICENSE](LICENSE)。
