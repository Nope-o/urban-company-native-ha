"""Parse lock cards returned by the Urban Company web homescreen."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


_BATTERY_PATTERN = re.compile(r"\bbattery\s*:\s*(\d+(?:\.\d+)?)\s*%", re.IGNORECASE)


@dataclass(frozen=True)
class LockCard:
    """A Native lock card and the values exposed by the website."""

    appliance_id: str
    name: str
    battery_percent: float | None
    battery_description: str | None


def _as_lock_card(value: dict[str, Any]) -> LockCard | None:
    """Return a parsed lock card when this object describes a lock."""
    action_data = value.get("actionData")
    details = action_data.get("data") if isinstance(action_data, dict) else None
    if not isinstance(details, dict):
        return None

    device_type = details.get("deviceType")
    appliance_type = details.get("applianceType")
    if not (
        (isinstance(device_type, str) and device_type.upper() == "LOCK")
        or (isinstance(appliance_type, str) and appliance_type.upper().startswith("SMART_LOCK"))
    ):
        return None

    appliance_id = value.get("applianceId") or details.get("applianceId")
    if not isinstance(appliance_id, (str, int)) or not str(appliance_id).strip():
        return None

    title = value.get("title")
    name = title.strip() if isinstance(title, str) and title.strip() else "Urban Company lock"
    description = value.get("description")
    description = description if isinstance(description, str) else None
    match = _BATTERY_PATTERN.search(description or "")
    battery_percent = float(match.group(1)) if match else None
    if battery_percent is not None and not 0 <= battery_percent <= 100:
        battery_percent = None

    return LockCard(
        appliance_id=str(appliance_id),
        name=name,
        battery_percent=battery_percent,
        battery_description=description,
    )


def parse_lock_cards(payload: Any) -> list[LockCard]:
    """Find lock cards in the discovery response, ignoring unrelated cards."""
    if not isinstance(payload, dict):
        return []
    success = payload.get("success")
    if isinstance(success, dict):
        root: Any = success.get("data", success)
    else:
        root = payload

    found: dict[str, LockCard] = {}

    def visit(value: Any) -> None:
        if isinstance(value, dict):
            card = _as_lock_card(value)
            if card is not None:
                found.setdefault(card.appliance_id, card)
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(root)
    return list(found.values())
