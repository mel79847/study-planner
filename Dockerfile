FROM python:3.13-slim-bookworm

WORKDIR /app

ENV FLASK_APP=backend/app.py
ENV FLASK_RUN_HOST=0.0.0.0
ENV FLASK_RUN_PORT=5000

COPY backend/requirements.txt backend/requirements.txt
RUN pip install --upgrade pip && pip install -r backend/requirements.txt

COPY . .
EXPOSE 5000

CMD ["flask", "run"]
