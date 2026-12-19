# Container for the API (ECS Fargate). Build from the project root:
#   docker build -f deploy/Dockerfile -t aie-api .
# [snip:image]
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PORT=8080
WORKDIR /app

COPY deploy/requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

COPY src/aie ./aie
COPY data/eval ./data/eval
ENV PYTHONPATH=/app

# run as a normal user, not root
RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8080/health', timeout=2)"
CMD ["python", "-m", "aie.server"]
# [/snip]
