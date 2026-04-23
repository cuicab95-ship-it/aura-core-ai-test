import re


class TaxonomyClassifier:
    """Mapeo de palabras claves para clasificar los datos del batch"""

    TAXONOMY = {
        "reporting": [
            "report", "reports", "pdf", "csv", "export",
            "scheduled export", "dashboard", "analytics", "metrics", "summary"
        ],
        "billing_payments": [
            "billing", "payment", "invoice", "subscription",
            "charge", "refund", "finance"
        ],
        "user_management": [
            "user", "users", "role", "permission",
            "access", "team", "invite", "sso", "provisioning"
        ],
        "authentication": [
            "login", "signin", "password", "auth",
            "session", "token", "2fa"
        ],
        "mobile": [
            "mobile", "ios", "android", "phone", "app", "dashboard"
        ],
        "notifications": [
            "email", "notification", "alert", "reminder", "slack"
        ],
        "search": [
            "search", "filter", "faceted", "query"
        ],
        "data_integrations": [
            "integration", "api", "sync", "merge", "instance"
        ],
    }

    _AREA_ALIASES = {
        "billing_payments": "billing_payments",
        "billing/payments": "billing_payments",
        "user_management": "user_management",
        "user-management": "user_management",
        "reporting": "reporting",
        "authentication": "authentication",
        "mobile": "mobile",
        "notifications": "notifications",
        "search": "search",
        "data_integrations": "data_integrations",
        "unknown": "unknown",
    }

    @staticmethod
    def normalize_text(text: str) -> str:
        return re.sub(r"\s+", " ", text.lower().strip())

    @classmethod
    def normalize_product_area(cls, area: str) -> str:
        normalized = cls.normalize_text(area).replace("/", "_").replace("-", "_")
        return cls._AREA_ALIASES.get(normalized, "unknown")

    @classmethod
    def classify_product_areas(cls, text: str):
        text = cls.normalize_text(text)
        matched = []
        for area, keywords in cls.TAXONOMY.items():
            for keyword in keywords:
                if keyword in text:
                    matched.append(area)
                    break
        return matched if matched else ["unknown"]
