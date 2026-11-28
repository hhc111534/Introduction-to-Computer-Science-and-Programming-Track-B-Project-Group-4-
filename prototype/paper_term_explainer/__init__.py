"""Context-aware, source-linked paper terminology explanations."""

from .client import DeepSeekClient, DeepSeekConfig
from .models import (
    Document,
    Evidence,
    ExplanationResult,
    InputError,
    Selection,
    TextBlock,
)
from .service import PaperExplainer

__all__ = [
    "DeepSeekClient",
    "DeepSeekConfig",
    "Document",
    "Evidence",
    "ExplanationResult",
    "InputError",
    "PaperExplainer",
    "Selection",
    "TextBlock",
]
