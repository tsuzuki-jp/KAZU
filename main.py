"""tkinter user interface for 数合わせ (Make Number Game)."""

from __future__ import annotations

import ast
import re
import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox, ttk

from evaluator import ExpressionError, SafeEvaluator
from expression_builder import ExpressionBuilder
from game_state import GameState
from math_engine import format_number


BG = "#f4f7fb"
GREEN = "#42a85a"
GREEN_DISABLED = "#b9d9c0"
BLUE = "#377dcc"
YELLOW = "#e3ad25"
RED = "#d95050"
PURPLE = "#7656b4"
DARK = "#243447"


class MakeNumberApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.ui_font_family, self.has_japanese_font = self._select_japanese_font()
        self._configure_named_fonts()
        self.title("数合わせ - Make Number Game")
        self.geometry("920x780")
        self.minsize(760, 680)
        self.configure(bg=BG)

        self.state_model = GameState()
        self.evaluator = SafeEvaluator()
        self.builder = ExpressionBuilder()
        self.element_buttons: dict[str, tk.Button] = {}

        self.count_var = tk.IntVar(value=4)
        self.target_min_var = tk.IntVar(value=1)
        self.target_max_var = tk.IntVar(value=100)
        self.target_var = tk.StringVar(value="目標: -")
        self.expression_var = tk.StringVar(value="式: （数字を選んでください）")
        self.preview_var = tk.StringVar(value="一時計算: -")
        self.status_var = tk.StringVar(value="設定を確認して「新しいゲーム」を押してください")

        self._build_ui()
        self._new_game()
        if not self.has_japanese_font:
            self.after_idle(self._show_font_warning)

    def _select_japanese_font(self) -> tuple[str, bool]:
        """Select an installed font with Japanese glyphs, in preference order."""
        installed = set(tkfont.families(self))
        candidates = (
            "Noto Sans CJK JP",
            "Noto Sans JP",
            "IPAPGothic",
            "IPAGothic",
            "IPAexGothic",
            "TakaoGothic",
            "Yu Gothic UI",
            "Yu Gothic",
            "Meiryo",
            "Hiragino Sans",
            "MS Gothic",
        )
        for family in candidates:
            if family in installed:
                return family, True
        fallback = "DejaVu Sans" if "DejaVu Sans" in installed else next(iter(installed), "sans-serif")
        return fallback, False

    def _configure_named_fonts(self) -> None:
        """Also cover dialogs and widgets which use Tk's named default fonts."""
        for name in (
            "TkDefaultFont",
            "TkTextFont",
            "TkFixedFont",
            "TkMenuFont",
            "TkHeadingFont",
            "TkCaptionFont",
            "TkSmallCaptionFont",
            "TkIconFont",
        ):
            try:
                tkfont.nametofont(name, root=self).configure(family=self.ui_font_family)
            except tk.TclError:
                pass

    def _font(self, size: int, weight: str = "normal") -> tuple[str, int, str]:
        return self.ui_font_family, size, weight

    def _show_font_warning(self) -> None:
        # Keep this text in English because this branch means Japanese cannot render.
        messagebox.showwarning(
            "Japanese font not found",
            "Japanese characters cannot be displayed.\n\n"
            "Ubuntu/Debian:\n"
            "sudo apt install fonts-noto-cjk\n\n"
            "Restart this application after installation.",
        )

    def _build_ui(self) -> None:
        style = ttk.Style(self)
        style.configure("TSpinbox", font=self._font(13))

        settings = tk.LabelFrame(
            self, text="ゲーム設定", bg=BG, fg=DARK, font=self._font(13, "bold"), padx=12, pady=10
        )
        settings.pack(fill="x", padx=16, pady=(14, 8))
        for column in range(7):
            settings.grid_columnconfigure(column, weight=1 if column in {1, 3, 5} else 0)

        self._setting_label(settings, "要素数 (2〜8)", 0)
        tk.Spinbox(settings, from_=2, to=8, textvariable=self.count_var, width=5, font=self._font(13)).grid(
            row=0, column=1, padx=(5, 18), sticky="ew"
        )
        self._setting_label(settings, "目標 最小", 2)
        tk.Spinbox(
            settings, from_=1, to=9999, textvariable=self.target_min_var, width=7, font=self._font(13)
        ).grid(row=0, column=3, padx=(5, 12), sticky="ew")
        self._setting_label(settings, "最大", 4)
        tk.Spinbox(
            settings, from_=1, to=9999, textvariable=self.target_max_var, width=7, font=self._font(13)
        ).grid(row=0, column=5, padx=(5, 18), sticky="ew")
        self._button(settings, "新しいゲーム", self._new_game, PURPLE, width=13).grid(row=0, column=6, sticky="ew")

        tk.Label(self, textvariable=self.target_var, bg=BG, fg="#a52323", font=self._font(28, "bold")).pack(
            pady=(5, 4)
        )

        self.elements_frame = tk.LabelFrame(
            self, text="使える数字", bg=BG, fg=DARK, font=self._font(13, "bold"), padx=10, pady=10
        )
        self.elements_frame.pack(fill="x", padx=16, pady=6)

        display = tk.Frame(self, bg="#ffffff", highlightbackground="#ccd5df", highlightthickness=1)
        display.pack(fill="x", padx=16, pady=8)
        tk.Label(
            display, textvariable=self.expression_var, bg="#ffffff", fg=DARK,
            font=self._font(20, "bold"), anchor="w", padx=12, pady=8, wraplength=840
        ).pack(fill="x")
        tk.Label(
            display, textvariable=self.preview_var, bg="#ffffff", fg="#47637d",
            font=self._font(14), anchor="w", padx=12, pady=5
        ).pack(fill="x")

        keypad = tk.Frame(self, bg=BG)
        keypad.pack(fill="both", expand=True, padx=16, pady=4)
        for column in range(5):
            keypad.grid_columnconfigure(column, weight=1, uniform="key")
        for row in range(4):
            keypad.grid_rowconfigure(row, weight=1, uniform="keyrow")

        keys = [
            ("＋", lambda: self._operator("+", "＋"), BLUE),
            ("−", lambda: self._operator("-", "−"), BLUE),
            ("×", lambda: self._operator("*", "×"), BLUE),
            ("÷", lambda: self._operator("/", "÷"), BLUE),
            ("べき乗", lambda: self._operator("**", "^"), BLUE),
            ("√", self._sqrt, YELLOW),
            ("!", self._factorial, YELLOW),
            ("P", lambda: self._binary_function("perm", "P"), YELLOW),
            ("C", lambda: self._binary_function("comb", "C"), YELLOW),
            ("log", lambda: self._binary_function("log", "log"), YELLOW),
            ("(", self._open_parenthesis, "#6e879c"),
            (")", self._close_parenthesis, "#6e879c"),
            (",", self._comma, "#6e879c"),
            ("式クリア", self._clear_expression, RED),
            ("＝", self._calculate, GREEN),
            ("一手戻る", self._undo, PURPLE),
            ("リセット", self._reset, RED),
            ("答え合わせ", self._check_answer, "#d07828"),
        ]
        for index, (label, command, colour) in enumerate(keys):
            row, column = divmod(index, 5)
            button = self._button(keypad, label, command, colour)
            span = 1
            if index == 17:
                span = 3
            button.grid(row=row, column=column, columnspan=span, padx=4, pady=4, sticky="nsew")

        tk.Label(
            self, textvariable=self.status_var, bg="#e7edf4", fg=DARK,
            font=self._font(12), anchor="w", padx=12, pady=7
        ).pack(fill="x", side="bottom")

    def _setting_label(self, parent: tk.Widget, text: str, column: int) -> None:
        tk.Label(parent, text=text, bg=BG, fg=DARK, font=self._font(12)).grid(row=0, column=column)

    def _button(self, parent: tk.Widget, text: str, command, colour: str, width: int = 8) -> tk.Button:
        return tk.Button(
            parent, text=text, command=command, bg=colour, fg="white", activebackground=colour,
            activeforeground="white", relief="raised", bd=2, font=self._font(14, "bold"),
            width=width, height=2, cursor="hand2"
        )

    def _new_game(self) -> None:
        try:
            self.state_model.new_game(
                int(self.count_var.get()), int(self.target_min_var.get()), int(self.target_max_var.get())
            )
        except (ValueError, tk.TclError) as exc:
            messagebox.showerror("設定エラー", str(exc))
            return
        self.builder.clear()
        self.target_var.set(f"目標: {self.state_model.target}")
        self.status_var.set("緑の数字を選び、演算子を組み合わせてください")
        self._refresh()

    def _refresh(self) -> None:
        for child in self.elements_frame.winfo_children():
            child.destroy()
        self.element_buttons.clear()
        for column, element in enumerate(self.state_model.elements):
            self.elements_frame.grid_columnconfigure(column, weight=1)
            label = format_number(element.value)
            button = self._button(
                self.elements_frame,
                label,
                lambda key=element.key, shown=label: self._add_element(key, shown),
                GREEN,
                width=7,
            )
            button.grid(row=0, column=column, padx=5, pady=2, sticky="ew")
            self.element_buttons[element.key] = button
        self._update_expression_display()

    def _update_expression_display(self) -> None:
        shown = self.builder.display or "（数字を選んでください）"
        self.expression_var.set(f"式: {shown}")
        selected = set(re.findall(r"\be\d+\b", self.builder.internal))
        for key, button in self.element_buttons.items():
            if key in selected:
                button.configure(state="disabled", disabledforeground="#f7f7f7", bg=GREEN_DISABLED)
            else:
                button.configure(state="normal", bg=GREEN)
        self._update_preview()

    def _update_preview(self) -> None:
        if not self.builder.complete:
            self.preview_var.set("一時計算: -")
            return
        try:
            result, _ = self.evaluator.evaluate(self.builder.internal, self.state_model.values())
            self.preview_var.set(f"一時計算: {format_number(result)}")
        except ExpressionError as exc:
            self.preview_var.set(f"一時計算: {exc}")

    def _changed(self, changed: bool, invalid_message: str = "その位置には入力できません") -> None:
        if not changed:
            self.status_var.set(invalid_message)
        else:
            self.status_var.set("式を入力中です")
        self._update_expression_display()

    def _add_element(self, key: str, label: str) -> None:
        self._changed(
            self.builder.add_element(key, label),
            "数字を連続して並べることはできません。先に演算子を選んでください",
        )

    def _operator(self, internal: str, display: str) -> None:
        self._changed(self.builder.add_operator(internal, display))

    def _open_parenthesis(self) -> None:
        self._changed(self.builder.open_parenthesis())

    def _close_parenthesis(self) -> None:
        self._changed(self.builder.close_parenthesis())

    def _comma(self) -> None:
        self._changed(self.builder.add_comma())

    def _sqrt(self) -> None:
        self._changed(self.builder.square_root())

    def _factorial(self) -> None:
        self._changed(self.builder.factorial(), "階乗は完成した式全体に適用されます")

    def _binary_function(self, function: str, label: str) -> None:
        self._changed(
            self.builder.binary_function(function, label),
            f"{label} は左側の式を完成させてから押してください",
        )

    def _clear_expression(self) -> None:
        self.builder.clear()
        self.status_var.set("入力中の式を消去しました")
        self._update_expression_display()

    def _calculate(self) -> None:
        if not self.builder.complete:
            messagebox.showwarning("式が未完成", "括弧や演算子を確認して式を完成させてください。")
            return
        try:
            tree = ast.parse(self.builder.internal, mode="eval")
            if isinstance(tree.body, ast.Name):
                raise ExpressionError("演算子を1つ以上使ってください")
            result, used = self.evaluator.evaluate(self.builder.internal, self.state_model.values())
            self.state_model.apply_result(
                result, used, self.builder.internal, self.builder.display
            )
        except (ExpressionError, ValueError) as exc:
            messagebox.showerror("計算エラー", str(exc))
            return
        self.builder.clear()
        self.status_var.set(f"計算結果 {format_number(result)} を使える数字に追加しました")
        self._refresh()

    def _undo(self) -> None:
        snapshot = self.state_model.undo()
        if snapshot is None:
            self.status_var.set("これ以上戻せません")
            return
        self.builder.restore(snapshot.expression, snapshot.display_expression)
        self.status_var.set("直前の計算前の状態に戻しました")
        self._refresh()

    def _reset(self) -> None:
        self.state_model.reset()
        self.builder.clear()
        self.status_var.set("この問題を最初の状態に戻しました")
        self._refresh()

    def _check_answer(self) -> None:
        if not self.state_model.can_check():
            messagebox.showinfo(
                "まだ答え合わせできません",
                f"使える数字をあと {len(self.state_model.elements) - 1} 個減らしてください。",
            )
            return
        value = format_number(self.state_model.elements[0].value)
        if self.state_model.is_solved():
            messagebox.showinfo("正解！", f"おめでとうございます！\n{value} = {self.state_model.target}")
            self.status_var.set("正解です！ 新しい問題にも挑戦してみましょう")
        else:
            messagebox.showwarning("不正解", f"結果は {value}、目標は {self.state_model.target} です。\n一手戻って再挑戦できます。")


if __name__ == "__main__":
    MakeNumberApp().mainloop()
