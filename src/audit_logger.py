import os
import json
import uuid
import logging
from datetime import datetime, timezone
from google.cloud import storage

logger = logging.getLogger("clinical_audit")

def log_inference_to_gcs(payload: dict) -> str | None:
    """Writes a structured audit record to Google Cloud Storage if GCS_AUDIT_BUCKET is set."""
    bucket_name = os.environ.get("GCS_AUDIT_BUCKET")
    if not bucket_name:
        logger.debug("GCS_AUDIT_BUCKET not set; skipping cloud audit upload.")
        return None

    try:
        client = storage.Client()
        bucket = client.bucket(bucket_name)

        now = datetime.now(timezone.utc)
        blob_path = f"audit-logs/{now.strftime('%Y/%m/%d')}/{now.strftime('%H%M%S')}_{uuid.uuid4().hex[:8]}.json"
        
        audit_record = {
            "timestamp_utc": now.isoformat(),
            **payload
        }

        blob = bucket.blob(blob_path)
        blob.upload_from_string(
            data=json.dumps(audit_record, indent=2),
            content_type="application/json"
        )
        gcs_uri = f"gs://{bucket_name}/{blob_path}"
        logger.info(f"Audit log saved to {gcs_uri}")
        return gcs_uri
    except Exception as e:
        # Never crash clinical inference if audit logging experiences a transient network issue
        logger.error(f"Failed to write audit log to GCS: {e}")
        return None
