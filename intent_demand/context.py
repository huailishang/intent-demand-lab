"""Keep reported context scoped to one task and revision."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TaskContext:
    task_id: str
    revision: int
    statement: str
    batch: str | None = None
    deadline: str | None = None
    phone_available: bool | None = None
    phone_capture_accepted: bool | None = None
    papers_must_stay_home: bool | None = None
    household_scanning_recurs: bool | None = None

    def confirmed_facts(self) -> dict[str, str | bool]:
        """Return only facts supplied in this session, including explicit false."""
        return {
            field: value
            for field, value in vars(self).items()
            if field not in {"task_id", "revision", "statement"} and value is not None
        }
