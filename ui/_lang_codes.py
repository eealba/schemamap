"""Map language profile filenames to short language codes used in column names.

Adding a new language is a one-line entry below. The code is appended to
`descripcion_` to form the per-language column name in the Values tab grid.
"""
from typing import Dict


LANG_CODE: Dict[str, str] = {
    "english.json": "en",
    "espanol.json": "es",
    "portugues.json": "pt",
}


def lang_code_for_profile(filename: str) -> str:
    """Return the short code for a profile filename, or the bare stem."""
    if filename in LANG_CODE:
        return LANG_CODE[filename]
    if filename.endswith(".json"):
        return filename[:-5]
    return filename
