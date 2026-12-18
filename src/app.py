from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from src.matcher import evaluate_patient_for_trial, evaluate_batch_async

app = FastAPI(title="Clinical Trial Matcher API", version="1.1.0")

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
        return {
            "scrubbed_note": output["scrubbed_note"],
            "match_result": output["result"].model_dump(),
            "telemetry": output["telemetry"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/match/batch")
async def match_patient_batch(request: BatchMatchRequest):
    try:
        results = await evaluate_batch_async(
            patient_notes=request.patient_notes,
            trial_criteria=request.trial_criteria
        )
        return {
            "total_processed": len(results),
            "results": [
                {
                    "scrubbed_note": r["scrubbed_note"],
                    "match_result": r["result"].model_dump(),
                    "telemetry": r["telemetry"]
                }
                for r in results
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
