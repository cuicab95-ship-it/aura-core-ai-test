import pandas as pd


class SessionNotesCleaner:
    """Normaliza columnas del csv de notas de sesión"""

    @staticmethod
    def clean(notes: pd.DataFrame) -> pd.DataFrame:
        notes = notes.copy()
        notes.columns = notes.columns.str.strip().str.lower()

        notes["note_type"] = (
            notes["note_type"]
            .str.lower()
            .replace({"insigth": "insight", "pain point": "pain_point", "pain-point": "pain_point"})
        )

        notes["created_at"] = pd.to_datetime(
            notes["created_at"],
            errors="coerce"
        )

        notes["product_area_tag"] = (
            notes["product_area_tag"]
            .fillna("unknown")
            .str.lower()
            .str.strip()
        )

        return notes
