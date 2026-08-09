import tkinter as tk
import tkinter.messagebox as tkmb
from tkinter import ttk
from typing import Any, Optional

from core.models import TableData, ColumnDef


_TYPES = [
    "CHAR", "VARCHAR2",
    "NUMBER", "INTEGER",
    "DATE", "TIMESTAMP", "TIMESTAMP WITH TIME ZONE",
    "CLOB", "BLOB", "BOOLEAN",
    "UUID", "VIRTUAL",
]

_TIMEZONES = ["UTC", "LOCAL"]


class ColumnEditor(tk.Toplevel):
    def __init__(self, parent: tk.Widget, td: TableData,
                 edit_index: Optional[int] = None) -> None:
        super().__init__(parent)
        self.title("Edit Column" if edit_index is not None else "Add Column")
        self.transient(parent)
        self.grab_set()
        self._td = td
        self._edit_index = edit_index

        frame = ttk.Frame(self, padding=8)
        frame.pack(fill=tk.BOTH, expand=True)
        frame.columnconfigure(1, weight=1)

        r = 0

        # Name
        ttk.Label(frame, text="Column Name:").grid(row=r, column=0, sticky=tk.W, pady=2)
        self._name_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self._name_var).grid(row=r, column=1, sticky=(tk.W, tk.E), pady=2)
        r += 1

        # Type
        ttk.Label(frame, text="Data Type:").grid(row=r, column=0, sticky=tk.W, pady=2)
        self._type_var = tk.StringVar(value="VARCHAR2")
        self._type_cb = ttk.Combobox(frame, textvariable=self._type_var,
                                     values=_TYPES, state="readonly")
        self._type_cb.grid(row=r, column=1, sticky=(tk.W, tk.E), pady=2)
        self._type_cb.bind("<<ComboboxSelected>>", self._on_type)
        r += 1

        # Nullable
        self._nullable_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="Nullable",
                        variable=self._nullable_var).grid(row=r, column=0, columnspan=2, sticky=tk.W)
        r += 1

        # Hidden
        self._hidden_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text="Hidden",
                        variable=self._hidden_var).grid(row=r, column=0, columnspan=2, sticky=tk.W)
        r += 1

        # Autoincrement  (INTEGER / NUMBER only)
        self._autoinc_var = tk.BooleanVar(value=False)
        self._autoinc_cb = ttk.Checkbutton(
            frame, text="Autoincrement (DB generates value)",
            variable=self._autoinc_var, command=self._on_autoinc)
        self._autoinc_cb.grid(row=r, column=0, columnspan=2, sticky=tk.W)
        r += 1

        # App sequence
        self._appseq_var = tk.BooleanVar(value=False)
        self._appseq_cb = ttk.Checkbutton(
            frame, text="App sequence (app generates the value)",
            variable=self._appseq_var, command=self._on_appseq)
        self._appseq_cb.grid(row=r, column=0, columnspan=2, sticky=tk.W)
        r += 1

        # Unique constraint
        self._unique_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text="UNIQUE constraint",
                        variable=self._unique_var).grid(row=r, column=0, columnspan=2, sticky=tk.W)
        r += 1

        # Check constraint
        ttk.Label(frame, text="CHECK constraint:").grid(row=r, column=0, sticky=tk.W, pady=2)
        self._check_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self._check_var).grid(row=r, column=1, sticky=(tk.W, tk.E), pady=2)
        ttk.Label(frame, text='e.g. "VALUE > 0"',
                  foreground="gray").grid(row=r+1, column=1, sticky=tk.W)
        r += 2

        # Sequence format (shown when app sequence checked)
        ttk.Label(frame, text="Sequence format:").grid(row=r, column=0, sticky=tk.W, pady=2)
        self._seqfmt_var = tk.StringVar()
        self._seqfmt_entry = ttk.Entry(frame, textvariable=self._seqfmt_var)
        self._seqfmt_entry.grid(row=r, column=1, sticky=(tk.W, tk.E), pady=2)
        ttk.Label(frame, text='e.g. "FAC-{YYYY}-{SEQ:05}"',
                  foreground="gray").grid(row=r+1, column=1, sticky=tk.W)
        r += 2

        # Timezone (TIMESTAMP WITH TIME ZONE only)
        ttk.Label(frame, text="Timezone:").grid(row=r, column=0, sticky=tk.W, pady=2)
        self._tz_var = tk.StringVar(value="UTC")
        self._tz_cb = ttk.Combobox(frame, textvariable=self._tz_var,
                                   values=_TIMEZONES, state="readonly", width=10)
        self._tz_cb.grid(row=r, column=1, sticky=tk.W, pady=2)
        r += 1

        # Length (CHAR / VARCHAR2)
        ttk.Label(frame, text="Length:").grid(row=r, column=0, sticky=tk.W, pady=2)
        self._length_var = tk.StringVar()
        self._length_entry = ttk.Entry(frame, textvariable=self._length_var, width=10)
        self._length_entry.grid(row=r, column=1, sticky=tk.W, pady=2)
        r += 1

        # Precision / Scale (NUMBER)
        ttk.Label(frame, text="Precision:").grid(row=r, column=0, sticky=tk.W, pady=2)
        self._precision_var = tk.StringVar()
        self._precision_entry = ttk.Entry(frame, textvariable=self._precision_var, width=10)
        self._precision_entry.grid(row=r, column=1, sticky=tk.W, pady=2)
        r += 1

        ttk.Label(frame, text="Scale:").grid(row=r, column=0, sticky=tk.W, pady=2)
        self._scale_var = tk.StringVar()
        self._scale_entry = ttk.Entry(frame, textvariable=self._scale_var, width=10)
        self._scale_entry.grid(row=r, column=1, sticky=tk.W, pady=2)
        r += 1

        # Expression (VIRTUAL only)
        ttk.Label(frame, text="Expression:").grid(row=r, column=0, sticky=tk.NW, pady=2)
        self._expr_text = tk.Text(frame, height=4, wrap=tk.WORD, width=40)
        self._expr_text.grid(row=r, column=1, sticky=(tk.W, tk.E), pady=2)
        ttk.Label(frame, text='e.g. CASE WHEN entity_type_code = \'LEGAL\' THEN legal_name ELSE ... END',
                  foreground="gray", wraplength=400, justify=tk.LEFT).grid(row=r+1, column=1, sticky=tk.W)
        r += 2

        # Default value
        ttk.Label(frame, text="Default value:").grid(row=r, column=0, sticky=tk.W, pady=2)
        self._defval_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self._defval_var).grid(row=r, column=1, sticky=(tk.W, tk.E), pady=2)
        ttk.Label(frame, text='e.g. "true", "false", "SYSDATE"',
                  foreground="gray").grid(row=r+1, column=1, sticky=tk.W)
        r += 2

        # Buttons
        bf = ttk.Frame(frame)
        bf.grid(row=r, column=0, columnspan=2, pady=(8, 0))
        ttk.Button(bf, text="Save",   command=self._save).pack(side=tk.LEFT, padx=2)
        ttk.Button(bf, text="Cancel", command=self.destroy).pack(side=tk.LEFT, padx=2)

        # Load existing data or apply initial conditional visibility
        if edit_index is not None and 0 <= edit_index < len(td.columns):
            self._load(td.columns[edit_index])
        self._on_type()

        self.update()
        self.geometry("+{}+{}".format(parent.winfo_rootx() + 50, parent.winfo_rooty() + 50))

    # ------------------------------------------------------------------

    def _load(self, col: ColumnDef) -> None:
        self._name_var.set(col.name)
        self._type_var.set(col.col_type)
        self._nullable_var.set(col.nullable)
        self._hidden_var.set(col.is_hidden)
        self._autoinc_var.set(col.is_autoincrement)
        self._appseq_var.set(col.is_app_sequence)
        self._unique_var.set(col.unique_constraint)
        self._check_var.set(col.check_constraint or "")
        self._seqfmt_var.set(col.sequence_format or "")
        self._tz_var.set(col.timezone or "UTC")
        self._length_var.set(str(col.length) if col.length is not None else "")
        self._precision_var.set(str(col.precision) if col.precision is not None else "")
        self._scale_var.set(str(col.scale) if col.scale is not None else "")
        self._defval_var.set(col.default_value or "")
        self._expr_text.delete("1.0", tk.END)
        self._expr_text.insert("1.0", col.expression or "")

    def _on_type(self, _: Any = None) -> None:
        t = self._type_var.get()
        is_text    = t in ("CHAR", "VARCHAR2")
        is_number  = t == "NUMBER"
        is_integer = t in ("NUMBER", "INTEGER")
        is_tstz    = t == "TIMESTAMP WITH TIME ZONE"
        is_virtual = t == "VIRTUAL"

        self._set_state(self._length_entry,    tk.NORMAL if is_text    else tk.DISABLED)
        self._set_state(self._precision_entry, tk.NORMAL if is_number  else tk.DISABLED)
        self._set_state(self._scale_entry,     tk.NORMAL if is_number  else tk.DISABLED)
        self._set_state(self._autoinc_cb,      tk.NORMAL if is_integer else tk.DISABLED)
        self._set_state(self._tz_cb,           tk.NORMAL if is_tstz    else tk.DISABLED)
        self._set_state(self._expr_text,       tk.NORMAL if is_virtual else tk.DISABLED)

        # auto-set UTC when TIMESTAMP WITH TIME ZONE selected
        if is_tstz and not self._tz_var.get():
            self._tz_var.set("UTC")

        # autoincrement not applicable to non-integer types
        if not is_integer:
            self._autoinc_var.set(False)

        self._on_appseq()

    def _on_autoinc(self) -> None:
        # autoincrement and app sequence are mutually exclusive
        if self._autoinc_var.get():
            self._appseq_var.set(False)

    def _on_appseq(self) -> None:
        if self._autoinc_var.get():
            self._appseq_var.set(False)
        active = self._appseq_var.get()
        self._set_state(self._seqfmt_entry, tk.NORMAL if active else tk.DISABLED)

    @staticmethod
    def _set_state(widget: tk.Widget, state: str) -> None:
        try:
            widget.configure(state=state)
        except tk.TclError:
            pass

    def _int_field(self, var: tk.StringVar, label: str) -> Optional[int]:
        s = var.get().strip()
        if not s:
            return None
        try:
            return int(s)
        except ValueError:
            tkmb.showerror("Error", "{} must be integer.".format(label), parent=self)
            raise

    def _save(self) -> None:
        name = self._name_var.get().strip()
        if not name:
            tkmb.showerror("Error", "Column name required.", parent=self)
            return
        col_type = self._type_var.get()
        if not col_type:
            tkmb.showerror("Error", "Data type required.", parent=self)
            return

        try:
            length    = self._int_field(self._length_var,    "Length")
            precision = self._int_field(self._precision_var, "Precision")
            scale     = self._int_field(self._scale_var,     "Scale")
        except ValueError:
            return

        is_tstz = col_type == "TIMESTAMP WITH TIME ZONE"
        is_virtual = col_type == "VIRTUAL"
        is_appseq = self._appseq_var.get()
        check_raw = self._check_var.get().strip()
        defval_raw = self._defval_var.get().strip()
        expr_raw = self._expr_text.get("1.0", tk.END).strip() if is_virtual else ""

        col = ColumnDef(
            name=name,
            col_type=col_type,
            nullable=self._nullable_var.get(),
            is_hidden=self._hidden_var.get(),
            is_autoincrement=self._autoinc_var.get(),
            is_app_sequence=is_appseq,
            sequence_format=self._seqfmt_var.get().strip() or None if is_appseq else None,
            timezone=self._tz_var.get() if is_tstz else None,
            length=length,
            precision=precision,
            scale=scale,
            unique_constraint=self._unique_var.get(),
            check_constraint=check_raw or None,
            default_value=defval_raw or None,
            expression=expr_raw or None,
        )

        if self._edit_index is not None and 0 <= self._edit_index < len(self._td.columns):
            self._td.columns[self._edit_index] = col
        else:
            self._td.columns.append(col)

        self.destroy()
