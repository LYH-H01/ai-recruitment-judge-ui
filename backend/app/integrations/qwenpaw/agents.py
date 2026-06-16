POSITION_AGENT_IDS = {
    "sale": "ZUSAez",
    "sales": "ZUSAez",
    "del": "FwsvT4",
    "delivery": "FwsvT4",
    "dev": "oq8ygz",
    "development": "oq8ygz",
}

POSITION_DISPLAY_AGENT_IDS = {
    "sale": "AI-ZUSAez",
    "sales": "AI-ZUSAez",
    "del": "AI-FwsvT4",
    "delivery": "AI-FwsvT4",
    "dev": "AI-oq8ygz",
    "development": "AI-oq8ygz",
}

POSITION_LABELS = {
    "sale": "sales",
    "sales": "sales",
    "del": "delivery",
    "delivery": "delivery",
    "dev": "development",
    "development": "development",
}


def normalize_position_type(position_type: str | None) -> str:
    key = (position_type or "").strip().lower()
    return POSITION_LABELS.get(key, "sales")


def resolve_qwenpaw_agent_id(position_type: str | None) -> str:
    normalized = normalize_position_type(position_type)
    return POSITION_AGENT_IDS[normalized]


def resolve_display_agent_id(position_type: str | None) -> str:
    normalized = normalize_position_type(position_type)
    return POSITION_DISPLAY_AGENT_IDS[normalized]
