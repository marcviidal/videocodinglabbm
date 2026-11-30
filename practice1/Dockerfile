# Base image with Python already installed
FROM python:3.12-slim

# Folder inside the container where the code will live
WORKDIR /app

# Copy dependencies first so Docker can cache the install step
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Now copy the rest of the code
COPY . .

# Document the port the API uses
EXPOSE 8000

# Command that starts the API (0.0.0.0 so it's reachable from outside the container)
CMD ["uvicorn", "practice1:app", "--host", "0.0.0.0", "--port", "8000"]