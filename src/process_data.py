import json
from pathlib import Path

import pandas as pd

from batch_loader import ResearchBatchLoader
from report_builder import IntelligenceReportBuilder
from session_notes import SessionNotesCleaner
from taxonomy_classifier import TaxonomyClassifier


def _default_data_dir() -> Path:
    """Obtiene la ruta de la carpeta de datos"""
    return Path(__file__).resolve().parent.parent / "data"


def main():
    loader = ResearchBatchLoader(_default_data_dir())
    cleaner = SessionNotesCleaner()
    taxonomy = TaxonomyClassifier()
    reports_builder = IntelligenceReportBuilder(taxonomy)

    interviews1, notes1, backlog1 = loader.load_batch("batch_1")
    interviews2, notes2, backlog2 = loader.load_batch("batch_2")

    interviews = interviews1 + interviews2
    notes = pd.concat(
        [cleaner.clean(notes1), cleaner.clean(notes2)],
        ignore_index=True,
    )
    backlog = backlog1 + backlog2

    reports_builder.classify_interviews(interviews)
    reports_builder.classify_notes(notes)

    unified_taxonomy = reports_builder.build_taxonomy(interviews, notes)
    print("Datos clasificados:", unified_taxonomy)

    reports = reports_builder.build_reports(interviews, notes, backlog, unified_taxonomy)

    with open("product_intelligence_reports.json", "w", encoding="utf-8") as f:
        json.dump(reports, f, indent=2)

    print("Reports generated and saved to product_intelligence_reports.json")


if __name__ == "__main__":
    main()
