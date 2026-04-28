#!/usr/bin/env python3
"""Lohnabrechnung Sender — generates a PDF payslip and sends it via SMTP."""
import os
import smtplib
import sys
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors


def generate_pdf(output_path: Path, employee: str, month: str) -> None:
    doc = SimpleDocTemplate(str(output_path), pagesize=A4)
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"<b>Lohnabrechnung — {month}</b>", styles["Title"]),
        Spacer(1, 20),
        Paragraph(f"Mitarbeiter: <b>{employee}</b>", styles["Normal"]),
        Paragraph(f"Erstellt am: {datetime.now():%d.%m.%Y %H:%M}", styles["Normal"]),
        Spacer(1, 20),
    ]
    data = [
        ["Position", "Betrag (EUR)"],
        ["Bruttogehalt", "4.500,00"],
        ["Lohnsteuer", "-720,00"],
        ["Sozialabgaben", "-900,00"],
        ["Nettogehalt", "2.880,00"],
    ]
    table = Table(data, colWidths=[300, 150])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#ecf0f1")),
    ]))
    story.append(table)
    doc.build(story)
    print(f"[OK] PDF erstellt: {output_path}", flush=True)


def send_email(pdf_path: Path) -> None:
    smtp_host = os.environ["SMTP_HOST"]
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ["SMTP_USER"]
    smtp_password = os.environ["SMTP_PASSWORD"]
    recipient = os.environ["MAIL_RECIPIENT"]
    employee = os.environ.get("EMPLOYEE_NAME", "Max Mustermann")
    month = os.environ.get("PAYROLL_MONTH", datetime.now().strftime("%B %Y"))

    msg = EmailMessage()
    msg["Subject"] = f"Lohnabrechnung {month}"
    msg["From"] = smtp_user
    msg["To"] = recipient
    msg.set_content(
        f"Hallo {employee},\n\nanbei finden Sie Ihre Lohnabrechnung für {month}.\n\n"
        f"Mit freundlichen Grüßen\nIhre Personalabteilung\n\n"
        f"--- Automatisch generiert via Kubernetes CronJob ---"
    )
    with open(pdf_path, "rb") as f:
        msg.add_attachment(f.read(), maintype="application",
                           subtype="pdf", filename=pdf_path.name)

    print(f"[INFO] Connecting to {smtp_host}:{smtp_port}...", flush=True)
    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.starttls()
        server.login(smtp_user, smtp_password)
        server.send_message(msg)
    print(f"[OK] Mail sent to {recipient}", flush=True)


def main() -> int:
    try:
        employee = os.environ.get("EMPLOYEE_NAME", "Max Mustermann")
        month = os.environ.get("PAYROLL_MONTH", datetime.now().strftime("%B %Y"))
        output_dir = Path("/data")
        output_dir.mkdir(exist_ok=True)
        pdf_path = output_dir / f"lohnabrechnung_{datetime.now():%Y%m}.pdf"
        generate_pdf(pdf_path, employee, month)
        send_email(pdf_path)
        print("[DONE] Lohnabrechnung erfolgreich versendet.", flush=True)
        return 0
    except KeyError as e:
        print(f"[ERROR] Missing env var: {e}", file=sys.stderr, flush=True)
        return 1
    except Exception as e:
        print(f"[ERROR] {type(e).__name__}: {e}", file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())