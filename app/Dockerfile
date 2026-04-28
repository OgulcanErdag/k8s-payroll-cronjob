FROM python:3.12-slim   

LABEL maintainer="Ogi <ogulcan-erdag.com>"
LABEL description="Lohnabrechnung PDF Generator & Mailer"

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY send_lohnabrechnung.py .

# Non-root user (security best practice)
RUN useradd -m -u 1001 payroll && chown -R payroll:payroll /app
USER payroll

ENTRYPOINT ["python", "/app/send_lohnabrechnung.py"]