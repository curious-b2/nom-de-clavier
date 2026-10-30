"""Generate usernames on the command line, or in a window with --gui."""

import argparse
import importlib.util
import sys
from pathlib import Path

STYLES = (
    ("ipa", "Pronounceable (IPA)"),
    ("random", "random"),
    ("easy-to-read", "easy-to-read"),
    ("easy-to-say", "easy-to-say"),
    ("easy-to-say-unicode", "easy-to-say-unicode"),
)
STYLE_LABELS = dict(STYLES)
STYLE_BY_LABEL = {label: key for key, label in STYLES}

MODES = (
    "mixed",
    "upper",
    "lower",
    "alpha",
    "alphanum",
    "alphanum_",
    "alphanum_-",
    "utf8",
)

IPA_RANGE_ERROR = "Error: --min-syl cannot be greater than --max-syl"
LEN_RANGE_ERROR = "Error: --min-len cannot be greater than --max-len"
APP_NAME = "Nom de Clavier"


def load_script(filename: str, module_name: str):
    """Load a repo script whose filename is not a Python identifier."""
    cached = sys.modules.get(module_name)
    if cached is not None and getattr(cached, "__file__", None):
        return cached
    path = Path(__file__).resolve().with_name(filename)
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(module_name, None)
        raise
    return module


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate usernames. Prints names by default; --gui opens a window."
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Open the window instead of printing names",
    )
    parser.add_argument(
        "--style",
        choices=[key for key, _label in STYLES],
        default="ipa",
        help="Generator style (default: ipa)",
    )
    parser.add_argument(
        "-n",
        "--num",
        type=int,
        default=None,
        help="How many names to print or keep (default: 5 for ipa, 10 otherwise)",
    )
    parser.add_argument("--min-syl", type=int, default=2, help="Minimum syllables for ipa (default: 2)")
    parser.add_argument("--max-syl", type=int, default=5, help="Maximum syllables for ipa (default: 5)")
    parser.add_argument(
        "--sample",
        type=int,
        default=20,
        help="IPA candidates to score before keeping the easiest (default: 20)",
    )
    parser.add_argument("--min-len", type=int, default=5, help="Minimum length for non-ipa styles (default: 5)")
    parser.add_argument("--max-len", type=int, default=12, help="Maximum length for non-ipa styles (default: 12)")
    parser.add_argument(
        "--mode",
        choices=MODES,
        default="mixed",
        help="Character set for non-ipa styles (default: mixed)",
    )
    parser.add_argument(
        "--custom",
        type=str,
        default="",
        help="Custom characters for non-ipa styles; overrides --mode when set",
    )
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    args = build_parser().parse_args(argv)
    if args.num is None:
        args.num = 5 if args.style == "ipa" else 10
    return args


def range_error(args: argparse.Namespace) -> str | None:
    if args.style == "ipa":
        if args.min_syl > args.max_syl:
            return IPA_RANGE_ERROR
        return None
    if args.min_len > args.max_len:
        return LEN_RANGE_ERROR
    return None


def format_score(score: float) -> str:
    return f"{score:.4f}"


def generate(args: argparse.Namespace) -> list[tuple[str, float | None]]:
    if args.style == "ipa":
        ipa = load_script("ipa-based-generator.py", "ipa_based_generator")
        ranked = ipa.rank_usernames(
            count=args.num,
            sample=args.sample,
            min_syl=args.min_syl,
            max_syl=args.max_syl,
        )
        return [(name, float(score)) for name, score in ranked]

    usernames = load_script("username-generator.py", "username_generator")
    pool = usernames.build_pool(args.mode, args.custom)
    names = usernames.generate_usernames(
        count=args.num,
        min_len=args.min_len,
        max_len=args.max_len,
        pool=pool,
        generator_func=usernames.GENERATORS[args.style],
    )
    return [(name, None) for name in names]


def format_lines(rows: list[tuple[str, float | None]]) -> list[str]:
    lines = []
    for name, score in rows:
        if score is None:
            lines.append(name)
        else:
            lines.append(f"{name} {format_score(score)}")
    return lines


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    if args.gui:
        run_gui(args)
        return
    error = range_error(args)
    if error:
        print(error, file=sys.stderr)
        raise SystemExit(1)
    try:
        rows = generate(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1) from exc
    for line in format_lines(rows):
        print(line)


