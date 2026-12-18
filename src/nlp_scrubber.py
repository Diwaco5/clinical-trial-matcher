import re
import spacy

nlp = spacy.load("en_core_web_sm")

# Clinical terms/abbreviations that general NER models sometimes misclassify as PERSON
CLINICAL_ALLOWLIST = {
    "t2d", "t1d", "ckd", "egfr", "hba1c", "copd", "chf", "htn", "cad", "bph", "gerd"
}

def deidentify_note(text: str) -> str:
    """Scrubs Protected Health Information (PHI) while preserving clinical terms."""
    doc = nlp(text)
    scrubbed_text = text

    for ent in reversed(doc.ents):
        if ent.label_ == "PERSON":
            # Skip redaction if the detected entity is a known medical abbreviation
            if ent.text.strip().lower() in CLINICAL_ALLOWLIST:
                continue
            scrubbed_text = (
                scrubbed_text[:ent.start_char]
                + "[PATIENT_NAME]"
                + scrubbed_text[ent.end_char:]
            )

    scrubbed_text = re.sub(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", "[DATE]", scrubbed_text)
    scrubbed_text = re.sub(r"\bMRN[:\s]*\d+\b", "[MRN_REDACTED]", scrubbed_text, flags=re.IGNORECASE)
    scrubbed_text = re.sub(r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b", "[PHONE]", scrubbed_text)

    return scrubbed_text
