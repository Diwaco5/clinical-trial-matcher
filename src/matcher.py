import os
import time
import asyncio
import logging
from google import genai
from google.genai import types
from src.schemas import TrialMatchResult
from src.nlp_scrubber import deidentify_note

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("clinical_matcher")

def _build_prompt(safe_note: str, trial_criteria: str) -> str:
    return f"""
    You are a clinical research coordinator AI. Evaluate whether the patient is eligible for the clinical trial.
    Base your decision strictly on the provided clinical note. Do not assume unstated lab values.

    TRIAL CRITERIA:
    {trial_criteria}

    PATIENT NOTE:
    {safe_note}
    """

def evaluate_patient_for_trial(patient_note: str, trial_criteria: str) -> dict:
    """Synchronous single-patient evaluation."""
    client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
    start_time = time.time()
    safe_note = deidentify_note(patient_note)

    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=_build_prompt(safe_note, trial_criteria),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=TrialMatchResult,
            temperature=0.0,
        ),
    )

    latency_ms = round((time.time() - start_time) * 1000, 2)
    tokens_used = response.usage_metadata.total_token_count if response.usage_metadata else 0
    logger.info(f"Sync inference | latency_ms={latency_ms} | total_tokens={tokens_used}")

    return {
        "scrubbed_note": safe_note,
        "result": TrialMatchResult.model_validate_json(response.text),
        "telemetry": {"latency_ms": latency_ms, "total_tokens": tokens_used}
    }

async def evaluate_patient_async(
    client: genai.Client,
    patient_note: str,
    trial_criteria: str,
    semaphore: asyncio.Semaphore
) -> dict:
    """Async single-patient evaluation with rate-limit protection."""
    async with semaphore:
        start_time = time.time()
        safe_note = deidentify_note(patient_note)

        # Notice client.aio for non-blocking async calls
        response = await client.aio.models.generate_content(
            model="gemini-3.6-flash",
            contents=_build_prompt(safe_note, trial_criteria),
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=TrialMatchResult,
                temperature=0.0,
            ),
        )

        latency_ms = round((time.time() - start_time) * 1000, 2)
        tokens_used = response.usage_metadata.total_token_count if response.usage_metadata else 0
        logger.info(f"Async inference | latency_ms={latency_ms} | total_tokens={tokens_used}")

        return {
            "scrubbed_note": safe_note,
            "result": TrialMatchResult.model_validate_json(response.text),
            "telemetry": {"latency_ms": latency_ms, "total_tokens": tokens_used}
        }

async def evaluate_batch_async(
    patient_notes: list[str],
    trial_criteria: str,
    max_concurrent: int = 5
) -> list[dict]:
    """Screens a list of patients concurrently while capping active requests."""
    client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
    semaphore = asyncio.Semaphore(max_concurrent)

    tasks = [
        evaluate_patient_async(client, note, trial_criteria, semaphore)
        for note in patient_notes
    ]
    return await asyncio.gather(*tasks)
