import spacy
from typing import List, Dict
from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine
from ..models import TextSpan, DetectedEntity, EntityType
from .indian_recognizers import (
    AadhaarRecognizer,
    PANRecognizer,
    IndianPhoneRecognizer,
)

class PIIDetector:
    def __init__(self):
        # Initialize spaCy
        self.nlp = spacy.load("en_core_web_sm")
        
        # Initialize Presidio with custom recognizers
        self.analyzer = AnalyzerEngine()
        self.anonymizer = AnonymizerEngine()
        
        # Add custom Indian recognizers
        self.analyzer.registry.add_recognizer(AadhaarRecognizer())
        self.analyzer.registry.add_recognizer(PANRecognizer())
        self.analyzer.registry.add_recognizer(IndianPhoneRecognizer())
    
    def detect_entities(self, spans: List[TextSpan], entities_to_detect: List[str]) -> List[DetectedEntity]:
        """Detect PII entities from text spans."""
        detected_entities = []
        
        for span in spans:
            # Run Presidio analysis
            presidio_results = self.analyzer.analyze(
                text=span.text,
                entities=entities_to_detect,
                language="en"
            )
            
            # Run spaCy NER
            spacy_results = self._run_spacy_ner(span.text)
            
            # Merge results
            merged_entities = self._merge_results(
                span, presidio_results, spacy_results
            )
            
            detected_entities.extend(merged_entities)
        
        return detected_entities
    
    def _run_spacy_ner(self, text: str) -> List[Dict]:
        """Run spaCy NER and return structured results."""
        doc = self.nlp(text)
        results = []
        
        for ent in doc.ents:
            if ent.label_ in ["PERSON", "ORG", "GPE"]:
                results.append({
                    "entity_type": "NAME" if ent.label_ == "PERSON" else "ADDRESS",
                    "start": ent.start_char,
                    "end": ent.end_char,
                    "score": 0.7,
                    "text": ent.text
                })
        
        return results
    
    def _merge_results(self, span: TextSpan, presidio_results, spacy_results) -> List[DetectedEntity]:
        """Merge Presidio and spaCy results into DetectedEntity objects."""
        entities = []
        
        # Process Presidio results
        for result in presidio_results:
            entity = DetectedEntity(
                type=EntityType(result.entity_type),
                value=self._mask_value(span.text[result.start:result.end], result.entity_type),
                confidence=result.score,
                method="rule",
                page_no=span.page_no,
                bbox=span.bbox,  # Use span's bbox for now
                source_span_ids=[span.span_id],
                language=span.language,
                validations={
                    "regex_match": True,
                    "context_score": result.score
                }
            )
            entities.append(entity)
        
        # Process spaCy results
        for result in spacy_results:
            entity = DetectedEntity(
                type=EntityType(result["entity_type"]),
                value=self._mask_value(result["text"], result["entity_type"]),
                confidence=result["score"],
                method="ner",
                page_no=span.page_no,
                bbox=span.bbox,
                source_span_ids=[span.span_id],
                language=span.language,
                validations={
                    "spacy_label": True
                }
            )
            entities.append(entity)
        
        return entities
    
    def _mask_value(self, value: str, entity_type: str) -> str:
        """Mask sensitive values for storage/display."""
        if entity_type == "AADHAAR":
            return f"***-***-{value[-4:]}" if len(value) >= 4 else "***"
        elif entity_type == "PAN":
            return f"*****{value[-2:]}" if len(value) >= 2 else "***"
        elif entity_type == "PHONE":
            return f"******{value[-4:]}" if len(value) >= 4 else "***"
        else:
            return value[:3] + "*" * max(0, len(value) - 3)
