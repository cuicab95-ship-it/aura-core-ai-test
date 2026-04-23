import json
from pathlib import Path
from typing import Optional

import pandas as pd


class ResearchBatchLoader:
    """Clase para cargar los batch de datos"""

    def __init__(self, base_path: Optional[Path] = None):
        self.base_path = base_path or Path("data")

    def load_batch(self, batch_name: str):
        batch_path = self.base_path / batch_name

        with open(batch_path / "interview_transcripts.json", "r", encoding="utf-8") as f:
            interviews = json.load(f)

        with open(batch_path / "product_backlog.json", "r", encoding="utf-8") as f:
            backlog = json.load(f)

        notes = pd.read_csv(batch_path / "session_notes.csv")

        return interviews, notes, backlog
