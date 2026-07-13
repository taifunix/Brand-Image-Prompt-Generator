from __future__ import annotations

from typing import Any, Protocol

from vdg.adapters.codex_cli import CodexCliAdapter


class StructuredLlm(Protocol):
    def analyze(self, post_text: str) -> dict[str, Any]: ...
    def candidates(self, analysis: dict[str, Any]) -> list[dict[str, Any]]: ...
    def review_card(self, card: str, decision: dict[str, Any]) -> dict[str, Any]: ...


class FixtureLlm:
    """Deterministic test adapter; production uses CodexCliAdapter."""
    def analyze(self, post_text: str) -> dict[str, Any]:
        return {"core_claim": "A practical tool is more valuable than a flashy label.", "visual_thesis": "The viewer should instantly understand that practical work matters more than hype.", "message_function": "EXPLAIN", "visual_grammar": "OBJECT_METAPHOR", "scene_module": "PLAIN_ENGLISH"}

    def candidates(self, analysis: dict[str, Any]) -> list[dict[str, Any]]:
        base = {"visual_thesis": analysis["visual_thesis"], "semantic_subject": "practical notebook", "brand_anchor": "canonical Navigator", "support_cluster": "one notebook and route", "focal_point": "Navigator placing the notebook", "scene_module": analysis["scene_module"], "helper": "AI_SPARK", "text_plan": {"mode": "NONE", "labels": []}, "asset_plan": [], "background_level": "LEVEL_0", "scores": {"post_thesis_accuracy": 28, "graphical_not_textual": 18, "immediate_readability": 14, "single_semantic_cluster": 9, "meaningful_navigator_role": 8, "functional_helper_match": 5, "subordinate_background": 5, "brand_identity": 5, "novelty": 2}}
        return [{**base, "candidate_id": key, "primary_action": action, "central_metaphor": metaphor} for key, action, metaphor in (("A", "places a notebook on a clear route", "notebook as the useful center"), ("B", "filters noise away from a notebook", "notebook behind a filter"), ("C", "opens a notebook from a plain case", "tool revealed from a simple case"))]

    def review_card(self, card: str, decision: dict[str, Any]) -> dict[str, Any]:
        return {"status": "PASS", "issues": []}


class CodexWorkflowLlm:
    """Codex-backed semantic stages with explicit JSON contracts."""
    def __init__(self, adapter: CodexCliAdapter):
        self.adapter = adapter

    def analyze(self, post_text: str) -> dict[str, Any]:
        schema = {"type": "object", "required": ["core_claim", "visual_thesis", "message_function", "visual_grammar", "scene_module"], "properties": {"core_claim": {"type": "string"}, "visual_thesis": {"type": "string", "pattern": "^The viewer should instantly understand that"}, "message_function": {"type": "string"}, "visual_grammar": {"type": "string"}, "scene_module": {"type": "string"}}, "additionalProperties": False}
        return self.adapter.generate(schema, "Analyze this post for a visual-decision compiler. Return JSON only. Do not invent facts.\nPOST:\n" + post_text)

    def candidates(self, analysis: dict[str, Any]) -> list[dict[str, Any]]:
        schema = {"type": "object", "required": ["candidates"], "properties": {"candidates": {"type": "array", "minItems": 3, "maxItems": 3, "items": {"type": "object"}}}, "additionalProperties": False}
        result = self.adapter.generate(schema, "Create exactly three materially distinct visual candidates for this fixed analysis. Return JSON only.\nANALYSIS:\n" + str(analysis))
        return result["candidates"]

    def review_card(self, card: str, decision: dict[str, Any]) -> dict[str, Any]:
        schema = {"type": "object", "required": ["status", "issues"], "properties": {"status": {"enum": ["PASS", "REPAIR"]}, "issues": {"type": "array", "items": {"type": "string"}}}, "additionalProperties": False}
        return self.adapter.generate(schema, "Independently review this Decision Card against the frozen decision. Return JSON only.\nDECISION:\n" + str(decision) + "\nCARD:\n" + card)
