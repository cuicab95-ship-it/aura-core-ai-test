import argparse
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


def _default_output_path() -> Path:
    return Path(__file__).resolve().parent.parent / "product_intelligence_reports.json"


def _default_state_path() -> Path:
    return Path(__file__).resolve().parent.parent / ".pipeline_state.json"


def _load_json(path: Path, default):
    if not path.exists():
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_json(path: Path, payload):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--incremental", action="store_true")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()

    loader = ResearchBatchLoader(_default_data_dir())
    cleaner = SessionNotesCleaner()
    taxonomy = TaxonomyClassifier()
    reports_builder = IntelligenceReportBuilder(taxonomy)
    result_path = _default_output_path()
    pipeline_state_path = _default_state_path()

    all_batches = loader.list_batches()
    if not all_batches:
        raise FileNotFoundError(f"No se encontraron batches validos en {loader.base_path}")

    if args.all:
        processed_batches = []
    else:
        state = _load_json(pipeline_state_path, {"processed_batches": []})
        processed_batches = state.get("processed_batches", [])

    if args.incremental and not args.all:
        target_batches = [b for b in all_batches if b not in processed_batches]
    else:
        target_batches = all_batches

    if not target_batches:
        print("No hay batches nuevos para procesar.")
        return

    interviews = []
    notes_frames = []
    backlog = []
    for batch_name in target_batches:
        batch_interviews, batch_notes, batch_backlog = loader.load_batch(batch_name)
        interviews.extend(batch_interviews)
        notes_frames.append(cleaner.clean(batch_notes))
        backlog.extend(batch_backlog)

    notes = pd.concat(notes_frames, ignore_index=True) if notes_frames else pd.DataFrame()

    reports_builder.classify_interviews(interviews)
    reports_builder.classify_notes(notes)

    unified_taxonomy = reports_builder.build_taxonomy(interviews, notes)
    print("Datos clasificados:", unified_taxonomy)

    new_reports = reports_builder.build_reports(interviews, notes, backlog, unified_taxonomy)

    if args.incremental and not args.all and result_path.exists():
        existing_reports = _load_json(result_path, {})
        reports = reports_builder.merge_reports(existing_reports, new_reports)
    else:
        reports = new_reports

    _save_json(result_path, reports)

    updated_processed = sorted(set(processed_batches) | set(target_batches))
    _save_json(pipeline_state_path, {"processed_batches": updated_processed})

    print(f"Reporte generado en: {result_path}")
    print(f"Estado incremental guardado en: {pipeline_state_path}")


if __name__ == "__main__":
    main()
