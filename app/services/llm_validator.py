from __future__ import annotations

import json
import logging
import re
from typing import List, Dict, Any, Tuple

import anyio
import google.generativeai as genai

from ..models import DetectedEntity


class LLMValidator:

    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        # Use a fast, low-cost default; can be made configurable
        self.model = genai.GenerativeModel("gemini-2.5-flash")

    async def validate_entities(
        self, entities: List[DetectedEntity], context_text: str, detector=None
    ) -> Tuple[List[DetectedEntity], List[Dict[str, Any]]]:
        """Validate and correct entities using LLM context analysis. Returns (true_entities, false_positives)."""
        validated_entities = []
        false_positives = []

        for entity in entities:
            context = self._build_context(entity, context_text)
            validation_result = await self._validate_with_llm(entity, context)

            entity.validations["llm_contextual_score"] = validation_result["confidence"]
            entity.validations["llm_reasoning"] = validation_result["reasoning"]

            corrected_type = validation_result.get("corrected_type")
            corrected_value = validation_result.get("corrected_value")
            if corrected_type and corrected_type != entity.type:
                entity.type = corrected_type
                entity.validations["llm_type_correction"] = corrected_type
            if corrected_value and corrected_value != entity.value:
                entity.value = corrected_value
                entity.validations["llm_value_correction"] = corrected_value
                # Also update redacted_value if correction is present
                if detector is not None:
                    entity.redacted_value = detector._mask_value(corrected_value, corrected_type or entity.type)
                else:
                    entity.redacted_value = corrected_value

            entity.confidence = (entity.confidence + validation_result["confidence"]) / 2
            entity.method = "hybrid" if entity.method in ["rule", "ner"] else "llm"

            # False positive logic: confidence very low or reasoning says misclassified
            if validation_result["confidence"] < 0.3 or "misclassified" in validation_result["reasoning"].lower() or "false positive" in validation_result["reasoning"].lower():
                false_positives.append({
                    "type": str(entity.type),
                    "reason": validation_result["reasoning"]
                })
            else:
                validated_entities.append(entity)

        return validated_entities, false_positives

    def _build_context(self, entity: DetectedEntity, full_text: str) -> str:
        """Build context window around detected entity."""
        return full_text[:200] + "..." if len(full_text) > 200 else full_text

    async def _validate_with_llm(self, entity: DetectedEntity, context: str) -> Dict[str, Any]:
        """Call Gemini to validate and correct entity in context, with timeout and robust error handling."""
        import anyio
        prompt = (
            "Analyze if the detected entity is correctly identified and, if needed, suggest corrections.\n\n"
            f"Context: {context}\n"
            f"Detected Entity: {entity.value} (type: {entity.type})\n\n"
            "Consider:\n"
            f"1. Is this actually a {entity.type}?\n"
            "2. Does the surrounding context support this identification?\n"
            "3. Could this be a false positive?\n"
            "4. If the entity type or value should be corrected (e.g., 'date' should be 'date of birth'), provide the corrected type and value.\n\n"
            "Respond ONLY with minified JSON object with keys: confidence (0..1), reasoning, corrected_type (optional), corrected_value (optional)."
        )

        try:
            # Add a timeout (e.g., 20 seconds) to avoid hanging
            with anyio.move_on_after(20) as cancel_scope:
                response = await anyio.to_thread.run_sync(
                    lambda: self.model.generate_content(prompt)
                )
            if cancel_scope.cancel_called:
                raise TimeoutError("LLM validation timed out.")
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

            # Correction fields
            corrected_type = result.get("corrected_type")
            corrected_value = result.get("corrected_value")

            return {
                "confidence": conf,
                "reasoning": reasoning,
                "corrected_type": corrected_type,
                "corrected_value": corrected_value,
            }

        except TimeoutError:
            logging.warning("LLM validation timed out.")
            return {
                "confidence": entity.confidence,
                "reasoning": "LLM validation timed out.",
            }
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
                "reasoning": f"LLM validation unavailable: {error_message}",
            }