class App:
    def __init__(self, root, args: argparse.Namespace, ttk, messagebox) -> None:
        self.root = root
        self.args = args
        self.ttk = ttk
        self.messagebox = messagebox
        self.style_by_label = STYLE_BY_LABEL
        self._build()

    def _build(self) -> None:
        import tkinter as tk

        ttk = self.ttk
        root = self.root
        args = self.args
        root.title(APP_NAME)
        root.minsize(480, 420)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        list_frame = ttk.Frame(root, padding=(8, 8, 8, 0))
        list_frame.grid(row=0, column=0, sticky="nsew")
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            list_frame,
            columns=("name", "score"),
            show="headings",
            selectmode="browse",
        )
        self.tree.heading("name", text="Name")
        self.tree.heading("score", text="Score")
        self.tree.column("name", width=280, anchor="w")
        self.tree.column("score", width=100, anchor="w")
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind("<Double-1>", self._on_double_click)

        buttons = ttk.Frame(root, padding=(8, 8, 8, 0))
        buttons.grid(row=1, column=0, sticky="ew")
        ttk.Button(buttons, text="Generate", command=lambda: self.generate(replace=True)).pack(side="left")
        ttk.Button(buttons, text="Add more", command=lambda: self.generate(replace=False)).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="Copy", command=self.copy_selected).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="Copy all", command=self.copy_all).pack(side="left", padx=(8, 0))

        options = ttk.LabelFrame(root, text="Options", padding=8)
        options.grid(row=2, column=0, sticky="ew", padx=8, pady=8)
        options.columnconfigure(1, weight=1)

        self.style_var = tk.StringVar(value=STYLE_LABELS[args.style])
        self.num_var = tk.StringVar(value=str(args.num))
        self.min_syl_var = tk.StringVar(value=str(args.min_syl))
        self.max_syl_var = tk.StringVar(value=str(args.max_syl))
        self.sample_var = tk.StringVar(value=str(args.sample))
        self.min_len_var = tk.StringVar(value=str(args.min_len))
        self.max_len_var = tk.StringVar(value=str(args.max_len))
        self.mode_var = tk.StringVar(value=args.mode)
        self.custom_var = tk.StringVar(value=args.custom)

        self.style_box = ttk.Combobox(
            options,
            textvariable=self.style_var,
            values=[label for _key, label in STYLES],
            state="readonly",
        )
        self.style_box.bind("<<ComboboxSelected>>", self._on_style)
        self._place(options, 0, "Style", self.style_box)

        self.num_box = ttk.Spinbox(options, from_=0, to=9999, textvariable=self.num_var, width=8)
        self._place(options, 1, "How many", self.num_box)

        syl_row = ttk.Frame(options)
        self.min_syl_box = ttk.Spinbox(syl_row, from_=1, to=99, textvariable=self.min_syl_var, width=6)
        self.max_syl_box = ttk.Spinbox(syl_row, from_=1, to=99, textvariable=self.max_syl_var, width=6)
        ttk.Label(syl_row, text="min").pack(side="left")
        self.min_syl_box.pack(side="left", padx=(4, 12))
        ttk.Label(syl_row, text="max").pack(side="left")
        self.max_syl_box.pack(side="left", padx=(4, 0))
        self._place(options, 2, "Syllables", syl_row)

        self.sample_box = ttk.Spinbox(options, from_=0, to=9999, textvariable=self.sample_var, width=8)
        self._place(options, 3, "Candidates to score", self.sample_box)

        len_row = ttk.Frame(options)
        self.min_len_box = ttk.Spinbox(len_row, from_=1, to=999, textvariable=self.min_len_var, width=6)
        self.max_len_box = ttk.Spinbox(len_row, from_=1, to=999, textvariable=self.max_len_var, width=6)
        ttk.Label(len_row, text="min").pack(side="left")
        self.min_len_box.pack(side="left", padx=(4, 12))
        ttk.Label(len_row, text="max").pack(side="left")
        self.max_len_box.pack(side="left", padx=(4, 0))
        self._place(options, 4, "Length", len_row)

        self.mode_box = ttk.Combobox(
            options,
            textvariable=self.mode_var,
            values=list(MODES),
            state="readonly",
        )
        self._place(options, 5, "Character set", self.mode_box)

        self.custom_box = ttk.Entry(options, textvariable=self.custom_var)
        self._place(options, 6, "Custom characters", self.custom_box)

        self.status = ttk.Label(root, padding=(8, 0, 8, 8))
        self.status.grid(row=3, column=0, sticky="ew")

        self.ipa_widgets = (self.min_syl_box, self.max_syl_box, self.sample_box)
        self.other_widgets = (self.min_len_box, self.max_len_box, self.mode_box, self.custom_box)
        self.apply_style(args.style)

    def _place(self, parent, row: int, label: str, widget) -> None:
        self.ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=2, padx=(0, 8))
        widget.grid(row=row, column=1, sticky="ew", pady=2)

    def apply_style(self, style: str) -> None:
        ipa = style == "ipa"
        for widget in self.ipa_widgets:
            widget.configure(state="normal" if ipa else "disabled")
        for widget in self.other_widgets:
            if widget is self.mode_box:
                widget.configure(state="disabled" if ipa else "readonly")
            else:
                widget.configure(state="normal" if not ipa else "disabled")
        columns = ("name", "score") if ipa else ("name",)
        self.tree.configure(displaycolumns=columns)

    def _on_style(self, _event=None) -> None:
        try:
            style = self.current_style_key()
        except ValueError as exc:
            self.tell(str(exc))
            return
        self.apply_style(style)

    def _on_double_click(self, event) -> None:
        if self.tree.identify_region(event.x, event.y) != "cell":
            return
        self.copy_selected()

    def current_style_key(self) -> str:
        label = self.style_var.get()
        try:
            return self.style_by_label[label]
        except KeyError:
            raise ValueError(f"Unknown style '{label}'") from None

    def _read_int(self, var, label: str) -> int:
        text = var.get().strip()
        try:
            return int(text)
        except ValueError:
            raise ValueError(f"{label} must be a whole number") from None

    def read_options(self) -> argparse.Namespace:
        return argparse.Namespace(
            style=self.current_style_key(),
            num=self._read_int(self.num_var, "How many"),
            min_syl=self._read_int(self.min_syl_var, "Syllables min"),
            max_syl=self._read_int(self.max_syl_var, "Syllables max"),
            sample=self._read_int(self.sample_var, "Candidates to score"),
            min_len=self._read_int(self.min_len_var, "Length min"),
            max_len=self._read_int(self.max_len_var, "Length max"),
            mode=self.mode_var.get(),
            custom=self.custom_var.get(),
        )

    def tell(self, message: str) -> None:
        self.messagebox.showerror(APP_NAME, message, parent=self.root)

    def start(self) -> None:
        try:
            options = self.read_options()
        except ValueError as exc:
            self.root.after(0, lambda: self.tell(str(exc)))
            return
        error = range_error(options)
        if error:
            self.root.after(0, lambda: self.tell(error))
            return
        try:
            rows = generate(options)
        except ValueError as exc:
            self.root.after(0, lambda: self.tell(str(exc)))
            return
        self.show_rows(rows, options.style, replace=True)

    def generate(self, replace: bool) -> None:
        try:
            options = self.read_options()
        except ValueError as exc:
            self.tell(str(exc))
            return
        error = range_error(options)
        if error:
            self.tell(error)
            return
        try:
            rows = generate(options)
        except ValueError as exc:
            self.tell(str(exc))
            return
        self.show_rows(rows, options.style, replace=replace)

    def show_rows(self, rows: list[tuple[str, float | None]], style: str, replace: bool) -> None:
        self.apply_style(style)
        if replace:
            children = self.tree.get_children()
            if children:
                self.tree.delete(*children)
        for name, score in rows:
            score_text = "" if score is None else format_score(score)
            self.tree.insert("", "end", values=(name, score_text))
        total = len(self.tree.get_children())
        self.status.configure(text=f"{total} names")

    def _copy_text(self, text: str) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status.configure(text="Copied")

    def copy_selected(self) -> None:
        selected = self.tree.selection()
        if not selected:
            self.status.configure(text="Select a name")
            return
        name = self.tree.item(selected[0], "values")[0]
        self._copy_text(name)

    def copy_all(self) -> None:
        names = [self.tree.item(item_id, "values")[0] for item_id in self.tree.get_children()]
        if not names:
            self.status.configure(text="No names")
            return
        self._copy_text("\n".join(names))


def run_gui(args: argparse.Namespace) -> None:
    import tkinter as tk
    from tkinter import messagebox, ttk

    root = tk.Tk()
    app = App(root, args, ttk, messagebox)
    app.start()
    root.mainloop()


if __name__ == "__main__":
    main()
