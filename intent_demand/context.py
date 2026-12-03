"""Keep user-confirmed facts scoped to one task and revision."""
from dataclasses import dataclass, fields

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
    delivery_required: bool | None = None
    existing_scanner_available: bool | None = None
    existing_scanner_accepted: bool | None = None
    store_service_confirmed: bool | None = None
    budget: str | None = None

    def confirmed_facts(self) -> dict:
        """Structured user assertions only; raw statement is not parsed."""
        return {f.name: getattr(self, f.name) for f in fields(self)
                if f.name not in {"task_id", "revision", "statement"}
                and getattr(self, f.name) is not None}

    def fact_sources(self) -> dict[str, str]:
        return {key: "user_structured_confirmation" for key in self.confirmed_facts()}
