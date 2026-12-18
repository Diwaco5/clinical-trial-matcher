from pydantic import BaseModel, Field

class TrialMatchResult(BaseModel):
    is_eligible: bool = Field(description="True only if patient meets ALL inclusion criteria and NO exclusion criteria.")
    confidence_score: float = Field(description="Confidence from 0.0 to 1.0")
    matched_criteria: list[str] = Field(description="List of trial requirements the patient satisfies.")
    missing_or_excluded: list[str] = Field(description="Reasons the patient fails or needs more lab tests.")
    clinical_reasoning: str = Field(description="Brief, objective summary citing exact facts from the note.")
