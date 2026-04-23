from collections import Counter, defaultdict
from typing import Optional

import pandas as pd

from taxonomy_classifier import TaxonomyClassifier


class IntelligenceReportBuilder:
    """Clasifica y construye resumenes de inteligencia por area de producto."""

    def __init__(self, taxonomy: Optional[TaxonomyClassifier] = None):
        self._taxonomy = taxonomy or TaxonomyClassifier()

    def classify_interviews(self, interviews):
        for interview in interviews:
            if interview.get("product_areas_discussed"):
                areas = [
                    self._taxonomy.normalize_product_area(a)
                    for a in interview["product_areas_discussed"]
                ]
            else:
                areas = self._taxonomy.classify_product_areas(interview.get("transcript", ""))
            interview["classified_areas"] = areas

    def classify_notes(self, notes: pd.DataFrame):
        tax = self._taxonomy

        def areas_for_row(row):
            if row["product_area_tag"] != "unknown":
                return [tax.normalize_product_area(row["product_area_tag"])]
            return tax.classify_product_areas(row["content"])

        notes["classified_areas"] = notes.apply(areas_for_row, axis=1)

    def build_taxonomy(self, interviews, notes: pd.DataFrame):
        all_areas = set()
        for interview in interviews:
            all_areas.update(interview["classified_areas"])
        for areas in notes["classified_areas"]:
            all_areas.update(areas)
        return sorted(all_areas)

    def build_reports(self, interviews, notes: pd.DataFrame, backlog, taxonomy):
        tax = self._taxonomy
        reports = {}

        interview_mentions = Counter()
        for interview in interviews:
            for area in interview["classified_areas"]:
                interview_mentions[area] += 1

        note_mentions = Counter()
        for _, row in notes.iterrows():
            for area in row["classified_areas"]:
                note_mentions[area] += 1

        sentiment_by_area = defaultdict(Counter)
        for _, row in notes.iterrows():
            for area in row["classified_areas"]:
                sentiment_by_area[area][row["sentiment"]] += 1

        themes_by_area = defaultdict(list)
        pain_points_by_area = defaultdict(list)
        feature_requests_by_area = defaultdict(list)

        for _, row in notes.iterrows():
            content = row["content"]
            note_type = row["note_type"]
            for area in row["classified_areas"]:
                if note_type == "insight":
                    themes_by_area[area].append(content)
                elif note_type == "pain_point":
                    pain_points_by_area[area].append(content)
                elif note_type == "feature_request":
                    feature_requests_by_area[area].append(content)

        backlog_by_area = defaultdict(list)
        for item in backlog:
            area = tax.normalize_product_area(item.get("product_area", "unknown"))
            backlog_by_area[area].append(item)

        for area in taxonomy:
            if area == "unknown":
                continue
            report = {
                "count_interviews": interview_mentions[area],
                "count_notes": note_mentions[area],
                "total_mentions": interview_mentions[area] + note_mentions[area],
                "sentiment_distribution": dict(sentiment_by_area[area]),
                "key_themes": themes_by_area[area][:5],
                "pain_points": pain_points_by_area[area][:5],
                "feature_requests": feature_requests_by_area[area][:5],
                "backlog_items": [
                    {"title": item["title"], "status": item["status"], "priority": item["priority"]}
                    for item in backlog_by_area[area]
                ],
                "gaps": []
            }
            if report["total_mentions"] > 0 and not backlog_by_area[area]:
                report["gaps"].append(f"No backlog items for {area}")
            reports[area] = report

        return reports

    @staticmethod
    def merge_reports(existing_reports, new_reports):
        """Fusiona reportes existentes con los de batches nuevos."""
        merged = dict(existing_reports or {})

        for area, new_report in (new_reports or {}).items():
            if area not in merged:
                merged[area] = new_report
                continue

            current = merged[area]

            merged_sentiment = dict(current.get("sentiment_distribution", {}))
            for sentiment, count in new_report.get("sentiment_distribution", {}).items():
                merged_sentiment[sentiment] = merged_sentiment.get(sentiment, 0) + count

            # Evitar duplicar backlog_items por mismo titulo/status/priority.
            backlog_seen = {
                (item.get("title"), item.get("status"), item.get("priority"))
                for item in current.get("backlog_items", [])
            }
            merged_backlog = list(current.get("backlog_items", []))
            for item in new_report.get("backlog_items", []):
                key = (item.get("title"), item.get("status"), item.get("priority"))
                if key not in backlog_seen:
                    merged_backlog.append(item)
                    backlog_seen.add(key)

            merged[area] = {
                "count_interviews": current.get("count_interviews", 0) + new_report.get("count_interviews", 0),
                "count_notes": current.get("count_notes", 0) + new_report.get("count_notes", 0),
                "total_mentions": current.get("total_mentions", 0) + new_report.get("total_mentions", 0),
                "sentiment_distribution": merged_sentiment,
                "key_themes": (current.get("key_themes", []) + new_report.get("key_themes", []))[:5],
                "pain_points": (current.get("pain_points", []) + new_report.get("pain_points", []))[:5],
                "feature_requests": (current.get("feature_requests", []) + new_report.get("feature_requests", []))[:5],
                "backlog_items": merged_backlog,
                "gaps": list(dict.fromkeys(current.get("gaps", []) + new_report.get("gaps", []))),
            }

        return merged
