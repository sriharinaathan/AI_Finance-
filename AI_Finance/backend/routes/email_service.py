import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# ⚠️ Update these with your Gmail
EMAIL_ADDRESS = "your_email@gmail.com"
EMAIL_PASSWORD = "your_app_password"

def send_result_email(to_email, name, risk_level, confidence, loan_amount):
    try:
        color_map = {
            "Low": "#28a745",
            "Medium": "#ffc107",
            "High": "#dc3545"
        }
        emoji_map = {
            "Low": "✅",
            "Medium": "⚠️",
            "High": "🚨"
        }
        color = color_map.get(risk_level, "#333")
        emoji = emoji_map.get(risk_level, "")

        html = f"""
        <html>
        <body style="font-family:Arial,sans-serif;background:#f4f4f4;padding:20px;">
        <div style="max-width:600px;margin:auto;background:white;
                    border-radius:10px;overflow:hidden;
                    box-shadow:0 2px 10px rgba(0,0,0,0.1);">

            <div style="background:#1e3a5f;padding:30px;text-align:center;">
                <h1 style="color:white;margin:0;">Loan Risk Assessment</h1>
                <p style="color:#a0c4e8;margin:5px 0;">AI Finance Analyzer</p>
            </div>

            <div style="padding:30px;">
                <p style="font-size:16px;">Dear <b>{name}</b>,</p>
                <p>Your loan application has been analyzed by our AI system.</p>

                <div style="background:{color};color:white;padding:20px;
                            border-radius:8px;text-align:center;margin:20px 0;">
                    <h2 style="margin:0;font-size:28px;">{emoji} {risk_level} RISK</h2>
                    <p style="margin:5px 0;">Confidence: {confidence:.1f}%</p>
                </div>

                <table style="width:100%;border-collapse:collapse;">
                    <tr style="background:#f8f9fa;">
                        <td style="padding:10px;border:1px solid #dee2e6;">
                            <b>Applicant Name</b>
                        </td>
                        <td style="padding:10px;border:1px solid #dee2e6;">{name}</td>
                    </tr>
                    <tr>
                        <td style="padding:10px;border:1px solid #dee2e6;">
                            <b>Loan Amount</b>
                        </td>
                        <td style="padding:10px;border:1px solid #dee2e6;">
                            ${loan_amount:,.2f}
                        </td>
                    </tr>
                    <tr style="background:#f8f9fa;">
                        <td style="padding:10px;border:1px solid #dee2e6;">
                            <b>Risk Level</b>
                        </td>
                        <td style="padding:10px;border:1px solid #dee2e6;">{risk_level}</td>
                    </tr>
                    <tr>
                        <td style="padding:10px;border:1px solid #dee2e6;">
                            <b>AI Confidence</b>
                        </td>
                        <td style="padding:10px;border:1px solid #dee2e6;">
                            {confidence:.1f}%
                        </td>
                    </tr>
                </table>

                <p style="margin-top:20px;color:#666;font-size:13px;">
                    ⚠️ This is an AI-generated assessment.
                    Final approval is subject to bank review.
                </p>
            </div>

            <div style="background:#f8f9fa;padding:15px;text-align:center;">
                <p style="color:#888;font-size:12px;margin:0;">
                    AI Finance & HR System | Powered by Machine Learning
                </p>
            </div>
        </div>
        </body>
        </html>
        """

        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"Loan Risk Result - {risk_level} Risk"
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = to_email
        msg.attach(MIMEText(html, "html"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.sendmail(EMAIL_ADDRESS, to_email, msg.as_string())

        print(f"✅ Email sent to {to_email}")
        return True

    except Exception as e:
        print(f"⚠️ Email error (skipping): {e}")
        return False
