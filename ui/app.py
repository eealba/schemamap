import sys
import tkinter as tk
import tkinter.messagebox as tkmb
from pathlib import Path
from typing import Optional

from core import __version__
from core.workspace import Workspace, WorkspaceError
from ui.config import Config
from ui.folder_chooser import FolderChooser
from ui.main_window import MainWindow


class App:
    def __init__(self, workspace_override: Optional[str] = None) -> None:
        self._config = Config()
        self._workspace: Optional[Workspace] = None
        self._root = tk.Tk()
        self._root.title("SchemaMap v{}".format(__version__))
        self._root.geometry("1200x700")
        self._root.minsize(800, 500)

        self._setup_mac_menu()

        try:
            from tkinter import ttk
            style = ttk.Style()
            style.configure("TButton", padding=(6, 2))
        except Exception:
            pass

        ws_path = workspace_override or self._config.workspace_path
        if ws_path:
            self._try_init_workspace(ws_path)

        if self._workspace is None:
            self._choose_workspace()

        if self._workspace is not None:
            self._config.save()
            self._main_window = MainWindow(self._root, self._workspace, self._config)
            self._root.protocol("WM_DELETE_WINDOW", self._on_close)
        else:
            self._root.destroy()
            sys.exit(0)

    def _setup_mac_menu(self) -> None:
        menubar = tk.Menu(self._root)
        self._root.config(menu=menubar)

        about_text = (
            "SchemaMap v{}\n\n"
            "Database schema metadata manager.\n"
            "GUI: tkinter (stdlib-only)\n\n"
            "Author: Edgar Enrique Alba Barrile"
        ).format(__version__)

        def _show_about():
            tkmb.showinfo("About SchemaMap", about_text)

        self._root.createcommand("tkAboutDialog", _show_about)

        if sys.platform == "darwin":
            app_menu = tk.Menu(menubar, name="apple")
            menubar.add_cascade(menu=app_menu)
            app_menu.add_command(label="About SchemaMap", command=_show_about)
            app_menu.add_separator()

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Change Workspace\u2026", command=self._change_workspace_cmd)
        file_menu.add_separator()
        file_menu.add_command(label="Quit", command=self._on_close)

    def _change_workspace_cmd(self) -> None:
        self._main_window._change_workspace()

    def _try_init_workspace(self, path: str) -> None:
        try:
            self._workspace = Workspace(path)
        except WorkspaceError:
            pass

    def _choose_workspace(self) -> None:
        while self._workspace is None:
            path = FolderChooser.choose(self._root, self._config.workspace_path)
            if path is None:
                if not tkmb.askyesno("Exit", "No workspace selected. Exit SchemaMap?"):
                    continue
                return
            try:
                self._workspace = Workspace(path)
            except WorkspaceError:
                try:
                    ws_path = Path(path)
                    ws_path.mkdir(parents=True, exist_ok=True)
                    systems_file = ws_path / "systems.json"
                    systems_file.write_text(
                        '{"systems": []}\n', encoding="utf-8"
                    )
                    self._workspace = Workspace(path)
                except (OSError, WorkspaceError) as e:
                    tkmb.showerror("Error", "Failed to create workspace: {}".format(e))
                    continue
            self._config.workspace_path = path

    def _on_close(self) -> None:
        self._config.ui_state = self._main_window.get_ui_state()
        self._config.save()
        self._root.destroy()

    def run(self) -> None:
        self._root.mainloop()
