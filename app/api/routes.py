



import logging


from app.schemas import ComplaintRequest, HealthResponse, TriageResponse

from app.agent.orchestrator import process_complaint

from fastapi import APIRouter, Depends, HTTPException   # add Depends
from app.security import require_api_key                 # new import

router = APIRouter()

@router.post("/triage", response_model=TriageResponse, dependencies=[Depends(require_api_key)])

@router.get("/health", response_model=HealthResponse)
def health():

    return {
        "status": "AEGIS API Running"
    }


@router.post("/triage", response_model=TriageResponse)
def triage(request: ComplaintRequest):
    try:
        return process_complaint(
            complaint=request.complaint,
            transaction_id=request.transaction_id,
            customer_name=request.customer_name,
            metadata=request.metadata,
        )
    except Exception as error:
        logging.exception("Triage failed")
        raise HTTPException(
            status_code=502,
            detail=f"Triage failed ({type(error).__name__}). Please retry or review manually.",
        )