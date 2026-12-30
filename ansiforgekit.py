"""AnsiForgeKit — zero-dependency ANSI escape sequence toolkit.

Generate SGR colour/style sequences, move the cursor, clear the screen,
strip ANSI codes back to plain text, and measure the *visible* width of
styled text (East-Asian wide characters count as two columns).
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata

__version__ = "1.0.0"
ESC = "\x1b"
CSI = ESC + "["
OSC = ESC + "]"
RESET = CSI + "0m"

# --- SGR attribute tables -------------------------------------------------
STYLES = {
    "reset": 0, "bold": 1, "dim": 2, "italic": 3, "underline": 4,
    "blink": 5, "reverse": 7, "hidden": 8, "strikethrough": 9,
}
_COLORS = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
FG = {name: 30 + i for i, name in enumerate(_COLORS)}
FG.update({f"bright_{n}": 90 + i for i, n in enumerate(_COLORS)})
BG = {name: 40 + i for i, name in enumerate(_COLORS)}
BG.update({f"bright_{n}": 100 + i for i, n in enumerate(_COLORS)})


def sgr(*codes: int) -> str:
    """Build an SGR sequence from numeric codes, e.g. sgr(1, 31)."""
    if not codes:
        return RESET
    for c in codes:
        if not isinstance(c, int) or isinstance(c, bool) or c < 0:
            raise ValueError(f"invalid SGR code: {c!r}")
    return CSI + ";".join(str(c) for c in codes) + "m"


def _check_byte(v, label):
    if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= 255:
        raise ValueError(f"{label} must be an int in 0..255, got {v!r}")
    return v


def fg256(n: int) -> str:
    return sgr(38, 5, _check_byte(n, "colour index"))


def bg256(n: int) -> str:
    return sgr(48, 5, _check_byte(n, "colour index"))


def parse_hex(color: str) -> tuple[int, int, int]:
    """Parse '#rgb' or '#rrggbb' into an (r, g, b) tuple."""
    c = color.strip().lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) != 6 or not re.fullmatch(r"[0-9a-fA-F]{6}", c):
        raise ValueError(f"invalid hex colour: {color!r}")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def fg_rgb(r, g=None, b=None) -> str:
    """True-colour foreground: fg_rgb(255, 128, 0) or fg_rgb('#ff8000')."""
    if g is None and b is None:
        r, g, b = parse_hex(r) if isinstance(r, str) else r
    return sgr(38, 2, _check_byte(r, "r"), _check_byte(g, "g"), _check_byte(b, "b"))


def bg_rgb(r, g=None, b=None) -> str:
    if g is None and b is None:
        r, g, b = parse_hex(r) if isinstance(r, str) else r
    return sgr(48, 2, _check_byte(r, "r"), _check_byte(g, "g"), _check_byte(b, "b"))


def _color_code(value, table, kind):
    """Resolve a colour spec: name, 256-index int, (r,g,b) tuple or '#hex'."""
    if isinstance(value, str):
        key = value.strip().lower().replace("-", "_").replace(" ", "_")
        if key in table:
            return str(table[key])
        if key.startswith("#") or re.fullmatch(r"[0-9a-fA-F]{3}|[0-9a-fA-F]{6}", key):
            r, g, b = parse_hex(key)
            return f"{38 if kind == 'fg' else 48};2;{r};{g};{b}"
        raise ValueError(f"unknown {kind} colour: {value!r}")
    if isinstance(value, int) and not isinstance(value, bool):
        return f"{38 if kind == 'fg' else 48};5;{_check_byte(value, 'colour index')}"
    if isinstance(value, (tuple, list)) and len(value) == 3:
        r, g, b = (_check_byte(v, "channel") for v in value)
        return f"{38 if kind == 'fg' else 48};2;{r};{g};{b}"
    raise ValueError(f"invalid {kind} colour: {value!r}")


def style(text: str, fg=None, bg=None, styles=(), reset: bool = True) -> str:
    """Wrap *text* in SGR codes. fg/bg: name, 0-255 index, (r,g,b) or '#hex'.

    styles: iterable of names from STYLES (or a single name).
    """
    if isinstance(styles, str):
        styles = [styles]
    parts = []
    for name in styles:
        key = name.strip().lower().replace("-", "_")
        if key not in STYLES:
            raise ValueError(f"unknown style: {name!r}")
        parts.append(str(STYLES[key]))
    if fg is not None:
        parts.append(_color_code(fg, FG, "fg"))
    if bg is not None:
        parts.append(_color_code(bg, BG, "bg"))
    if not parts:
        return text
    return CSI + ";".join(parts) + "m" + text + (RESET if reset else "")


# Convenience wrappers -------------------------------------------------------
def bold(text): return style(text, styles=["bold"])
def italic(text): return style(text, styles=["italic"])
def underline(text): return style(text, styles=["underline"])
def red(text): return style(text, fg="red")
def green(text): return style(text, fg="green")
def yellow(text): return style(text, fg="yellow")
def blue(text): return style(text, fg="blue")
def cyan(text): return style(text, fg="cyan")
def magenta(text): return style(text, fg="magenta")


# --- Cursor & screen --------------------------------------------------------
def _n(n):
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError(f"count must be a non-negative int, got {n!r}")
    return n


def cursor_up(n=1): return f"{CSI}{_n(n)}A"
def cursor_down(n=1): return f"{CSI}{_n(n)}B"
def cursor_right(n=1): return f"{CSI}{_n(n)}C"
def cursor_left(n=1): return f"{CSI}{_n(n)}D"
def cursor_next_line(n=1): return f"{CSI}{_n(n)}E"
def cursor_prev_line(n=1): return f"{CSI}{_n(n)}F"
def cursor_column(col=1): return f"{CSI}{max(1, _n(col))}G"


def move_to(row=1, col=1):
    """Move cursor to 1-based (row, col)."""
    return f"{CSI}{max(1, _n(row))};{max(1, _n(col))}H"


def clear_screen(mode=2):
    """0=below, 1=above, 2=whole screen, 3=screen+scrollback."""
    if mode not in (0, 1, 2, 3):
        raise ValueError("mode must be 0, 1, 2 or 3")
    return f"{CSI}{mode}J"


def clear_line(mode=2):
    """0=to end, 1=to start, 2=whole line."""
    if mode not in (0, 1, 2):
        raise ValueError("mode must be 0, 1 or 2")
    return f"{CSI}{mode}K"


def hide_cursor(): return CSI + "?25l"
def show_cursor(): return CSI + "?25h"
def save_cursor(): return ESC + "7"
def restore_cursor(): return ESC + "8"
def bell(): return "\a"


def set_title(title: str) -> str:
    clean = strip_ansi(title).replace(ESC, "").replace("\a", "")
    return f"{OSC}0;{clean}\a"


def hyperlink(url: str, text: str | None = None) -> str:
    """OSC 8 terminal hyperlink."""
    if ESC in url or "\a" in url:
        raise ValueError("url must not contain ESC or BEL")
    label = url if text is None else text
    return f"{OSC}8;;{url}{ESC}\\{label}{OSC}8;;{ESC}\\"


# --- Stripping / parsing ----------------------------------------------------
# CSI, OSC (BEL or ST terminated), charset/designate and single-char escapes.
_ANSI_RE = re.compile(
    r"\x1b\[[0-?]*[ -/]*[@-~]"          # CSI
    r"|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"  # OSC
    r"|\x1b[()][0-9A-Za-z]"             # charset designate
    r"|\x1b[@-Z\\-_]"                   # Fe escapes
)


def strip_ansi(text: str) -> str:
    """Remove every ANSI escape sequence, leaving plain text."""
    return _ANSI_RE.sub("", text)


def has_ansi(text: str) -> bool:
    return _ANSI_RE.search(text) is not None


def find_sequences(text: str) -> list[str]:
    """Return the raw escape sequences found in *text*, in order."""
    return _ANSI_RE.findall(text)


def describe(text: str) -> list[dict]:
    """Describe each escape sequence: raw, kind (csi/osc/esc) and final byte."""
    out = []
    for raw in find_sequences(text):
        if raw.startswith(CSI):
            kind, final = "csi", raw[-1]
            params = raw[2:-1]
        elif raw.startswith(OSC):
            kind, final, params = "osc", "", raw[2:].rstrip("\a").removesuffix(ESC + "\\")
        else:
            kind, final, params = "esc", raw[-1], raw[1:-1]
        out.append({"raw": raw, "kind": kind, "params": params, "final": final,
                    "repr": raw.replace(ESC, "<ESC>")})
    return out


# --- Visible width ----------------------------------------------------------
def char_width(ch: str) -> int:
    if unicodedata.combining(ch):
        return 0
    if ord(ch) < 32 or 0x7F <= ord(ch) < 0xA0:
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def visible_width(text: str) -> int:
    """Terminal columns occupied by *text* once ANSI codes are removed.

    Tabs are counted as advancing to the next multiple-of-8 column;
    newlines reset the column (width of the longest line is returned).
    """
    plain = strip_ansi(text)
    width = longest = 0
    for ch in plain:
        if ch == "\n":
            longest, width = max(longest, width), 0
        elif ch == "\t":
            width += 8 - (width % 8)
        elif ch == "\r":
            width = 0
        else:
            width += char_width(ch)
    return max(longest, width)


def pad_visible(text: str, width: int, align: str = "left", fill: str = " ") -> str:
    """Pad styled text to *width* visible columns (ANSI-aware)."""
    if align not in ("left", "right", "center"):
        raise ValueError("align must be left, right or center")
    if len(fill) != 1 or char_width(fill) != 1:
        raise ValueError("fill must be a single width-1 character")
    gap = width - visible_width(text)
    if gap <= 0:
        return text
    if align == "left":
        return text + fill * gap
    if align == "right":
        return fill * gap + text
    left = gap // 2
    return fill * left + text + fill * (gap - left)


def truncate_visible(text: str, width: int, ellipsis: str = "…") -> str:
    """Truncate to *width* visible columns, preserving escape sequences.

    A reset is appended when the cut text contained SGR styling.
    """
    if width < 0:
        raise ValueError("width must be >= 0")
    if visible_width(text) <= width:
        return text
    budget = max(0, width - visible_width(ellipsis))
    out, used, i, styled = [], 0, 0, False
    while i < len(text):
        m = _ANSI_RE.match(text, i)
        if m:
            out.append(m.group())
            styled = styled or m.group().endswith("m")
            i = m.end()
            continue
        w = char_width(text[i])
        if used + w > budget:
            break
        out.append(text[i])
        used += w
        i += 1
    result = "".join(out) + ellipsis
    return result + RESET if styled else result


# --- CLI --------------------------------------------------------------------
def _read_input(args) -> str:
    if getattr(args, "text", None):
        return " ".join(args.text)
    return sys.stdin.read().rstrip("\n")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ansiforgekit",
                                description="ANSI escape sequence toolkit")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("style", help="style text with colours/styles")
    sp.add_argument("--fg"); sp.add_argument("--bg")
    sp.add_argument("--style", action="append", default=[], dest="styles")
    sp.add_argument("--no-reset", action="store_true")
    sp.add_argument("text", nargs="*")

    for name, help_ in [("strip", "remove ANSI codes"), ("width", "visible width"),
                        ("describe", "list escape sequences")]:
        q = sub.add_parser(name, help=help_); q.add_argument("text", nargs="*")

    q = sub.add_parser("pad", help="pad to visible width")
    q.add_argument("width", type=int); q.add_argument("--align", default="left")
    q.add_argument("text", nargs="*")

    q = sub.add_parser("truncate", help="truncate to visible width")
    q.add_argument("width", type=int); q.add_argument("text", nargs="*")

    q = sub.add_parser("cursor", help="emit a cursor movement sequence")
    q.add_argument("direction", choices=["up", "down", "left", "right", "home", "hide", "show"])
    q.add_argument("n", type=int, nargs="?", default=1)

    q = sub.add_parser("clear", help="emit clear screen/line sequence")
    q.add_argument("what", choices=["screen", "line", "scrollback"], nargs="?", default="screen")

    q = sub.add_parser("link", help="OSC 8 hyperlink")
    q.add_argument("url"); q.add_argument("text", nargs="*")

    sub.add_parser("codes", help="list known style/colour names")
    sub.add_parser("demo", help="print a colour demo")

    args = p.parse_args(argv)
    try:
        if args.cmd == "style":
            fg = int(args.fg) if args.fg and args.fg.isdigit() else args.fg
            bg = int(args.bg) if args.bg and args.bg.isdigit() else args.bg
            print(style(_read_input(args), fg=fg, bg=bg, styles=args.styles,
                        reset=not args.no_reset))
        elif args.cmd == "strip":
            print(strip_ansi(_read_input(args)))
        elif args.cmd == "width":
            print(visible_width(_read_input(args)))
        elif args.cmd == "describe":
            for d in describe(_read_input(args)):
                print(f"{d['repr']}\t{d['kind']}\tparams={d['params']!r} final={d['final']!r}")
        elif args.cmd == "pad":
            print(pad_visible(_read_input(args), args.width, align=args.align))
        elif args.cmd == "truncate":
            print(truncate_visible(_read_input(args), args.width))
        elif args.cmd == "cursor":
            fn = {"up": cursor_up, "down": cursor_down, "left": cursor_left,
                  "right": cursor_right}.get(args.direction)
            seq = fn(args.n) if fn else {"home": move_to(1, 1),
                                         "hide": hide_cursor(),
                                         "show": show_cursor()}[args.direction]
            sys.stdout.write(seq)
        elif args.cmd == "clear":
            sys.stdout.write({"screen": clear_screen(2), "line": clear_line(2),
                              "scrollback": clear_screen(3)}[args.what])
        elif args.cmd == "link":
            print(hyperlink(args.url, " ".join(args.text) or None))
        elif args.cmd == "codes":
            print("styles:", ", ".join(STYLES))
            print("fg:", ", ".join(FG))
            print("bg:", ", ".join(BG))
        elif args.cmd == "demo":
            for name in _COLORS:
                print(style(f" {name:<8}", fg=name), style(f" {name:<8}", bg=name, fg="black"))
            print(bold("bold"), italic("italic"), underline("underline"),
                  style("256", fg=208), style("truecolour", fg="#ff8000"))
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
