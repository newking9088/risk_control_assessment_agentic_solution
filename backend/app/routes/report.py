"""
Step 7 – The summary and the PDF report.

GET  /api/v1/assessments/{id}/summary      – overall ratings, their reasons, and each risk
GET  /api/v1/assessments/{id}/report.pdf   – the same as a report to file or send
"""

import asyncio
import re

from fastapi import APIRouter, Request, Response

from app.config.settings import get_settings
from app.services.qa_engine import question_overview
from app.services.report_pdf import build_report
from app.services.summary import load_summary

router = APIRouter(prefix="/v1/assessments", tags=["report"])


@router.get("/{assessment_id}/summary")
async def get_summary(assessment_id: str, request: Request):
    _, summary = await load_summary(assessment_id, request.state.user["tenantId"])
    return summary


@router.get("/{assessment_id}/report.pdf")
async def get_report(assessment_id: str, request: Request):
    tenant_id = request.state.user["tenantId"]
    assessment, summary = await load_summary(assessment_id, tenant_id)
    questions = await question_overview(assessment, tenant_id)
    # Drawing takes a moment, and must not hold up other requests.
    pdf = await asyncio.to_thread(
        build_report, assessment, summary, questions, get_settings().demo_mode
    )
    name = re.sub(r"[^a-z0-9]+", "-", assessment["title"].lower()).strip("-") or "assessment"
    return Response(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{name[:60]}-report.pdf"'},
    )
