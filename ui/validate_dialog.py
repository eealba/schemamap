import tkinter as tk
from tkinter import ttk
from typing import Any, Dict, List

_PADDING = 6


def show_validate_dialog(parent: tk.Widget, results: List[Dict[str, Any]]) -> None:
    dialog = tk.Toplevel(parent)
    dialog.title("Batch Validation Results")
    dialog.geometry("800x500")
    dialog.transient(parent)
    dialog.grab_set()

    text_frame = ttk.Frame(dialog, padding=_PADDING)
    text_frame.pack(fill=tk.BOTH, expand=True)

    text_widget = tk.Text(text_frame, wrap=tk.WORD, state=tk.DISABLED)
    scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=text_widget.yview)
    text_widget.configure(yscrollcommand=scrollbar.set)
    text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    text_widget.configure(state=tk.NORMAL)

    if not results:
        text_widget.insert(tk.END, "All tables pass validation.\n")
    else:
        text_widget.insert(tk.END, "{} table(s) with violations:\n\n".format(len(results)))
        for entry in results:
            sys_id = entry["system_id"]
            mod_id = entry["module_id"]
            table_name = entry["table_name"]
            path_str = "{}/{}/{}".format(sys_id, mod_id, table_name)
            text_widget.insert(tk.END, "  {}\n".format(path_str))

            for v in entry["violations"]:
                icon = " [!] " if v.severity == "error" else " [?] "
                text_widget.insert(tk.END, "    {}{}: {}\n".format(icon, v.rule_name, v.message))
            text_widget.insert(tk.END, "\n")

    text_widget.configure(state=tk.DISABLED)

    btn_frame = ttk.Frame(dialog, padding=_PADDING)
    btn_frame.pack(fill=tk.X)
    ttk.Button(btn_frame, text="Close", command=dialog.destroy).pack(side=tk.RIGHT)

    dialog.wait_window()
