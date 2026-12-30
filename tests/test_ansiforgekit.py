import io, os, sys, unittest
from contextlib import redirect_stdout
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ansiforgekit as a

E = "\x1b"

class TestSgr(unittest.TestCase):
    def test_sgr_single(self): self.assertEqual(a.sgr(31), E + "[31m")
    def test_sgr_multi(self): self.assertEqual(a.sgr(1, 31), E + "[1;31m")
    def test_sgr_empty_is_reset(self): self.assertEqual(a.sgr(), a.RESET)
    def test_sgr_invalid(self):
        with self.assertRaises(ValueError): a.sgr(-1)
        with self.assertRaises(ValueError): a.sgr(True)
    def test_fg256(self): self.assertEqual(a.fg256(208), E + "[38;5;208m")
    def test_bg256(self): self.assertEqual(a.bg256(0), E + "[48;5;0m")
    def test_256_range(self):
        with self.assertRaises(ValueError): a.fg256(256)
    def test_parse_hex_long(self): self.assertEqual(a.parse_hex("#ff8000"), (255, 128, 0))
    def test_parse_hex_short(self): self.assertEqual(a.parse_hex("f80"), (255, 136, 0))
    def test_parse_hex_bad(self):
        with self.assertRaises(ValueError): a.parse_hex("#xyz")
    def test_fg_rgb_tuple_args(self): self.assertEqual(a.fg_rgb(1, 2, 3), E + "[38;2;1;2;3m")
    def test_fg_rgb_hex(self): self.assertEqual(a.fg_rgb("#010203"), E + "[38;2;1;2;3m")
    def test_bg_rgb(self): self.assertEqual(a.bg_rgb((9, 8, 7)), E + "[48;2;9;8;7m")
    def test_rgb_range(self):
        with self.assertRaises(ValueError): a.fg_rgb(300, 0, 0)

class TestStyle(unittest.TestCase):
    def test_named_fg(self): self.assertEqual(a.style("hi", fg="red"), E + "[31mhi" + a.RESET)
    def test_bright_bg(self): self.assertIn("[101m", a.style("x", bg="bright_red"))
    def test_bold_and_colour(self): self.assertTrue(a.style("x", fg="green", styles=["bold"]).startswith(E + "[1;32m"))
    def test_single_style_str(self): self.assertIn("[3m", a.style("x", styles="italic"))
    def test_index_colour(self): self.assertIn("38;5;99", a.style("x", fg=99))
    def test_hex_colour(self): self.assertIn("38;2;255;128;0", a.style("x", fg="#ff8000"))
    def test_tuple_colour(self): self.assertIn("48;2;1;2;3", a.style("x", bg=(1, 2, 3)))
    def test_no_args_passthrough(self): self.assertEqual(a.style("plain"), "plain")
    def test_no_reset(self): self.assertFalse(a.style("x", fg="red", reset=False).endswith(a.RESET))
    def test_unknown_colour(self):
        with self.assertRaises(ValueError): a.style("x", fg="pinkish")
    def test_unknown_style(self):
        with self.assertRaises(ValueError): a.style("x", styles=["sparkle"])
    def test_wrappers(self):
        self.assertIn("[1m", a.bold("x")); self.assertIn("[31m", a.red("x"))
        self.assertIn("[4m", a.underline("x"))

class TestCursorScreen(unittest.TestCase):
    def test_moves(self):
        self.assertEqual(a.cursor_up(3), E + "[3A"); self.assertEqual(a.cursor_down(), E + "[1B")
        self.assertEqual(a.cursor_right(2), E + "[2C"); self.assertEqual(a.cursor_left(2), E + "[2D")
    def test_move_to(self): self.assertEqual(a.move_to(2, 5), E + "[2;5H")
    def test_move_to_clamps(self): self.assertEqual(a.move_to(0, 0), E + "[1;1H")
    def test_negative_rejected(self):
        with self.assertRaises(ValueError): a.cursor_up(-1)
    def test_clear(self):
        self.assertEqual(a.clear_screen(), E + "[2J"); self.assertEqual(a.clear_screen(3), E + "[3J")
        self.assertEqual(a.clear_line(0), E + "[0K")
        with self.assertRaises(ValueError): a.clear_screen(9)
    def test_hide_show_save_restore(self):
        self.assertEqual(a.hide_cursor(), E + "[?25l"); self.assertEqual(a.show_cursor(), E + "[?25h")
        self.assertEqual(a.save_cursor(), E + "7"); self.assertEqual(a.restore_cursor(), E + "8")
    def test_title_sanitised(self):
        t = a.set_title("hi" + E + "[31m\a")
        self.assertTrue(t.startswith(E + "]0;hi")); self.assertNotIn("[31m", t.replace(E + "]0;", ""))
    def test_hyperlink(self):
        link = a.hyperlink("https://example.com", "site")
        self.assertIn("]8;;https://example.com", link); self.assertEqual(a.strip_ansi(link), "site")
    def test_hyperlink_bad_url(self):
        with self.assertRaises(ValueError): a.hyperlink("x" + E + "y")

