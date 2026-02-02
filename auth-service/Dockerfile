FROM python:3.11-slim

WORKDIR /app

COPY auth-service/requirements.txt .
RUN pip install --user -r requirements.txt

COPY auth-service/ .

EXPOSE 50051

CMD ["python", "-m", "app.main"]
