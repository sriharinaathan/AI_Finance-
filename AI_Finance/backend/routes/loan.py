from fastapi import APIRouter, HTTPException, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from jose import jwt, JWTError
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (SimpleDocTemplate, Paragraph,
                                 Spacer, Table, TableStyle, HRFlowable)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.enums import TA_CENTER
import joblib
import io
from datetime import datetime
from backend.database.db import get_connection
from backend.routes.email_service import send_result_email

router = APIRouter()

model = joblib.load("backend/models/loan_model.pkl")
encoder = joblib.load("backend/models/loan_encoder.pkl")

SECRET_KEY = "loan_app_secret_key_2024"
ALGORITHM = "HS256"

class LoanRequest(BaseModel):
    full_name: str
    email: str
    loan_amount: float
    monthly_income: float
    purpose: str

def get_current_user(authorization: str = None):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated!")
    token = authorization.split(" ")[1]
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token!")

@router.post("/predict")
def predict_loan(req: LoanRequest, authorization: str = Header(None)):
    user = get_current_user(authorization)
    full_text = f"{req.purpose} amount {req.loan_amount} income {req.monthly_income}"
    pred = model.predict([full_text])[0]
    proba = model.predict_proba([full_text])[0]
    risk_level = encoder.inverse_transform([pred])[0]
    confidence = round(float(max(proba)) * 100, 2)

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO loan_applications
        (user_id, full_name, email, loan_amount,
         monthly_income, purpose, risk_level, confidence)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user["sub"], req.full_name, req.email,
        req.loan_amount, req.monthly_income,
        req.purpose, risk_level, confidence
    ))
    app_id = cursor.lastrowid
    conn.commit()
    conn.close()

    send_result_email(
        req.email, req.full_name,
        risk_level, confidence, req.loan_amount
    )

    return {
        "id": app_id,
        "risk_level": risk_level,
        "confidence": confidence,
        "probabilities": {
            cls: round(float(prob) * 100, 2)
            for cls, prob in zip(encoder.classes_, proba)
        },
        "message": f"Result emailed to {req.email}"
    }

@router.get("/history")
def get_history(authorization: str = Header(None)):
    user = get_current_user(authorization)
    conn = get_connection()
    cursor = conn.cursor()
    apps = cursor.execute("""
        SELECT * FROM loan_applications
        WHERE user_id = ?
        ORDER BY applied_at DESC
    """, (user["sub"],)).fetchall()
    conn.close()
    return {"applications": [dict(app) for app in apps]}

@router.get("/download/{app_id}")
def download_pdf(app_id: int, authorization: str = Header(None)):
    user = get_current_user(authorization)
    conn = get_connection()
    cursor = conn.cursor()
    app = cursor.execute("""
        SELECT * FROM loan_applications
        WHERE id = ? AND user_id = ?
    """, (app_id, user["sub"])).fetchone()
    conn.close()

    if not app:
        raise HTTPException(status_code=404, detail="Application not found!")

    app = dict(app)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=20*mm, leftMargin=20*mm,
        topMargin=20*mm, bottomMargin=20*mm
    )
    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle(
        "T", parent=styles["Title"],
        fontSize=22, textColor=colors.HexColor("#1e3a5f"),
        alignment=TA_CENTER
    )
    story.append(Paragraph("Loan Risk Assessment Report", title_style))
    story.append(Spacer(1, 5*mm))
    story.append(HRFlowable(width="100%", thickness=2,
                             color=colors.HexColor("#1e3a5f")))
    story.append(Spacer(1, 5*mm))

    risk_colors = {"Low": "#28a745", "Medium": "#ffc107", "High": "#dc3545"}
    risk_color = colors.HexColor(risk_colors.get(app["risk_level"], "#333"))
    risk_style = ParagraphStyle(
        "R", parent=styles["Normal"],
        fontSize=18, textColor=colors.white,
        alignment=TA_CENTER, fontName="Helvetica-Bold"
    )
    risk_table = Table(
        [[Paragraph(
            f"{app['risk_level']} RISK — {app['confidence']}% Confidence",
            risk_style
        )]],
        colWidths=[170*mm]
    )
    risk_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), risk_color),
        ("PADDING", (0, 0), (-1, -1), 12),
    ]))
    story.append(risk_table)
    story.append(Spacer(1, 6*mm))

    data = [
        ["Application ID", str(app["id"])],
        ["Applicant Name", app["full_name"]],
        ["Email", app["email"]],
        ["Loan Amount", f"${app['loan_amount']:,.2f}"],
        ["Monthly Income", f"${app['monthly_income']:,.2f}"],
        ["Loan Purpose", app["purpose"]],
        ["Risk Level", app["risk_level"]],
        ["AI Confidence", f"{app['confidence']}%"],
        ["Applied At", app["applied_at"]],
    ]
    detail_table = Table(data, colWidths=[50*mm, 120*mm])
    detail_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1),
         [colors.HexColor("#f0f4f8"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(detail_table)
    story.append(Spacer(1, 6*mm))

    footer_style = ParagraphStyle(
        "F", parent=styles["Normal"],
        fontSize=9, textColor=colors.grey,
        alignment=TA_CENTER
    )
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    story.append(Spacer(1, 3*mm))
    story.append(Paragraph(
        f"Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')} "
        f"| AI Finance & HR System",
        footer_style
    ))

    doc.build(story)
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=loan_report_{app_id}.pdf"
        }
    ) 