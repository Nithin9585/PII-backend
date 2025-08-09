from __future__ import annotations

import json
import logging
import re
from typing import List, Dict, Any

import anyio
import google.generativeai as genai

from ..models import DetectedEntity


class LLMValidator:

    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        # Use a fast, low-cost default; can be made configurable
        self.model = genai.GenerativeModel("gemini-1.5-flash")

    async def validate_entities(
        self, entities: List[DetectedEntity], context_text: str
    ) -> List[DetectedEntity]:
        """Validate entities using LLM context analysis."""
        validated_entities = []

        for entity in entities:
            context = self._build_context(entity, context_text)

            validation_result = await self._validate_with_llm(entity, context)

            entity.validations["llm_contextual_score"] = validation_result["confidence"]
            entity.validations["llm_reasoning"] = validation_result["reasoning"]

            entity.confidence = (entity.confidence + validation_result["confidence"]) / 2
            entity.method = "hybrid" if entity.method in ["rule", "ner"] else "llm"

            validated_entities.append(entity)

        return validated_entities

    def _build_context(self, entity: DetectedEntity, full_text: str) -> str:
        """Build context window around detected entity."""
        return full_text[:200] + "..." if len(full_text) > 200 else full_text

    async def _validate_with_llm(self, entity: DetectedEntity, context: str) -> Dict[str, Any]:
        """Call Gemini to validate entity in context."""
        prompt = (
            "Analyze if the detected "
            f"{entity.type} "
            "entity is correctly identified in this context.\n\n"
            f"Context: {context}\n"
            f"Detected Entity: {entity.value} (type: {entity.type})\n\n"
            "Consider:\n"
            f"1. Is this actually a {entity.type}?\n"
            "2. Does the surrounding context support this identification?\n"
            "3. Could this be a false positive?\n\n"
            "Respond ONLY with minified JSON object with keys confidence (0..1) and reasoning."
        )

        try:
            # Run the blocking SDK call in a worker thread to avoid blocking the event loop
            response = await anyio.to_thread.run_sync(
                lambda: self.model.generate_content(prompt)
            )
            response_text = getattr(response, "text", None) or ""

            # Strip markdown code fences and language hints
            clean = response_text.strip()
            clean = re.sub(r"^```(?:json)?\s*", "", clean, flags=re.IGNORECASE)
            clean = re.sub(r"\s*```$", "", clean)

            # Try to parse JSON; if fails, attempt to extract the first {...} blob
            result: Dict[str, Any]
            try:
                result = json.loads(clean)
            except Exception:
                brace_match = re.search(r"\{[\s\S]*\}", clean)
                if brace_match:
                    try:
                        result = json.loads(brace_match.group(0))
                    except Exception:
                        result = {}
                else:
                    result = {}

            # Fill defaults if keys missing
            conf = result.get("confidence", 0.7)
            try:
                conf = float(conf)
            except Exception:
                conf = 0.7
            conf = max(0.0, min(1.0, conf))

            reasoning_raw = result.get("reasoning", clean)
            reasoning = re.sub(r"\s+", " ", str(reasoning_raw)).strip()

            return {"confidence": conf, "reasoning": reasoning}

        except Exception as e:
            # Fallback if LLM fails; do not leak API keys or sensitive details
            error_message = str(e)
            # Mask potential key-like tokens (e.g., sk-..., AIza...)
            error_message = re.sub(r"sk-[a-zA-Z0-9_\-]+", "sk-***", error_message)
            error_message = re.sub(
                r"AI[a-zA-Z0-9_\-]{10,}", "AI***", error_message
            )
            logging.warning("LLM validation failed: %s", error_message)
            return {
                "confidence": entity.confidence,
                "reasoning": "LLM validation unavailable (authentication/network error)",
            }
