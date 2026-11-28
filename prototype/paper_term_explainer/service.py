

import asyncio
from typing import Protocol

from .client import APIError
from .models import (
    Document,
    ErrorInfo,
    Explanation,
    ExplanationResult,
    InputError,
    PreparedRequest,
    Selection,
)
from .retrieval import PaperIndex


class ExplanationClient(Protocol):
    def generate(self, prepared: PreparedRequest) -> Explanation: ...


class PaperExplainer:
    def __init__(self, document: Document, client: ExplanationClient):
        self.index = PaperIndex(document)
        self.client = client

    def prepare(self, selection: Selection) -> PreparedRequest:
        """Inspect local context and retrieved evidence without an API request."""
        return self.index.prepare(selection)

    def explain(self, selection: Selection) -> ExplanationResult:
        prepared = None
        try:
            prepared = self.prepare(selection)
            explanation = self.client.generate(prepared)
            return ExplanationResult(
                document_id=selection.document_id,
                selection=selection,
                status="ok"
                if explanation.evidence_sufficient
                else "insufficient_evidence",
                explanation=explanation,
                evidence=prepared.evidence,
            )
        except InputError as exc:
            error = ErrorInfo(code="invalid_selection", message=str(exc))
        except APIError as exc:
            error = ErrorInfo(code=exc.code, message=str(exc), retryable=exc.retryable)
        return ExplanationResult(
            document_id=selection.document_id,
            selection=selection,
            status="error",
            evidence=prepared.evidence if prepared else (),
            error=error,
        )

    async def explain_async(self, selection: Selection) -> ExplanationResult:
        """Offload blocking HTTP/search work; UI event-loop integration is caller-owned.

        Cancelling the await does not terminate an already running HTTP request;
        it remains bounded by the configured socket timeout.
        """
        return await asyncio.to_thread(self.explain, selection)
