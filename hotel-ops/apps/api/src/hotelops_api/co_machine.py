"""CleaningOrder status transitions. Illegal edges raise ValueError."""

from __future__ import annotations

from hotelops_api.domain import CleaningOrderStatus

# (from, action) -> to
TRANSITIONS: dict[tuple[CleaningOrderStatus, str], CleaningOrderStatus] = {
    (CleaningOrderStatus.OPEN, "start"): CleaningOrderStatus.IN_PROGRESS,
    (CleaningOrderStatus.OPEN, "cancel"): CleaningOrderStatus.CANCELLED,
    (CleaningOrderStatus.IN_PROGRESS, "pause"): CleaningOrderStatus.PAUSED,
    (CleaningOrderStatus.IN_PROGRESS, "complete"): CleaningOrderStatus.COMPLETE,
    (CleaningOrderStatus.IN_PROGRESS, "cancel"): CleaningOrderStatus.CANCELLED,
    (CleaningOrderStatus.PAUSED, "resume"): CleaningOrderStatus.IN_PROGRESS,
    (CleaningOrderStatus.PAUSED, "cancel"): CleaningOrderStatus.CANCELLED,
}


def transition(current: CleaningOrderStatus, action: str) -> CleaningOrderStatus:
    key = (current, action)
    if key not in TRANSITIONS:
        raise ValueError(f"cannot {action} from {current.value}")
    return TRANSITIONS[key]


def legal_actions(current: CleaningOrderStatus) -> list[str]:
    return sorted({action for (status, action) in TRANSITIONS if status == current})