class TestStripWidth(unittest.TestCase):
    def test_strip_sgr(self): self.assertEqual(a.strip_ansi(a.red("hi")), "hi")
    def test_strip_cursor_and_clear(self):
        self.assertEqual(a.strip_ansi(a.clear_screen() + a.move_to(1, 1) + "ok"), "ok")
    def test_strip_osc_title(self): self.assertEqual(a.strip_ansi(a.set_title("t") + "body"), "body")
    def test_strip_plain_unchanged(self): self.assertEqual(a.strip_ansi("plain 文本"), "plain 文本")
    def test_has_ansi(self):
        self.assertTrue(a.has_ansi(a.bold("x"))); self.assertFalse(a.has_ansi("x"))
    def test_find_and_describe(self):
        seqs = a.find_sequences(a.red("x"))
        self.assertEqual(len(seqs), 2)
        d = a.describe(a.red("x"))[0]
        self.assertEqual((d["kind"], d["params"], d["final"]), ("csi", "31", "m"))
    def test_width_ascii(self): self.assertEqual(a.visible_width(a.red("hello")), 5)
    def test_width_cjk(self): self.assertEqual(a.visible_width("中文a"), 5)
    def test_width_combining(self): self.assertEqual(a.visible_width("e\u0301"), 1)
    def test_width_tab_and_newline(self):
        self.assertEqual(a.visible_width("a\tb"), 9)
        self.assertEqual(a.visible_width("abc\nde"), 3)
    def test_pad_left_right_center(self):
        self.assertEqual(a.visible_width(a.pad_visible(a.red("hi"), 6)), 6)
        self.assertTrue(a.pad_visible("hi", 5, "right").startswith("   "))
        self.assertEqual(a.pad_visible("hi", 6, "center"), "  hi  ")
    def test_pad_noop_and_bad_align(self):
        self.assertEqual(a.pad_visible("hello", 3), "hello")
        with self.assertRaises(ValueError): a.pad_visible("x", 5, "middle")
    def test_truncate_plain(self):
        t = a.truncate_visible("hello world", 5)
        self.assertEqual(a.visible_width(t), 5); self.assertTrue(t.endswith("…"))
    def test_truncate_styled_keeps_reset(self):
        t = a.truncate_visible(a.red("hello world"), 5)
        self.assertTrue(t.endswith(a.RESET)); self.assertEqual(a.visible_width(t), 5)
    def test_truncate_cjk(self):
        t = a.truncate_visible("中文中文", 5)
        self.assertLessEqual(a.visible_width(t), 5)
    def test_truncate_noop(self): self.assertEqual(a.truncate_visible("hi", 5), "hi")

class TestCli(unittest.TestCase):
    def run_cli(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = a.main(argv)
        return rc, buf.getvalue()
    def test_cli_style_strip_roundtrip(self):
        rc, out = self.run_cli(["style", "--fg", "red", "--style", "bold", "hello"])
        self.assertEqual(rc, 0); self.assertEqual(a.strip_ansi(out.strip()), "hello")
    def test_cli_width(self):
        rc, out = self.run_cli(["width", "中文"])
        self.assertEqual((rc, out.strip()), (0, "4"))
    def test_cli_strip(self):
        rc, out = self.run_cli(["strip", a.green("ok")])
        self.assertEqual(out.strip(), "ok")
    def test_cli_codes(self):
        rc, out = self.run_cli(["codes"]); self.assertIn("bright_red", out)
    def test_cli_bad_colour_returns_2(self):
        rc, _ = self.run_cli(["style", "--fg", "nope", "x"]); self.assertEqual(rc, 2)

if __name__ == "__main__":
    unittest.main()
