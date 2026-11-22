from fastapi import APIRouter

from app.report import build_report

router = APIRouter()


@router.get("/health")
def health_check():
    return {"status": "ok"}

@router.get("/report")
def get_report():
    return {"report": build_report()}