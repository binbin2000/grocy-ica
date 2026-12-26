FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=ca if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi && pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001 /data
COPY --chown=10001:10001 bridge bridge
USER 10001
ENTRYPOINT ["python","-m","bridge"]
CMD ["summary"]
