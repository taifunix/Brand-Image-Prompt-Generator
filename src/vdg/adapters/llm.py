from __future__ import annotations

import json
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
        base = {"visual_thesis": analysis["visual_thesis"], "semantic_subject": "practical notebook", "brand_anchor": "canonical Navigator", "support_cluster": "one notebook and route", "focal_point": "Navigator placing the notebook", "scene_module": analysis["scene_module"], "helper": "AI_SPARK", "text_plan": {"mode": "NONE", "labels": []}, "asset_plan": [], "background_level": "LEVEL_0", "framing_mode": "WHOLE_FIGURE_SAFE", "scores": {"post_thesis_accuracy": 28, "graphical_not_textual": 18, "immediate_readability": 14, "single_semantic_cluster": 9, "meaningful_navigator_role": 8, "functional_helper_match": 5, "subordinate_background": 5, "brand_identity": 5, "novelty": 2}}
        return [{**base, "candidate_id": key, "concept_family": family, "sampling_probability": probability, "primary_action": action, "central_metaphor": metaphor} for key, family, probability, action, metaphor in (("A", "OBJECT_REVEAL", 0.34, "places a notebook at the center", "notebook as the useful center"), ("B", "FILTER", 0.33, "filters noise away from a notebook", "notebook behind a filter"), ("C", "CONTAINER_OPENING", 0.33, "opens a notebook from a plain case", "tool revealed from a simple case"))]

    def review_card(self, card: str, decision: dict[str, Any]) -> dict[str, Any]:
        return {"status": "PASS", "issues": []}


