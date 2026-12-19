FROM python:3.12-slim
WORKDIR /app/webapp
COPY requirements.txt .
RUN --mount=type=secret,id=ca,target=/tmp/ca.pem if [ -f /tmp/ca.pem ]; then export PIP_CERT=/tmp/ca.pem; fi; pip install --no-cache-dir -r requirements.txt
COPY server.py identity.py ./
COPY static static
CMD ["python","server.py"]
