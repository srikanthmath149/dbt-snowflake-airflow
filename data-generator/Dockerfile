FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY fake_generator.py .

CMD ["python", "fake_generator.py", "--once"]
