
import math
import re
from collections import Counter

from .models import (
    Document,
    Evidence,
    InputError,
    PreparedRequest,
    Selection,
    SelectionContext,
)

_WORDS = re.compile(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*")
_STOP = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "been",
        "by",
        "for",
        "from",
        "has",
        "have",
        "in",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "their",
        "this",
        "to",
        "was",
        "were",
        "which",
        "with",
    ]
)


def tokens(text: str) -> list[str]:
    """Normalize search only; never change source text used by selection offsets."""
    text = re.sub(r"([A-Za-z])-\s*\n\s*([A-Za-z])", r"\1\2", text)
    return [w for w in _WORDS.findall(text.lower()) if w not in _STOP]


class PaperIndex:
    def __init__(
        self, document: Document, *, passage_chars: int = 1600, overlap: int = 200
    ):
        if type(passage_chars) is not int or type(overlap) is not int:
            raise InputError("passage_chars and overlap must be integers")
        if passage_chars < 100 or not 0 <= overlap < passage_chars:
            raise InputError(
                "require passage_chars >= 100 and 0 <= overlap < passage_chars"
            )
        self.document = document
        self._positions = {b.block_id: i for i, b in enumerate(document.blocks)}
        passages = []
        for block in document.blocks:
            start = 0
            while start < len(block.text):
                end = min(start + passage_chars, len(block.text))
                passages.append(self._snippet(block.block_id, start, end))
                if end == len(block.text):
                    break
                start = end - overlap
        self.passages = tuple(passages)
        self._frequencies = [Counter(tokens(p.text)) for p in self.passages]
        self._lengths = [sum(f.values()) for f in self._frequencies]
        self._average = sum(self._lengths) / len(self._lengths) or 1.0
        self._df = Counter(word for f in self._frequencies for word in f)

    def _snippet(self, block_id: str, start: int, end: int) -> Evidence:
        block = self.document.blocks[self._positions[block_id]]
        return Evidence(
            evidence_id=f"{block_id}:{start}:{end}",
            block_id=block_id,
            page=block.page,
            section=block.section,
            start=start,
            end=end,
            text=block.text[start:end],
        )

    def context(
        self, selection: Selection, *, radius: int = 1, max_chars: int = 1600
    ) -> SelectionContext:
        if (
            type(radius) is not int
            or radius < 0
            or type(max_chars) is not int
            or max_chars < 1
        ):
            raise InputError("radius must be >= 0 and max_chars must be >= 1")
        if selection.document_id != self.document.document_id:
            raise InputError("selection belongs to another document")
        if selection.block_id not in self._positions:
            raise InputError("selection block_id does not exist")
        position = self._positions[selection.block_id]
        block = self.document.blocks[position]
        if (
            selection.end > len(block.text)
            or block.text[selection.start : selection.end] != selection.selected_text
        ):
            raise InputError(
                "selection offsets do not match selected_text in original block text"
            )
        if selection.end - selection.start > max_chars:
            raise InputError("selection exceeds the context character limit")
        snippets = []
        for i in range(
            max(0, position - radius),
            min(len(self.document.blocks), position + radius + 1),
        ):
            neighbor = self.document.blocks[i]
            if i == position:
                extra = max_chars - (selection.end - selection.start)
                start = max(0, selection.start - extra // 2)
                start = max(0, min(start, len(neighbor.text) - max_chars))
            elif i < position:
                start = max(0, len(neighbor.text) - max_chars)
            else:
                start = 0
            snippets.append(
                self._snippet(
                    neighbor.block_id, start, min(len(neighbor.text), start + max_chars)
                )
            )
        return SelectionContext(selection=selection, snippets=tuple(snippets))

    def search(
        self, term: str, local_text: str = "", *, top_k: int = 5
    ) -> tuple[Evidence, ...]:
        if type(top_k) is not int or top_k < 1:
            raise InputError("top_k must be a positive integer")
        if not isinstance(term, str) or not term.strip():
            raise InputError("term must be non-empty")
        query = Counter(tokens(term))
        query = Counter({word: count * 4 for word, count in query.items()})
        # Term tokens dominate; local context helps rank uses of ambiguous words.
        query.update(tokens(local_text))
        phrase = " ".join(term.lower().split())
        scores = []
        total = len(self.passages)
        for i, (passage, counts) in enumerate(zip(self.passages, self._frequencies)):
            score = 0.0
            for word, weight in query.items():
                frequency = counts.get(word, 0)
                if not frequency:
                    continue
                df = self._df[word]
                idf = math.log(1 + (total - df + 0.5) / (df + 0.5))
                denominator = frequency + 1.5 * (
                    0.25 + 0.75 * self._lengths[i] / self._average
                )
                score += weight * idf * frequency * 2.5 / denominator
            if re.search(
                r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
                " ".join(passage.text.lower().split()),
            ):
                score += 6.0
            if score > 0:
                scores.append((score, i))
        results: list[Evidence] = []
        for _, i in sorted(scores, key=lambda item: (-item[0], item[1])):
            candidate = self.passages[i]
            if any(self._overlaps(candidate, previous) for previous in results):
                continue
            results.append(candidate)
            if len(results) == top_k:
                break
        return tuple(results)

    @staticmethod
    def _overlaps(a: Evidence, b: Evidence) -> bool:
        if a.block_id != b.block_id:
            return False
        intersection = max(0, min(a.end, b.end) - max(a.start, b.start))
        return intersection / min(a.end - a.start, b.end - b.start) >= 0.5

    def prepare(self, selection: Selection, *, top_k: int = 5) -> PreparedRequest:
        context = self.context(selection)
        current = next(s for s in context.snippets if s.block_id == selection.block_id)
        retrieved = self.search(selection.selected_text, current.text, top_k=top_k)
        # Local evidence comes first. Every prompt snippet is also available for citation.
        evidence = list(context.snippets)
        for passage in retrieved:
            if not any(self._overlaps(passage, existing) for existing in evidence):
                evidence.append(passage)
        return PreparedRequest(context=context, evidence=tuple(evidence))
