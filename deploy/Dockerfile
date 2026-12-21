# Proofwork neuron image — runs a persistent miner or validator on netuid 732.
FROM python:3.11-slim

RUN pip install --no-cache-dir "bittensor==11.3.12" "httpx>=0.27" "pydantic>=2.0"

WORKDIR /app
COPY pop/ /app/pop/
COPY neurons/ /app/neurons/
ENV PYTHONPATH=/app
# default command is overridden per service in docker-compose.yml
CMD ["python", "/app/neurons/miner_daemon.py"]
