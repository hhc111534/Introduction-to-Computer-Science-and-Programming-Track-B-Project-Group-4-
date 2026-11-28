
from dataclasses import asdict, dataclass
from typing import Any, Literal


class InputError(ValueError):
    """Invalid document or stale/mismatched selection."""


def _text(value: Any, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"{name} must be a non-empty string")


def _integer(value: Any, name: str, minimum: int = 0) -> None:
    if type(value) is not int or value < minimum:
        raise InputError(f"{name} must be an integer >= {minimum}")


@dataclass(frozen=True, slots=True)
class TextBlock:
    block_id: str
    page: int
    text: str
    order: int
    section: str = ""

    def __post_init__(self) -> None:
        _text(self.block_id, "block_id")
        _text(self.text, "text")
        _integer(self.page, "page", 1)
        _integer(self.order, "order")
        if not isinstance(self.section, str):
            raise InputError("section must be a string")


@dataclass(frozen=True, slots=True)
class Document:
    document_id: str
    blocks: tuple[TextBlock, ...]

    def __post_init__(self) -> None:
        _text(self.document_id, "document_id")
        blocks = tuple(self.blocks)
        if not blocks or not all(isinstance(b, TextBlock) for b in blocks):
            raise InputError("blocks must contain at least one TextBlock")
        if len({b.block_id for b in blocks}) != len(blocks):
            raise InputError("block_id must be unique within a document")
        if len({b.order for b in blocks}) != len(blocks):
            raise InputError("block order must be unique within a document")
        object.__setattr__(self, "blocks", tuple(sorted(blocks, key=lambda b: b.order)))


@dataclass(frozen=True, slots=True)
class Selection:
    document_id: str
    block_id: str
    selected_text: str
    start: int
    end: int

    def __post_init__(self) -> None:
        for name in ("document_id", "block_id", "selected_text"):
            _text(getattr(self, name), name)
        _integer(self.start, "start")
        _integer(self.end, "end", 1)
        if self.end <= self.start:
            raise InputError("end must be greater than start")


@dataclass(frozen=True, slots=True)
class Evidence:
    evidence_id: str
    block_id: str
    page: int
    section: str
    start: int
    end: int
    text: str


@dataclass(frozen=True, slots=True)
class SelectionContext:
    selection: Selection
    snippets: tuple[Evidence, ...]


@dataclass(frozen=True, slots=True)
class PreparedRequest:
    context: SelectionContext
    evidence: tuple[Evidence, ...]


@dataclass(frozen=True, slots=True)
class Explanation:
    definition: str
    in_this_paper: str
    role: str
    background: str
    limitations: tuple[str, ...]
    cited_evidence_ids: tuple[str, ...]
    evidence_sufficient: bool


@dataclass(frozen=True, slots=True)
class ErrorInfo:
    code: str
    message: str
    retryable: bool = False


@dataclass(frozen=True, slots=True)
class ExplanationResult:
    document_id: str
    selection: Selection
    status: Literal["ok", "insufficient_evidence", "error"]
    explanation: Explanation | None = None
    evidence: tuple[Evidence, ...] = ()
    error: ErrorInfo | None = None

    def to_dict(self) -> dict[str, Any]:
        """JSON-compatible output for a desktop UI (including selection identity)."""
        # JSON round-tripping converts nested tuples into lists.
        import json

        return json.loads(json.dumps(asdict(self), ensure_ascii=False))
