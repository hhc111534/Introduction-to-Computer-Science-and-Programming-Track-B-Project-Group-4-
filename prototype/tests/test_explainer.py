import asyncio
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.request import Request

from paper_term_explainer import (
    DeepSeekClient,
    DeepSeekConfig,
    Document,
    InputError,
    PaperExplainer,
    Selection,
    TextBlock,
)
from paper_term_explainer.cli import load_input
from paper_term_explainer.client import (
    APIError,
    _http_transport,
    build_messages,
    parse_explanation,
)
from paper_term_explainer.retrieval import PaperIndex, tokens

SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "sample_input.json"


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.document, self.selection = load_input(SAMPLE)
        self.index = PaperIndex(self.document)
        self.prepared = self.index.prepare(self.selection)

    def answer(self, **changes):
        data = {
            "definition": "图神经网络（graph neural network）。",
            "in_this_paper": "这里指通过邻居信息更新节点表示的 GNN。",
            "role": "用于节点分类。",
            "background": "",
            "limitations": [],
            "cited_evidence_ids": [self.prepared.evidence[0].evidence_id],
            "evidence_sufficient": True,
        }
        data.update(changes)
        return data

    def client(self, data=None, *, finish_reason="stop"):
        answer = self.answer() if data is None else data

        def transport(request, timeout):
            payload = json.loads(request.data.decode("utf-8"))
            self.assertEqual(
                request.full_url, "https://api.deepseek.com/chat/completions"
            )
            self.assertEqual(request.get_header("Authorization"), "Bearer test-key")
            self.assertEqual(timeout, 30)
            self.assertEqual(payload["response_format"], {"type": "json_object"})
            self.assertEqual(payload["messages"][0]["role"], "system")
            self.assertNotIn("test-key", json.dumps(payload))
            return {
                "choices": [
                    {
                        "finish_reason": finish_reason,
                        "message": {"content": json.dumps(answer)},
                    }
                ]
            }

        return DeepSeekClient(DeepSeekConfig(api_key="test-key"), transport=transport)

    def test_context_crosses_page_and_preserves_source(self):
        context = self.index.context(self.selection)
        self.assertEqual([e.page for e in context.snippets], [1, 2, 3])
        for evidence in context.snippets:
            block = next(
                b for b in self.document.blocks if b.block_id == evidence.block_id
            )
            self.assertEqual(evidence.text, block.text[evidence.start : evidence.end])

    def test_same_term_second_occurrence_with_unicode_prefix(self):
        text = "🧪 GNN first. " + "padding " * 300 + "GNN second."
        start = text.rindex("GNN")
        doc = Document("repeat", (TextBlock("b", 1, text, 0),))
        selection = Selection("repeat", "b", "GNN", start, start + 3)
        snippet = PaperIndex(doc).context(selection, max_chars=100).snippets[0]
        self.assertLessEqual(snippet.start, start)
        self.assertGreaterEqual(snippet.end, selection.end)
        self.assertIn("GNN second", snippet.text)
        self.assertNotIn("GNN first", snippet.text)

    def test_stale_selection_is_rejected_before_api_call(self):
        def forbidden(*args):
            self.fail("invalid selections must not call API")

        client = DeepSeekClient(DeepSeekConfig("test-key"), transport=forbidden)
        bad = Selection(self.document.document_id, "p2_b1", "GNN", 0, 3)
        result = PaperExplainer(self.document, client).explain(bad)
        self.assertEqual(result.status, "error")
        self.assertEqual(result.error.code, "invalid_selection")

    def test_selection_cannot_cross_document_boundary(self):
        with self.assertRaises(InputError):
            self.index.prepare(Selection("another-paper", "p2_b1", "GNN", 4, 7))

    def test_missing_block_and_out_of_range_offsets_are_rejected(self):
        for selection in (
            Selection(self.document.document_id, "missing", "GNN", 4, 7),
            Selection(self.document.document_id, "p2_b1", "GNN", 400, 403),
        ):
            with self.subTest(selection=selection), self.assertRaises(InputError):
                self.index.context(selection)

    def test_document_rejects_duplicate_ids_and_orders(self):
        for blocks in (
            (TextBlock("b", 1, "first", 0), TextBlock("b", 2, "second", 1)),
            (TextBlock("a", 1, "first", 0), TextBlock("b", 2, "second", 0)),
        ):
            with self.subTest(blocks=blocks), self.assertRaises(InputError):
                Document("d", blocks)

    def test_reading_order_does_not_depend_on_input_order(self):
        doc = Document(self.document.document_id, tuple(reversed(self.document.blocks)))
        self.assertEqual(doc.blocks, self.document.blocks)

    def test_invalid_numeric_input(self):
        with self.assertRaises(InputError):
            TextBlock("b", True, "text", 0)
        with self.assertRaises(InputError):
            Selection("d", "b", "x", -1, 1)

    def test_search_finds_definition_on_another_page(self):
        result = self.index.search("GNN", top_k=3)
        self.assertTrue(any("graph neural network (GNN)" in e.text for e in result))
        self.assertEqual(len({e.evidence_id for e in result}), len(result))

    def test_exact_search_does_not_boost_substring_in_longer_word(self):
        doc = Document(
            "d", (TextBlock("b1", 1, "scatter", 0), TextBlock("b2", 2, "cat", 1))
        )
        self.assertEqual([e.block_id for e in PaperIndex(doc).search("cat")], ["b2"])

    def test_no_matches_returns_no_search_evidence(self):
        self.assertEqual(self.index.search("unfindablexyz"), ())

    def test_prepare_retrieves_evidence_outside_neighboring_blocks(self):
        doc = Document(
            "remote",
            (
                TextBlock(
                    "definition",
                    1,
                    "A graph neural network (GNN) aggregates neighbors.",
                    0,
                ),
                TextBlock("other1", 2, "Dataset description.", 1),
                TextBlock("other2", 3, "Training settings.", 2),
                TextBlock("selected", 4, "Our GNN improves accuracy.", 3),
            ),
        )
        prepared = PaperIndex(doc).prepare(Selection("remote", "selected", "GNN", 4, 7))
        self.assertNotIn("definition", {e.block_id for e in prepared.context.snippets})
        self.assertIn("definition", {e.block_id for e in prepared.evidence})

    def test_long_blocks_are_searchable_beyond_start(self):
        text = "irrelevant words " * 300 + "RareTerm means a late definition."
        doc = Document("d", (TextBlock("b", 7, text, 0),))
        result = PaperIndex(doc, passage_chars=400, overlap=50).search("RareTerm")
        self.assertTrue(result)
        self.assertGreater(result[0].start, 0)
        self.assertIn("RareTerm", result[0].text)
        self.assertEqual(result[0].text, text[result[0].start : result[0].end])

    def test_search_normalizes_line_hyphenation_only_for_index(self):
        self.assertIn("classification", tokens("classifi-\ncation"))
        self.assertEqual(self.document.blocks[0].text[:2], "We")

    def test_prompt_contains_every_citable_snippet(self):
        content = json.loads(build_messages(self.prepared)[1]["content"])
        ids = {e["evidence_id"] for e in content["paper_evidence"]}
        self.assertTrue(set(content["local_evidence_ids"]).issubset(ids))
        self.assertEqual(content["selection"]["start"], 4)

    def test_end_to_end_mock_response(self):
        result = PaperExplainer(self.document, self.client()).explain(self.selection)
        self.assertEqual(result.status, "ok")
        self.assertEqual(result.selection, self.selection)
        exported = result.to_dict()
        self.assertIsInstance(exported["evidence"], list)
        by_id = {e["evidence_id"]: e for e in exported["evidence"]}
        for cited_id in exported["explanation"]["cited_evidence_ids"]:
            self.assertIn(cited_id, by_id)
        self.assertNotIn("test-key", json.dumps(exported))

    def test_insufficient_evidence_is_distinct_from_api_failure(self):
        client = self.client(
            self.answer(
                evidence_sufficient=False,
                limitations=["论文片段未定义该符号。"],
                cited_evidence_ids=[],
            )
        )
        result = PaperExplainer(self.document, client).explain(self.selection)
        self.assertEqual(result.status, "insufficient_evidence")
        self.assertIsNone(result.error)

    def test_unknown_citation_is_rejected(self):
        result = PaperExplainer(
            self.document, self.client(self.answer(cited_evidence_ids=["invented"]))
        ).explain(self.selection)
        self.assertEqual(result.status, "error")
        self.assertEqual(result.error.code, "invalid_citation")

    def test_truncated_response_is_not_displayed_as_complete(self):
        result = PaperExplainer(
            self.document, self.client(finish_reason="length")
        ).explain(self.selection)
        self.assertEqual(result.error.code, "incomplete_response")

    def test_parser_rejects_invalid_schema(self):
        invalid = [
            "not json",
            "[]",
            json.dumps(self.answer(evidence_sufficient="true")),
            json.dumps(self.answer(cited_evidence_ids=[])),
            json.dumps(self.answer(evidence_sufficient=False, limitations=[])),
            json.dumps(self.answer(definition="")),
            json.dumps(self.answer(limitations="none")),
        ]
        for content in invalid:
            with self.subTest(content=content), self.assertRaises(APIError):
                parse_explanation(content, self.prepared)

    def test_config_hides_key_and_requires_https(self):
        self.assertNotIn("secret-value", repr(DeepSeekConfig("secret-value")))
        for changes in (
            {"api_key": ""},
            {"base_url": "http://example.com"},
            {"timeout": float("nan")},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                DeepSeekConfig(**{"api_key": "test-key", **changes})

    def test_async_interface(self):
        result = asyncio.run(
            PaperExplainer(self.document, self.client()).explain_async(self.selection)
        )
        self.assertEqual(result.status, "ok")

    def test_transport_errors_are_structured_and_do_not_leak_body(self):
        request = Request("https://api.deepseek.com/chat/completions", data=b"{}")
        for status, retryable in ((401, False), (402, False), (429, True), (503, True)):
            failure = HTTPError(
                request.full_url, status, "secret server detail", {}, None
            )
            with (
                self.subTest(status=status),
                patch("paper_term_explainer.client.urlopen", side_effect=failure),
            ):
                with self.assertRaises(APIError) as caught:
                    _http_transport(request, 1)
                self.assertEqual(caught.exception.code, f"http_{status}")
                self.assertEqual(caught.exception.retryable, retryable)
                self.assertNotIn("secret server detail", str(caught.exception))

    def test_network_and_timeout_errors(self):
        request = Request("https://api.deepseek.com/chat/completions", data=b"{}")
        for failure, code in (
            (TimeoutError(), "timeout"),
            (URLError("unreachable"), "network_error"),
            (ConnectionResetError(), "network_error"),
        ):
            with (
                self.subTest(code=code),
                patch("paper_term_explainer.client.urlopen", side_effect=failure),
            ):
                with self.assertRaises(APIError) as caught:
                    _http_transport(request, 1)
                self.assertEqual(caught.exception.code, code)


if __name__ == "__main__":
    unittest.main()
