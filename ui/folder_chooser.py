import os
import tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog
from typing import Optional


class FolderChooser:
    @staticmethod
    def choose(parent: tk.Widget, initial_dir: Optional[str] = None) -> Optional[str]:
        path = filedialog.askdirectory(
            parent=parent,
            title="Select SchemaMap Workspace",
            initialdir=initial_dir or os.path.expanduser("~"),
        )
        if not path:
            return None
        return path
