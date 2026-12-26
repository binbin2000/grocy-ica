FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=10001:10001 bridge bridge
ENTRYPOINT ["python","-m","bridge.ha"]
