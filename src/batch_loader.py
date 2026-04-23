import json
from pathlib import Path
from typing import Optional

import pandas as pd


class ResearchBatchLoader:
    """Clase para cargar los batch de datos"""

    def __init__(self, base_path: Optional[Path] = None):
        self.base_path = base_path or Path("data")

    def list_batches(self):
        """Lista carpetas de batch validas dentro de ``base_path``."""
        if not self.base_path.exists():
            return []

        required_files = {
            "interview_transcripts.json",
            "product_backlog.json",
            "session_notes.csv",
        }

        batches = []
        for child in sorted(self.base_path.iterdir()):
            if not child.is_dir():
                continue
            child_files = {p.name for p in child.iterdir() if p.is_file()}
            if required_files.issubset(child_files):
                batches.append(child.name)
        return batches

    def load_batch(self, batch_name: str):
        batch_path = self.base_path / batch_name

        with open(batch_path / "interview_transcripts.json", "r", encoding="utf-8") as f:
            interviews = json.load(f)

        with open(batch_path / "product_backlog.json", "r", encoding="utf-8") as f:
            backlog = json.load(f)

        notes = pd.read_csv(batch_path / "session_notes.csv")

        return interviews, notes, backlog
