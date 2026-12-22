import os
from pathlib import Path
from gi.repository import GLib
from .paths import get_model_search_paths

class VoiceManager:
    def __init__(self, parent=None):
        self.parent = parent

    def get_installed_voices(self, lang_code):
        """Safely returns installed voices for a language without shell commands."""
        voices = []
        seen_ids = set()
        search_paths = get_model_search_paths()

        for base_path in search_paths:
            try:
                if not base_path.is_dir():
                    continue
                entries = list(base_path.iterdir())
            except OSError:
                continue
            for filepath in entries:
                # Case-insensitive match for language code prefix (e.g., 'en' or 'en_GB') and .onnx suffix
                name_low = filepath.name.lower()
                if name_low.startswith(lang_code.lower()) and name_low.endswith(".onnx"):
                    base_name = filepath.stem
                    if base_name.lower() in seen_ids:
                        continue
                    parts = base_name.split("-")
                    if len(parts) >= 3:
                        seen_ids.add(base_name.lower())
                        voices.append({
                            'id': base_name,
                            'name': parts[1].capitalize(),
                            'path': str(filepath)
                        })
        return voices
