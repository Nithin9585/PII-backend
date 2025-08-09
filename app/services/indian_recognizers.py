from presidio_analyzer import Pattern, PatternRecognizer

class AadhaarRecognizer(PatternRecognizer):
    """
    Recognizes Indian Aadhaar numbers in text.
    """

    PATTERNS = [
        Pattern(
            "Aadhaar (strong)",
            regex=r"\b[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}\b",
            score=0.9,
        ),
        Pattern(
            "Aadhaar (weak)",
            regex=r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b",
            score=0.5,
        ),
    ]
    CONTEXT = ["aadhaar", "adhar", "aadhaar card", "uid", "unique", "identification"]

    def __init__(self):
        super().__init__(
            supported_entity="AADHAAR",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
            supported_language="en",
        )


class PANRecognizer(PatternRecognizer):
    """
    Recognizes Indian PAN numbers in text.
    """

    PATTERNS = [
        Pattern(
            "PAN (strong)",
            regex=r"\b[A-Z]{5}\d{4}[A-Z]\b",
            score=0.9,
        ),
        Pattern(
            "PAN (weak)",
            regex=r"\b[A-Z]{5}\d{4}[A-Z]\b",
            score=0.5,
        ),
    ]
    CONTEXT = [
        "pan",
        "permanent account number",
        "tax",
        "income tax",
        "financial",
        "account",
    ]

    def __init__(self):
        super().__init__(
            supported_entity="PAN",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
            supported_language="en",
        )


class IndianPhoneRecognizer(PatternRecognizer):
    """
    Recognizes Indian phone numbers in text.
    """

    PATTERNS = [
        Pattern(
            "Phone (strong)",
            regex=r"\b(?:\+91[\s-]?)?[6-9]\d{9}\b",
            score=0.8,
        ),
        Pattern(
            "Phone (weak)",
            regex=r"\b\d{10}\b",
            score=0.5,
        ),
    ]
    CONTEXT = ["phone", "mobile", "contact", "number"]

    def __init__(self):
        super().__init__(
            supported_entity="PHONE",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
            supported_language="en",
        )
