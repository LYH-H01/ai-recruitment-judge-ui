"""JSON-safe serialization utilities."""
import json
from datetime import datetime, date
from decimal import Decimal
from typing import Any


class CustomEncoder(json.JSONEncoder):
    """JSON encoder that handles dates, datetimes, and decimals."""
    def default(self, obj: Any) -> str:
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, date):
            return obj.isoformat()
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


def json_dumps(obj: Any, **kwargs) -> str:
    """Safe JSON serialization with custom encoder."""
    return json.dumps(obj, cls=CustomEncoder, ensure_ascii=False, **kwargs)


def json_loads(s: str | bytes, **kwargs) -> Any:
    """Safe JSON deserialization."""
    return json.loads(s, **kwargs)
