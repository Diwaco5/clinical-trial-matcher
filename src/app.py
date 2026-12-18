from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from src.matcher import evaluate_patient_for_trial, evaluate_batch_async
from src.audit_logger import log_inference_to_gcs

app = FastAPI(title="Clinical Trial Matcher API", version="1.2.0")

class MatchRequest(BaseModel):
    patient_note: str
    trial_criteria: str

class BatchMatchRequest(BaseModel):
    patient_notes: list[str]
    trial_criteria: str

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.post("/match")
def match_patient(request: MatchRequest):
    try:
        output = evaluate_patient_for_trial(
            patient_note=request.patient_note,
            trial_criteria=request.trial_criteria
        )
        response_data = {
            "scrubbed_note": output["scrubbed_note"],
            "match_result": output["result"].model_dump(),
            "telemetry": output["telemetry"]
        }
        audit_uri = log_inference_to_gcs({"endpoint": "/match", **response_data})
        return {**response_data, "audit_log_uri": audit_uri}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/match/batch")
async def match_patient_batch(request: BatchMatchRequest):
    try:
        results = await evaluate_batch_async(
            patient_notes=request.patient_notes,
            trial_criteria=request.trial_criteria
        )
        formatted_results = [
            {
                "scrubbed_note": r["scrubbed_note"],
                "match_result": r["result"].model_dump(),
                "telemetry": r["telemetry"]
            }
            for r in results
        ]
        response_data = {
            "total_processed": len(formatted_results),
            "results": formatted_results
        }
        audit_uri = log_inference_to_gcs({"endpoint": "/match/batch", **response_data})
        return {**response_data, "audit_log_uri": audit_uri}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
