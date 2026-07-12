import json
import os
import sys
from typing import Any, Dict, Optional


_CONFIG_DIRNAME = "schemamap"
_CONFIG_FILENAME = "config.json"


class Config:
    def __init__(self) -> None:
        self._config_dir = self._get_config_dir()
        self._config_path = self._config_dir / _CONFIG_FILENAME
        self._data: Dict[str, Any] = {}

        if self._config_path.exists():
            try:
                self._data = json.loads(self._config_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self._data = {}
        else:
            self._config_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _get_config_dir():
        from pathlib import Path
        if sys.platform == "win32":
            base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        else:
            base = Path.home() / ".config"
        return base / _CONFIG_DIRNAME

    @property
    def is_first_run(self) -> bool:
        return "workspace_path" not in self._data

    @property
    def workspace_path(self) -> Optional[str]:
        return self._data.get("workspace_path")

    @workspace_path.setter
    def workspace_path(self, path: str) -> None:
        self._data["workspace_path"] = path

    @property
    def ui_state(self) -> Dict[str, Any]:
        return self._data.get("ui_state", {})

    @ui_state.setter
    def ui_state(self, state: Dict[str, Any]) -> None:
        self._data["ui_state"] = state

    def save(self) -> None:
        self._config_path.write_text(
            json.dumps(self._data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
