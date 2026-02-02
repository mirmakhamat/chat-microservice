FROM python:3.11-slim

WORKDIR /app

COPY chat-service/requirements.txt .
RUN pip install --user -r requirements.txt

COPY chat-service/ .

EXPOSE 50051

CMD ["python", "-m", "app.main"]
