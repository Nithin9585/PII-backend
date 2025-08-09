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
            "Aadhaar (medium)",
            regex=r"\b(?![01]|0000|1111|2222|3333|4444|5555|6666|7777|8888|9999)\d{4}[\s-]?\d{4}[\s-]?\d{4}\b",
            score=0.7,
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
            "Phone (strong international)",
            regex=r"\+91[-\s]?[6-9]\d{9}\b",
            score=0.9,
        ),
        Pattern(
            "Phone (strong mobile)",
            regex=r"\b[6-9]\d{9}\b",
            score=0.8,
        ),
        Pattern(
            "Phone (landline with area code)",
            regex=r"\b0\d{2,4}[-\s]?\d{6,8}\b",
            score=0.7,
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
