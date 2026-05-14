FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY data-samples ./data-samples
COPY src ./src

ENV PYTHONPATH=/app/src
CMD ["uvicorn", "regulated_document_agent.main:app", "--host", "0.0.0.0", "--port", "8000"]

