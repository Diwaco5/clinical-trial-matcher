import json
import os
import sys
import pytest

sys.path.insert(0, os.path.abspath("."))
from src.matcher import evaluate_patient_for_trial

with open("tests/golden_dataset.json", "r") as f:
    GOLDEN_CASES = json.load(f)

@pytest.mark.parametrize("case", GOLDEN_CASES, ids=[c["case_id"] for c in GOLDEN_CASES])
def test_clinical_trial_matching_eval(case):
    output = evaluate_patient_for_trial(
        patient_note=case["patient_note"],
        trial_criteria=case["trial_criteria"]
    )
    actual = output["result"].is_eligible
    expected = case["expected_eligible"]
    
    assert actual == expected, (
        f"Failed case '{case['case_id']}': expected {expected}, got {actual}. "
        f"Reasoning: {output['result'].clinical_reasoning}"
    )

from src.nlp_scrubber import deidentify_note

def test_scrubber_preserves_clinical_abbreviations():
    raw = "Patient Alice Smith (MRN: 101) has T2D, CKD, HbA1c 8.1%, and eGFR 80."
    cleaned = deidentify_note(raw)
    assert "Alice Smith" not in cleaned
    assert "101" not in cleaned
    assert "T2D" in cleaned
    assert "CKD" in cleaned
    assert "HbA1c" in cleaned