class CodexWorkflowLlm:
    """Codex-backed semantic stages with explicit JSON contracts."""
    def __init__(self, adapter: CodexCliAdapter):
        self.adapter = adapter

    def analyze(self, post_text: str) -> dict[str, Any]:
        schema = {"type": "object", "required": ["core_claim", "audience_takeaway", "emotional_tension", "primary_relationship", "required_facts", "optional_facts", "discarded_details", "prohibited_inferences", "visual_thesis", "message_function", "visual_grammar", "scene_module"], "properties": {"core_claim": {"type": "string"}, "audience_takeaway": {"type": "string"}, "emotional_tension": {"type": "string"}, "primary_relationship": {"type": "string"}, "required_facts": {"type": "array", "items": {"type": "string"}}, "optional_facts": {"type": "array", "items": {"type": "string"}}, "discarded_details": {"type": "array", "items": {"type": "string"}}, "prohibited_inferences": {"type": "array", "items": {"type": "string"}}, "visual_thesis": {"type": "string", "pattern": "^The viewer should instantly understand that"}, "message_function": {"enum": ["EXPLAIN", "COMPARE", "WARN", "REVIEW", "PROVOKE_REPLY", "SHOW_WORKFLOW", "SHOW_CHANGE", "SHOW_CONSEQUENCE", "COMMUNITY", "COZY_RITUAL", "HUMOR", "MILESTONE"]}, "visual_grammar": {"enum": ["OBJECT_METAPHOR", "VISIBLE_ACTION", "CONTRAST", "TRANSFORMATION", "ROUTE", "LOOP", "CHOICE", "FILTER", "BALANCE", "CAUSE_AND_EFFECT"]}, "scene_module": {"type": "string"}}, "additionalProperties": False}
        prompt = "Analyze this post for Navigator Visual Decision Generator. Return JSON only. Extract one thesis, do not translate post line by line, do not invent claims, assets, metrics, or features. Choose exactly one message function, visual grammar and scene module.\nPOST:\n" + post_text
        return self.adapter.generate(schema, prompt)

    def candidates(self, analysis: dict[str, Any]) -> list[dict[str, Any]]:
        score_properties = {name: {"type": "integer", "minimum": 0, "maximum": weight} for name, weight in {"post_thesis_accuracy": 30, "graphical_not_textual": 20, "immediate_readability": 15, "single_semantic_cluster": 10, "meaningful_navigator_role": 8, "functional_helper_match": 5, "subordinate_background": 5, "brand_identity": 5, "novelty": 2}.items()}
        text_plan = {"type": "object", "required": ["mode", "labels"], "properties": {"mode": {"enum": ["NONE", "CONCEPTUAL", "CRITERIA_STRUCTURE", "WORKFLOW", "COZY_LOOP"]}, "labels": {"type": "array", "items": {"type": "string"}, "maxItems": 4}}, "additionalProperties": False}
        candidate = {"type": "object", "required": ["candidate_id", "visual_thesis", "semantic_subject", "brand_anchor", "primary_action", "central_metaphor", "emotional_tension", "support_cluster", "focal_point", "scene_module", "helper", "text_plan", "asset_plan", "predicted_risks", "framing_mode", "scores"], "properties": {"candidate_id": {"type": "string"}, "visual_thesis": {"type": "string"}, "semantic_subject": {"type": "string"}, "brand_anchor": {"type": "string"}, "primary_action": {"type": "string"}, "central_metaphor": {"type": "string"}, "emotional_tension": {"type": "string"}, "support_cluster": {"type": "string"}, "focal_point": {"type": "string"}, "scene_module": {"type": "string"}, "helper": {"enum": [None, "AI_SPARK", "WALLET_BOT", "ANALYST", "GUARDIAN", "HYPE_BOT"]}, "text_plan": text_plan, "asset_plan": {"type": "array", "items": {"type": "string"}, "maxItems": 2}, "predicted_risks": {"type": "array", "items": {"type": "string"}}, "framing_mode": {"enum": ["WHOLE_FIGURE_SAFE", "WAIST_UP_SAFE"]}, "scores": {"type": "object", "required": list(score_properties), "properties": score_properties, "additionalProperties": False}}, "additionalProperties": False}
        candidate["required"].extend(["concept_family", "sampling_probability"])
        candidate["properties"].update({
            "concept_family": {"type": "string", "minLength": 1},
            "sampling_probability": {"type": "number", "exclusiveMinimum": 0, "maximum": 1},
        })
        schema = {"type": "object", "required": ["candidates"], "properties": {"candidates": {"type": "array", "minItems": 3, "maxItems": 3, "items": candidate}}, "additionalProperties": False}
        prompt = "Create exactly three materially distinct candidates for this fixed analysis. Each must preserve the exact visual thesis but use a different central metaphor/action structure, not just a pose or color. Use one cluster, one focal point, minimal text, background LEVEL_0-2, and max two non-canonical assets. Set framing_mode to WHOLE_FIGURE_SAFE when the entire chosen Navigator pose is inside the canvas: standing, sitting, crouching, leaning or otherwise. No part may be cut by a canvas edge; allow natural occlusion by the pose or core object, but never show a truncated fragment at an edge. Set WAIST_UP_SAFE only for a clean deliberate crop at the waist: no partial legs, feet, hands or side silhouette may be clipped. Use only IDs listed in approved_asset_ids for asset_plan; never invent a wordmark, logo, UI, mascot, or rendering reference. Scores must be either official maximum-point values or 0–5 ratings for each criterion. Return JSON only.\nANALYSIS:\n" + json.dumps(analysis)
        prompt = "Use Verbalized Sampling for visual ideation: first model a probability distribution of plausible illustration concept families, then return exactly three samples from three different families. Expose each selected concept_family and its sampling_probability. Do not choose the usual explanation metaphor merely because it is common. A railway switch, tracks, route fork, manual lever, or Navigator switching a path is forbidden unless analysis.visual_grammar is exactly ROUTE and the post genuinely communicates a route or choice.\n" + prompt
        result = self.adapter.generate(schema, prompt)
        return result["candidates"]

    def review_card(self, card: str, decision: dict[str, Any]) -> dict[str, Any]:
        schema = {"type": "object", "required": ["status", "issues"], "properties": {"status": {"enum": ["PASS", "REPAIR"]}, "issues": {"type": "array", "items": {"type": "string"}}}, "additionalProperties": False}
        return self.adapter.generate(schema, "Independently review this Decision Card against the frozen decision. Return JSON only.\nDECISION:\n" + str(decision) + "\nCARD:\n" + card)
