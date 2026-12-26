from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path
from sqlite3 import Error as SQLiteError
from tkinter import filedialog, messagebox, ttk
from typing import Callable

from .csv_import import (
    CSVTable,
    ColumnMapping,
    ImportOptions,
    ImportResult,
    auto_mapping,
    import_transactions,
    read_csv_table,
)
from .detection import detect_candidates, summarize
from .models import Candidate, Review, ReviewStatus
from .reports import export_report, format_money
from .storage import Store, default_data_file

_NONE = "(not mapped)"
_SIGN_LABELS = {
    "Negative values are expenses": "negative_expenses",
    "Positive values are expenses": "positive_expenses",
}


class ImportDialog:
    def __init__(
        self,
        parent: tk.Tk,
        source: Path,
        table: CSVTable,
        on_import: Callable[[CSVTable, ImportOptions], tuple[ImportResult, int]],
    ):
        self.source = source
        self.table = table
        self.on_import = on_import
        self.mapping = auto_mapping(table.headers)
        self.window = tk.Toplevel(parent)
        self.window.title("Import billing CSV")
        self.window.geometry("860x720")
        self.window.minsize(720, 580)
        self.window.transient(parent)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.configure(background="#eef2f7")
        self._build()
        self.window.bind_all("<Control-i>", lambda _: self._import())

    def _build(self) -> None:
        self.window.columnconfigure(0, weight=1)
        self.window.rowconfigure(1, weight=1)
        header = ttk.Frame(self.window, style="DialogHeader.TFrame", padding=(20, 16))
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Map your statement columns", style="DialogTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text=(
                f"{self.source.name}  |  {len(self.table.rows)} rows  |  "
                f"{self.table.encoding}  |  delimiter {self.table.delimiter!r}"
            ),
            style="DialogMuted.TLabel",
            wraplength=760,
        ).grid(row=1, column=0, sticky="w", pady=(6, 0))

        body = ttk.Frame(self.window, style="Card.TFrame", padding=20)
        body.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(9, weight=1)

        values = [_NONE, *self.table.headers]
        self.variables: dict[str, tk.StringVar] = {}
        fields = (
            ("date", "Date *"),
            ("description", "Description / merchant *"),
            ("amount", "Single amount"),
            ("debit", "Debit / withdrawal"),
            ("credit", "Credit / deposit"),
            ("currency", "Currency"),
            ("account", "Account"),
        )
        for row, (field, label) in enumerate(fields):
            ttk.Label(body, text=label, style="CardText.TLabel").grid(row=row, column=0, sticky="w", padx=(0, 16), pady=2)
            initial = getattr(self.mapping, field) or _NONE
            variable = tk.StringVar(value=initial)
            self.variables[field] = variable
            ttk.Combobox(body, textvariable=variable, values=values, state="readonly").grid(
                row=row, column=1, sticky="ew", pady=2
            )

        ttk.Label(
            body,
            text="Use either Single amount, or Debit plus Credit. Empty optional fields can stay unmapped.",
            style="Muted.TLabel",
            wraplength=760,
        ).grid(row=7, column=0, columnspan=2, sticky="w", pady=(8, 4))

        options = ttk.Frame(body, style="Review.TFrame", padding=(8, 4))
        options.grid(row=8, column=0, columnspan=2, sticky="ew", pady=6)
        options.columnconfigure(1, weight=1)
        options.columnconfigure(3, weight=1)
        ttk.Label(options, text="Amount signs", style="ReviewText.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.sign_variable = tk.StringVar(value="Negative values are expenses")
        ttk.Combobox(
            options,
            textvariable=self.sign_variable,
            values=list(_SIGN_LABELS),
            state="readonly",
            width=28,
        ).grid(row=0, column=1, sticky="ew", padx=(0, 16))
        ttk.Label(options, text="Default currency", style="ReviewText.TLabel").grid(row=0, column=2, sticky="w", padx=(0, 8))
        self.currency_variable = tk.StringVar(value="JPY")
        ttk.Entry(options, textvariable=self.currency_variable, width=10).grid(row=0, column=3, sticky="w")
        ttk.Label(options, text="Default account", style="ReviewText.TLabel").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=(8, 0))
        self.account_variable = tk.StringVar()
        ttk.Entry(options, textvariable=self.account_variable).grid(
            row=1, column=1, columnspan=3, sticky="ew", pady=(8, 0)
        )

        preview_frame = ttk.Frame(body, style="Card.TFrame")
        preview_frame.grid(row=9, column=0, columnspan=2, sticky="nsew", pady=(12, 0))
        preview_frame.columnconfigure(0, weight=1)
        preview_frame.rowconfigure(1, weight=1)
        ttk.Label(preview_frame, text="SOURCE PREVIEW  /  READ ONLY", style="Eyebrow.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 6))
        preview = tk.Text(
            preview_frame,
            height=7,
            wrap="none",
            font="TkFixedFont",
            background="#ffffff",
            foreground="#172033",
            relief="solid",
            borderwidth=1,
        )
        preview_y = ttk.Scrollbar(preview_frame, orient="vertical", command=preview.yview)
        preview_y.grid(row=1, column=1, sticky="ns")
        preview_x = ttk.Scrollbar(preview_frame, orient="horizontal", command=preview.xview)
        preview_x.grid(row=2, column=0, sticky="ew")
        preview.configure(yscrollcommand=preview_y.set, xscrollcommand=preview_x.set)
        preview.grid(row=1, column=0, sticky="nsew")
        preview.insert("1.0", "\t".join(self.table.headers) + "\n")
        for row in self.table.rows[:6]:
            preview.insert("end", "\t".join(row) + "\n")
        preview.configure(state="disabled")

        self.error_variable = tk.StringVar()
        ttk.Label(self.window, textvariable=self.error_variable, style="Error.TLabel", wraplength=780).grid(
            row=2, column=0, sticky="w", padx=24, pady=(4, 0)
        )
        footer = ttk.Frame(self.window, padding=(20, 10, 20, 20))
        footer.grid(row=3, column=0, sticky="ew")
        footer.columnconfigure(0, weight=1)
        ttk.Label(footer, text="The source file is read locally and never uploaded.", style="FooterMuted.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Button(footer, text="Cancel", command=self.close).grid(row=0, column=1, padx=(8, 0))
        ttk.Button(footer, text="Import transactions", style="Primary.TButton", command=self._import).grid(row=0, column=2, padx=(8, 0))

    def _selected(self, field: str) -> str:
        value = self.variables[field].get()
        return "" if value == _NONE else value

    def _import(self) -> None:
        mapping = ColumnMapping(**{field: self._selected(field) for field in self.variables})
        options = ImportOptions(
            mapping=mapping,
            default_currency=self.currency_variable.get(),
            default_account=self.account_variable.get(),
            amount_convention=_SIGN_LABELS[self.sign_variable.get()],
        )
        try:
            result, inserted = self.on_import(self.table, options)
        except (OSError, ValueError, SQLiteError) as exc:
            self.error_variable.set(str(exc))
            return
        message = f"Imported {inserted} new transaction(s); {len(result.transactions) - inserted} already existed."
        if result.issues:
            details = "\n".join(f"Row {issue.row}: {issue.message}" for issue in result.issues[:8])
            messagebox.showwarning(
                "Import completed with skipped rows",
                f"{message}\nSkipped {len(result.issues)} row(s).\n\n{details}",
                parent=self.window,
            )
        else:
            messagebox.showinfo("Import complete", message, parent=self.window)
        self.close()

    def close(self) -> None:
        self.window.unbind_all("<Control-i>")
        self.window.destroy()


class SubwatchApp:
    def __init__(self, root: tk.Tk, store: Store):
        self.root = root
        self.store = store
        self.candidates: list[Candidate] = []
        self.reviews: dict[tuple[str, str], Review] = {}
        self.selected: Candidate | None = None
        self._closed = False

        self.root.title("Subwatch - Local subscription tracking")
        self.root.geometry("1180x760")
        self.root.minsize(920, 620)
        self.root.configure(background="#f1f5f9")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.confirmed_variable = tk.StringVar()
        self.unreviewed_variable = tk.StringVar()
        self.status_variable = tk.StringVar(value="Import a billing CSV to begin.")
        self.count_variable = tk.StringVar(value="No candidates yet")
        self.alias_variable = tk.StringVar()
        self.frequency_variable = tk.StringVar(value="auto")
        self.show_excluded_variable = tk.BooleanVar(value=False)
        self._configure_styles()
        self._build_menu()
        self.root.bind("<Control-o>", lambda _: self.open_import_dialog())
        self.root.bind("<Control-e>", lambda _: self.export_analysis())
        self._build_layout()
        self.refresh()

    def _configure_styles(self) -> None:
        default_font = tkfont.nametofont("TkDefaultFont", root=self.root)
        default_font.configure(size=10)
        fixed_font = tkfont.nametofont("TkFixedFont", root=self.root)
        fixed_font.configure(size=9)
        hero_font = tkfont.Font(
            self.root, name="SubwatchHeroFont", family=default_font.actual("family"), size=26, weight="bold"
        )
        brand_font = tkfont.Font(
            self.root, name="SubwatchBrandFont", family=default_font.actual("family"), size=9, weight="bold"
        )
        section_font = tkfont.Font(
            self.root, name="SubwatchSectionFont", family=default_font.actual("family"), size=12, weight="bold"
        )
        metric_font = tkfont.Font(
            self.root, name="SubwatchMetricFont", family=default_font.actual("family"), size=15, weight="bold"
        )
        dialog_title_font = tkfont.Font(
            self.root, name="SubwatchDialogTitleFont", family=default_font.actual("family"), size=16, weight="bold"
        )
        button_font = tkfont.Font(
            self.root, name="SubwatchButtonFont", family=default_font.actual("family"), size=10, weight="bold"
        )
        self.fonts = (hero_font, brand_font, section_font, metric_font, dialog_title_font, button_font)

        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TFrame", background="#eef2f7")
        style.configure("DialogHeader.TFrame", background="#ecfdf5")
        style.configure(
            "Card.TFrame", background="#ffffff", bordercolor="#dbe4ee", borderwidth=1, relief="solid"
        )
        style.configure("Review.TFrame", background="#f8fafc")
        style.configure("TLabel", background="#eef2f7", foreground="#0f172a", font="TkDefaultFont")
        style.configure("CardText.TLabel", background="#ffffff", foreground="#334155", font="TkDefaultFont")
        style.configure("ReviewText.TLabel", background="#f8fafc", foreground="#475569", font="TkDefaultFont")
        style.configure("Muted.TLabel", background="#ffffff", foreground="#64748b")
        style.configure("FooterMuted.TLabel", background="#eef2f7", foreground="#64748b")
        style.configure("Error.TLabel", background="#eef2f7", foreground="#b91c1c")
        style.configure("DialogMuted.TLabel", background="#ecfdf5", foreground="#52706b")
        style.configure("Count.TLabel", background="#e0f2fe", foreground="#0369a1", font="SubwatchBrandFont", padding=(8, 3))
        style.configure("Eyebrow.TLabel", background="#ffffff", foreground="#0f766e", font="SubwatchBrandFont")
        style.configure("Subtitle.TLabel", background="#eef2f7", foreground="#64748b", font="TkDefaultFont")
        style.configure("SectionTitle.TLabel", background="#ffffff", foreground="#0f172a", font="SubwatchSectionFont")
        style.configure("DialogTitle.TLabel", background="#ecfdf5", foreground="#0f766e", font="SubwatchDialogTitleFont")
        style.configure("CardTitle.TLabel", background="#ffffff", foreground="#475569", font="SubwatchButtonFont")
        style.configure("Metric.TLabel", background="#ffffff", foreground="#0f766e", font="SubwatchMetricFont")
        style.configure("AmberMetric.TLabel", background="#ffffff", foreground="#b45309", font="SubwatchMetricFont")
        style.configure("BlueMetric.TLabel", background="#ffffff", foreground="#1d4ed8", font="SubwatchMetricFont")

        style.configure(
            "TButton",
            background="#e2e8f0",
            foreground="#334155",
            borderwidth=0,
            padding=(12, 7),
            font="TkDefaultFont",
            focusthickness=2,
            focuscolor="#5eead4",
        )
        style.map(
            "TButton",
            background=[("active", "#cbd5e1"), ("disabled", "#f1f5f9")],
            foreground=[("disabled", "#94a3b8")],
        )
        style.configure(
            "Primary.TButton",
            background="#0d9488",
            foreground="#ffffff",
            borderwidth=0,
            font="SubwatchButtonFont",
            padding=(16, 8),
        )
        style.map(
            "Primary.TButton",
            background=[("active", "#0f766e"), ("pressed", "#115e59"), ("disabled", "#ccfbf1")],
            foreground=[("disabled", "#5f857f")],
        )
        style.configure(
            "HeaderSecondary.TButton",
            background="#1e293b",
            foreground="#e2e8f0",
            borderwidth=0,
            padding=(12, 7),
        )
        style.map("HeaderSecondary.TButton", background=[("active", "#334155"), ("pressed", "#475569")])
        style.configure("Card.TCheckbutton", background="#ffffff", foreground="#475569")
        style.map("Card.TCheckbutton", background=[("active", "#ffffff")])
        style.configure(
            "TEntry", fieldbackground="#ffffff", foreground="#0f172a", bordercolor="#cbd5e1", padding=3
        )
        style.configure(
            "TCombobox", fieldbackground="#ffffff", foreground="#0f172a", bordercolor="#cbd5e1", padding=2
        )
        style.map("TCombobox", bordercolor=[("focus", "#0d9488")], arrowcolor=[("active", "#0f766e")])
        style.configure(
            "Treeview",
            rowheight=34,
            font="TkDefaultFont",
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground="#334155",
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            font="SubwatchButtonFont",
            padding=(6, 9),
            background="#e2e8f0",
            foreground="#334155",
            borderwidth=0,
        )
        style.map("Treeview", background=[("selected", "#ccfbf1")], foreground=[("selected", "#134e4a")])
        style.map("Treeview.Heading", background=[("active", "#dbe4ee")])
        style.configure(
            "TScrollbar", background="#cbd5e1", troughcolor="#f1f5f9", borderwidth=0, arrowcolor="#475569"
        )

    def _build_header(self) -> tk.Canvas:
        canvas = tk.Canvas(
            self.root,
            height=136,
            background="#0f172a",
            highlightthickness=0,
            borderwidth=0,
        )
        canvas.create_rectangle(28, 18, 62, 52, fill="#14b8a6", outline="")
        canvas.create_text(45, 35, text="S", fill="#ffffff", font=("TkDefaultFont", 16, "bold"))
        canvas.create_text(76, 19, text="PERSONAL FINANCE, KEPT PRIVATE", anchor="nw", fill="#5eead4", font="SubwatchBrandFont")
        canvas.create_text(74, 39, text="Subwatch", anchor="nw", fill="#f8fafc", font="SubwatchHeroFont")
        canvas.create_text(
            30,
            79,
            text="LOCAL-FIRST  /  NO ACCOUNT  /  OFFLINE",
            anchor="nw",
            fill="#99f6e4",
            font="SubwatchBrandFont",
            tags=("privacy_line",),
        )
        canvas.create_text(
            30,
            103,
            text="See what repeats. Decide what matters. Keep every statement on this device.",
            anchor="nw",
            fill="#d7e4e7",
            font="TkDefaultFont",
            tags=("hero_subtitle",),
        )
        export_button = ttk.Button(
            canvas,
            text="Export analysis",
            style="HeaderSecondary.TButton",
            command=self.export_analysis,
        )
        import_button = ttk.Button(
            canvas,
            text="Import CSV",
            style="Primary.TButton",
            command=self.open_import_dialog,
        )
        canvas.create_window(0, 0, window=export_button, anchor="ne", tags=("export_button",))
        canvas.create_window(0, 0, window=import_button, anchor="ne", tags=("import_button",))
        self.header_canvas = canvas
        canvas.bind("<Configure>", self._draw_header)
        return canvas

    def _draw_header(self, _: object | None = None) -> None:
        canvas = self.header_canvas
        width = max(1, canvas.winfo_width())
        compact = width < 1000 and self.root.winfo_height() < 720
        canvas.configure(height=112 if compact else 136)
        canvas.itemconfigure("privacy_line", state="hidden" if compact else "normal")
        canvas.coords("hero_subtitle", 30, 82 if compact else 103)
        height = 112 if compact else 136
        canvas.delete("artwork")
        start_color = (15, 23, 42)
        end_color = (15, 118, 110)
        strips = 72
        for index in range(strips):
            ratio = index / max(1, strips - 1)
            color = tuple(round(start + (end - start) * ratio) for start, end in zip(start_color, end_color))
            x0 = round(width * index / strips)
            x1 = round(width * (index + 1) / strips) + 1
            canvas.create_rectangle(
                x0,
                0,
                x1,
                height,
                fill="#%02x%02x%02x" % color,
                outline="",
                tags=("artwork",),
            )
        canvas.create_oval(width - 260, -110, width + 30, 180, fill="#17666c", outline="", tags=("artwork",))
        canvas.create_oval(width - 165, 55, width + 85, 305, fill="#127078", outline="", tags=("artwork",))
        points = (
            width - 390, 112,
            width - 330, 88,
            width - 270, 99,
            width - 210, 66,
            width - 150, 79,
            width - 90, 45,
        )
        canvas.create_line(*points, fill="#5eead4", width=2, smooth=True, tags=("artwork",))
        for index in range(0, len(points), 2):
            x, y = points[index], points[index + 1]
            canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#ccfbf1", outline="", tags=("artwork",))
        canvas.tag_lower("artwork")
        canvas.coords("export_button", width - 172, 36 if compact else 40)
        canvas.coords("import_button", width - 24, 36 if compact else 40)

    def _build_menu(self) -> None:
        menu = tk.Menu(self.root)
        file_menu = tk.Menu(menu, tearoff=False)
        file_menu.add_command(label="Import CSV...", accelerator="Ctrl+O", command=self.open_import_dialog)
        file_menu.add_command(label="Export analysis...", accelerator="Ctrl+E", command=self.export_analysis)
        file_menu.add_separator()
        file_menu.add_command(label="Back up local data...", command=self.backup_data)
        file_menu.add_command(label="Restore and merge backup...", command=self.restore_data)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.close)
        menu.add_cascade(label="File", menu=file_menu)
        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label="About Subwatch", command=self._about)
        menu.add_cascade(label="Help", menu=help_menu)
        self.root.configure(menu=menu)

    def _build_layout(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(2, weight=1)
        header = self._build_header()
        header.grid(row=0, column=0, sticky="ew")

        metrics = ttk.Frame(self.root, padding=(24, 12, 24, 12))
        metrics.grid(row=1, column=0, sticky="ew")
        for column in range(3):
            metrics.columnconfigure(column, weight=1, uniform="metrics")
        confirmed = ttk.Frame(metrics, style="Card.TFrame", padding=16)
        confirmed.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        tk.Frame(confirmed, background="#0d9488", height=3).pack(fill="x", pady=(0, 10))
        ttk.Label(confirmed, text="Confirmed cost: monthly / annual", style="CardTitle.TLabel").pack(anchor="w")
        confirmed_value = ttk.Label(confirmed, textvariable=self.confirmed_variable, style="Metric.TLabel", wraplength=300)
        confirmed_value.pack(anchor="w", pady=(8, 0))
        unreviewed = ttk.Frame(metrics, style="Card.TFrame", padding=16)
        unreviewed.grid(row=0, column=1, sticky="nsew", padx=6)
        tk.Frame(unreviewed, background="#d97706", height=3).pack(fill="x", pady=(0, 10))
        ttk.Label(unreviewed, text="Unreviewed monthly estimate", style="CardTitle.TLabel").pack(anchor="w")
        unreviewed_value = ttk.Label(unreviewed, textvariable=self.unreviewed_variable, style="AmberMetric.TLabel", wraplength=300)
        unreviewed_value.pack(anchor="w", pady=(8, 0))
        privacy = ttk.Frame(metrics, style="Card.TFrame", padding=16)
        privacy.grid(row=0, column=2, sticky="nsew", padx=(6, 0))
        tk.Frame(privacy, background="#2563eb", height=3).pack(fill="x", pady=(0, 10))
        ttk.Label(privacy, text="Privacy boundary", style="CardTitle.TLabel").pack(anchor="w")
        privacy_value = ttk.Label(privacy, text="Local only\nNo uploads or accounts", style="BlueMetric.TLabel", wraplength=300)
        privacy_value.pack(anchor="w", pady=(8, 0))

        def bind_metric_wrap(container: ttk.Frame, label: ttk.Label) -> None:
            container.bind(
                "<Configure>",
                lambda event: label.configure(wraplength=max(140, event.width - 34)),
            )

        bind_metric_wrap(confirmed, confirmed_value)
        bind_metric_wrap(unreviewed, unreviewed_value)
        bind_metric_wrap(privacy, privacy_value)

        content = ttk.Frame(self.root, style="Card.TFrame", padding=18)
        content.grid(row=2, column=0, sticky="nsew", padx=24, pady=(0, 12))
        content.columnconfigure(0, weight=1)
        content.rowconfigure(1, weight=3)
        content.rowconfigure(3, weight=1)
        table_header = ttk.Frame(content, style="Card.TFrame")
        table_header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        table_header.columnconfigure(0, weight=1)
        ttk.Label(table_header, text="Recurring-payment candidates", style="SectionTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(table_header, textvariable=self.count_variable, style="Count.TLabel").grid(
            row=0, column=1, sticky="e", padx=(0, 12)
        )
        ttk.Checkbutton(
            table_header,
            text="Show excluded",
            variable=self.show_excluded_variable,
            command=self.refresh,
            style="Card.TCheckbutton",
        ).grid(row=0, column=2, sticky="e")

        columns = ("name", "frequency", "amount", "confidence", "next", "status")
        self.tree = ttk.Treeview(content, columns=columns, show="headings", selectmode="browse")
        headings = {
            "name": "Merchant / plan",
            "frequency": "Cycle",
            "amount": "Typical charge",
            "confidence": "Confidence",
            "next": "Next expected",
            "status": "Review",
        }
        widths = {"name": 260, "frequency": 90, "amount": 150, "confidence": 110, "next": 130, "status": 110}
        for column in columns:
            self.tree.heading(column, text=headings[column])
            self.tree.column(column, width=widths[column], minwidth=75, stretch=column == "name")
        self.tree.grid(row=1, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(content, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        review = ttk.Frame(content, style="Review.TFrame", padding=(12, 12, 12, 10))
        review.grid(row=2, column=0, columnspan=2, sticky="ew")
        review.columnconfigure(1, weight=1)
        review.columnconfigure(3, weight=0)
        ttk.Label(review, text="Plan name", style="ReviewText.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(review, textvariable=self.alias_variable).grid(row=0, column=1, sticky="ew", padx=(0, 16))
        ttk.Label(review, text="Cycle override", style="ReviewText.TLabel").grid(row=0, column=2, sticky="w", padx=(0, 8))
        ttk.Combobox(
            review,
            textvariable=self.frequency_variable,
            values=("auto", "monthly", "yearly"),
            state="readonly",
            width=12,
        ).grid(row=0, column=3, sticky="w", padx=(0, 16))
        self.confirm_button = ttk.Button(review, text="Confirm", style="Primary.TButton", command=lambda: self.review_selected("confirmed"))
        self.confirm_button.grid(row=0, column=4, padx=4)
        self.exclude_button = ttk.Button(review, text="Exclude", command=lambda: self.review_selected("excluded"))
        self.exclude_button.grid(row=0, column=5, padx=4)
        self.reset_button = ttk.Button(review, text="Reset", command=lambda: self.review_selected("unreviewed"))
        self.reset_button.grid(row=0, column=6, padx=4)

        self.evidence = tk.Text(
            content,
            height=8,
            wrap="word",
            font="TkFixedFont",
            background="#0f172a",
            foreground="#e2e8f0",
            selectbackground="#334155",
            insertbackground="#e2e8f0",
            highlightthickness=1,
            highlightbackground="#1e293b",
            relief="flat",
            borderwidth=0,
            padx=10,
            pady=10,
        )
        evidence_scroll = ttk.Scrollbar(content, orient="vertical", command=self.evidence.yview)
        evidence_scroll.grid(row=3, column=2, sticky="ns")
        self.evidence.configure(yscrollcommand=evidence_scroll.set)
        self.evidence.grid(row=3, column=0, columnspan=2, sticky="nsew")
        self.evidence.insert("1.0", "Select a candidate to see its confidence reasons and source transactions.")
        self.evidence.configure(state="disabled")

        ttk.Label(self.root, textvariable=self.status_variable, style="Subtitle.TLabel", anchor="w").grid(
            row=3, column=0, sticky="ew", padx=24, pady=(0, 14)
        )
        self._set_review_buttons("disabled")

    def _set_review_buttons(self, state: str) -> None:
        for button in (self.confirm_button, self.exclude_button, self.reset_button):
            button.configure(state=state)

    def refresh(self) -> None:
        selected_id = self.selected.id if self.selected else None
        self.reviews = self.store.get_reviews()
        transactions = self.store.list_transactions()
        self.candidates = detect_candidates(transactions, self.reviews)
        visible = [
            candidate for candidate in self.candidates
            if self.show_excluded_variable.get() or candidate.status != "excluded"
        ]
        self.tree.delete(*self.tree.get_children())
        self.count_variable.set(f"{len(visible)} shown / {len(self.candidates)} total" if self.candidates else "No candidates yet")
        self.tree.tag_configure("even", background="#ffffff")
        self.tree.tag_configure("odd", background="#f8fafc")
        for index, candidate in enumerate(visible):
            self.tree.insert(
                "",
                "end",
                iid=candidate.id,
                tags=("even" if index % 2 == 0 else "odd",),
                values=(
                    candidate.name,
                    candidate.frequency.capitalize(),
                    f"{format_money(candidate.amount, candidate.currency)} / {'mo' if candidate.frequency == 'monthly' else 'yr'}",
                    candidate.confidence.capitalize(),
                    candidate.next_expected.isoformat() if candidate.next_expected else "-",
                    "Needs review" if candidate.status == "unreviewed" else candidate.status.capitalize(),
                ),
            )
        if selected_id and self.tree.exists(selected_id):
            self.tree.selection_set(selected_id)
            self._on_select()
        else:
            self.selected = None
            self.alias_variable.set("")
            self.frequency_variable.set("auto")
            self._set_review_buttons("disabled")
            self.evidence.configure(state="normal")
            self.evidence.delete("1.0", "end")
            self.evidence.insert("1.0", "Select a candidate to see its confidence reasons and source transactions.")
            self.evidence.configure(state="disabled")
        self._update_summary()
        if self.candidates:
            self.status_variable.set(
                f"{len(self.candidates)} candidate(s) from {len(transactions)} local transaction(s). Review before relying on totals."
            )
        elif transactions:
            self.status_variable.set("Transactions are stored locally, but no monthly or yearly candidates were detected.")
        else:
            self.status_variable.set("Import a billing CSV to begin. Files are parsed locally and never uploaded.")

    def _update_summary(self) -> None:
        summary = summarize(self.candidates)
        confirmed_parts: list[str] = []
        unreviewed_parts: list[str] = []
        unreviewed_count = 0
        for currency in sorted(summary):
            values = summary[currency]
            if values["confirmed_count"]:
                confirmed_parts.append(
                    f"{format_money(values['confirmed_monthly'], currency)} / month\n"
                    f"{format_money(values['confirmed_annual'], currency)} / year"
                )
            if values["unreviewed_count"]:
                unreviewed_parts.append(format_money(values["unreviewed_monthly"], currency))
                unreviewed_count += int(values["unreviewed_count"])
        self.confirmed_variable.set("\n".join(confirmed_parts) if confirmed_parts else "No confirmed subscriptions")
        self.unreviewed_variable.set(
            ("\n".join(unreviewed_parts) + f"\n{unreviewed_count} candidate(s)") if unreviewed_parts else "No unreviewed candidates"
        )

    def _on_select(self, _: object | None = None) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        candidate = next((item for item in self.candidates if item.id == selection[0]), None)
        if candidate is None:
            return
        self.selected = candidate
        review = self.reviews.get((candidate.merchant_key, candidate.currency))
        self.alias_variable.set(candidate.name)
        self.frequency_variable.set(review.frequency if review else "auto")
        self._set_review_buttons("normal")
        lines = [
            f"{candidate.name}  |  {candidate.confidence} confidence  |  {candidate.status}",
            f"Merchant key: {candidate.merchant_key}",
            f"Accounts: {', '.join(candidate.accounts) if candidate.accounts else '(not supplied)'}",
            "",
            "Why this was detected:",
            *(f"- {reason}" for reason in candidate.reasons),
            "",
            "Source charges:",
            *(
                f"- {item.booked_on.isoformat()}  {format_money(item.amount, item.currency)}  {item.description}"
                for item in candidate.transactions
            ),
        ]
        self.evidence.configure(state="normal")
        self.evidence.delete("1.0", "end")
        self.evidence.insert("1.0", "\n".join(lines))
        self.evidence.configure(state="disabled")

    def select_candidate(self, candidate_id: str) -> None:
        if self.tree.exists(candidate_id):
            self.tree.selection_set(candidate_id)
            self.tree.focus(candidate_id)
            self._on_select()

    def review_selected(self, status: ReviewStatus) -> None:
        if self.selected is None:
            return
        candidate = self.selected
        frequency = self.frequency_variable.get()
        if frequency not in ("auto", "monthly", "yearly"):
            raise ValueError("Invalid frequency")
        review = Review(
            merchant_key=candidate.merchant_key,
            currency=candidate.currency,
            status=status,
            alias=self.alias_variable.get(),
            frequency=frequency,
        )
        self.store.save_review(review)
        self.refresh()
        self.status_variable.set(f"{candidate.name}: saved as {status}.")

    def _complete_import(self, table: CSVTable, options: ImportOptions) -> tuple[ImportResult, int]:
        result = import_transactions(table, options)
        inserted = self.store.add_transactions(list(result.transactions))
        self.refresh()
        return result, inserted

    def open_import_dialog(self) -> ImportDialog | None:
        selected = filedialog.askopenfilename(
            parent=self.root,
            title="Select a billing CSV",
            filetypes=(("CSV files", "*.csv"), ("All files", "*.*")),
        )
        if not selected:
            return None
        try:
            return self.open_import_from_path(selected)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Unable to import CSV", str(exc), parent=self.root)
            return None

    def open_import_from_path(self, path: str | Path) -> ImportDialog:
        source = Path(path)
        table = read_csv_table(source)
        return ImportDialog(self.root, source, table, self._complete_import)

    def export_analysis(self) -> None:
        destination = filedialog.asksaveasfilename(
            parent=self.root,
            title="Export analysis JSON",
            defaultextension=".json",
            filetypes=(("JSON files", "*.json"), ("All files", "*.*")),
        )
        if destination:
            try:
                export_report(destination, self.candidates)
            except OSError as exc:
                messagebox.showerror("Export failed", str(exc), parent=self.root)
            else:
                self.status_variable.set("Analysis exported locally.")

    def backup_data(self) -> None:
        destination = filedialog.asksaveasfilename(
            parent=self.root,
            title="Back up local data",
            defaultextension=".json",
            filetypes=(("JSON files", "*.json"), ("All files", "*.*")),
        )
        if destination:
            try:
                self.store.export_backup(destination)
            except OSError as exc:
                messagebox.showerror("Backup failed", str(exc), parent=self.root)
            else:
                self.status_variable.set("Local backup created.")

    def restore_data(self) -> None:
        source = filedialog.askopenfilename(
            parent=self.root,
            title="Restore and merge a Subwatch backup",
            filetypes=(("JSON files", "*.json"), ("All files", "*.*")),
        )
        if not source:
            return
        if not messagebox.askyesno(
            "Merge backup",
            "Merge transactions and new review settings from this backup? Existing records are not deleted or overwritten.",
            parent=self.root,
        ):
            return
        try:
            inserted, reviews = self.store.restore_backup(source)
        except (OSError, ValueError, SQLiteError) as exc:
            messagebox.showerror("Restore failed", str(exc), parent=self.root)
            return
        self.refresh()
        self.status_variable.set(f"Backup merged: {inserted} transaction(s), {reviews} review(s).")

    def _about(self) -> None:
        messagebox.showinfo(
            "About Subwatch",
            "Subwatch analyzes CSV files entirely on this device.\n\n"
            "Recurring payments can include rent, utilities, or unrelated purchases. "
            "Confirm candidates manually. A missing charge does not prove cancellation.\n\n"
            "Local SQLite storage is not encrypted by Subwatch.",
            parent=self.root,
        )

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self.store.close()
        self.root.destroy()


def run(data_file: str | Path | None = None) -> None:
    store = Store(data_file or default_data_file())
    root = tk.Tk()
    try:
        SubwatchApp(root, store)
        root.mainloop()
    finally:
        if root.winfo_exists():
            store.close()
            root.destroy()
