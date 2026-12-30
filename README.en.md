# AnsiForgeKit

Zero-dependency Python 3 ANSI escape sequence toolkit: generate colours/styles (SGR), move the cursor, clear the screen, strip ANSI codes back to plain text, and measure visible width (East-Asian wide characters count as two columns).

> Renamed from AnsiKit, which was already taken.

## Features

- **Styling**: `style(text, fg=..., bg=..., styles=[...])` where colours may be names (`red`, `bright_cyan`), 256-colour indices, `#ff8000` hex, or `(r, g, b)` true-colour; styles include bold/dim/italic/underline/blink/reverse/hidden/strikethrough.
- **Helpers**: `bold`, `italic`, `underline`, `red`, `green`, … plus low-level `sgr(*codes)`, `fg256/bg256`, `fg_rgb/bg_rgb`, `parse_hex`.
- **Cursor & screen**: `cursor_up/down/left/right`, `move_to(row, col)`, `clear_screen/clear_line`, `hide_cursor/show_cursor`, `save_cursor/restore_cursor`, `set_title`, `hyperlink` (OSC 8).
- **Parsing**: `strip_ansi` removes CSI/OSC/charset and other escape sequences; `has_ansi`, `find_sequences`, `describe` inspect them.
- **Visible width**: `visible_width` (wide chars = 2, combining = 0, tabs to 8-column stops, longest line wins), `pad_visible` (left/right/center), `truncate_visible` (column-aware, keeps the reset).

## Usage

```python
from ansiforgekit import style, bold, strip_ansi, visible_width, pad_visible

print(style("warning", fg="bright_yellow", styles=["bold"]))
print(style("orange", fg="#ff8000"))
print(strip_ansi(bold("hi")))          # hi
print(visible_width("中文a"))           # 5
print(pad_visible(style("hi", fg="red"), 6))  # visible width 6
```

## CLI

```bash
python3 ansiforgekit.py style --fg red --style bold hello
python3 ansiforgekit.py style --fg '#ff8000' orange
printf '\033[32mok\033[0m\n' | python3 ansiforgekit.py strip
python3 ansiforgekit.py width 中文abc        # 7
python3 ansiforgekit.py pad 10 --align center hi
python3 ansiforgekit.py truncate 5 "hello world"
python3 ansiforgekit.py codes
python3 ansiforgekit.py demo
python3 ansiforgekit.py link https://example.com example
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
