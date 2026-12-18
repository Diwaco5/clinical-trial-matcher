from datetime import datetime, timedelta
import requests
from airflow import DAG
from airflow.operators.python import PythonOperator

CLOUD_RUN_URL = "https://run.app"

default_args = {
    "owner": "clinical-ai-engineering",
    "depends_on_past": False,
    "email_on_failure": True,
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}

def fetch_daily_clinical_inputs(**context):
    """Task 1: Fetch recruiting trial criteria and daily de-identified patient notes."""
    ct_url = "https://clinicaltrials.gov"
    params = {
        "query.cond": "Type 2 Diabetes",
        "filter.overallStatus": "RECRUITING",
        "pageSize": 1,
        "format": "json"
    }
    study = requests.get(ct_url, params=params, timeout=15).json()["studies"][0]["protocolSection"]
    criteria = study["eligibilityModule"]["eligibilityCriteria"]

    # Simulated daily EHR intake batch
    patient_notes = [
        "54yo female with Type 2 Diabetes. Recent labs: HbA1c 8.2%, eGFR 78 mL/min.",
        "68yo male with Type 2 Diabetes, HbA1c 9.2%, Stage 4 CKD with eGFR 22."
    ]
    context["ti"].xcom_push(key="batch_payload", value={
        "trial_criteria": criteria,
        "patient_notes": patient_notes
    })

def run_clinical_trial_matcher(**context):
    """Task 2: Send batch payload to the Cloud Run Clinical Trial Matcher API."""
    payload = context["ti"].xcom_pull(key="batch_payload", task_ids="fetch_daily_clinical_inputs")
    response = requests.post(CLOUD_RUN_URL, json=payload, timeout=60)
    response.raise_for_status()
    result = response.json()
    print(f"Batch complete: processed {result['total_processed']} patients | Audit URI: {result.get('audit_log_uri')}")

with DAG(
    dag_id="clinical_trial_matching_pipeline",
    default_args=default_args,
    description="Nightly clinical trial matching orchestration calling Cloud Run AI microservice",
    schedule="0 2 * * *",  # Runs daily at 2:00 AM UTC
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["healthcare-ai", "clinical-trials", "nlp", "llm"],
) as dag:

    fetch_task = PythonOperator(
        task_id="fetch_daily_clinical_inputs",
        python_callable=fetch_daily_clinical_inputs,
    )

    match_task = PythonOperator(
        task_id="run_clinical_trial_matcher",
        python_callable=run_clinical_trial_matcher,
    )

    fetch_task >> match_task
