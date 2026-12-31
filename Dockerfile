FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml requirements.txt ./
COPY datapulse ./datapulse
COPY dashboard ./dashboard
RUN pip install --no-cache-dir .
COPY scripts ./scripts
COPY docker ./docker
COPY alembic.ini ./
EXPOSE 8000 8501
