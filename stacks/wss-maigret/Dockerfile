# Fallback-image — alleen gebruiken als soxoj/maigret niet pullt.
# Compose: image:+entrypoint: vervangen door `build: .`
FROM python:3.12-slim
RUN pip install --no-cache-dir maigret==0.6.7
# entrypoint komt uit docker-compose (run-loop.sh)
