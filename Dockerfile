FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
COPY static static
COPY templates templates
USER 65532
CMD ["gunicorn","--bind","0.0.0.0:3000","--workers","2","--threads","4","app:app"]
