# Use an official Python runtime as a parent image
FROM python:3.10

# Set the working directory in the container
WORKDIR /app

# Copy the requirements file into the container
COPY requirements.txt .

# Install any needed packages specified in requirements.txt
# Install build-essential for packages that require compilation
RUN apt-get update && apt-get install -y build-essential pkg-config libffi-dev

RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Make port 8080 available to the world outside this container
EXPOSE 8080

# Define environment variable
ENV PORT 8080

# Run main.py when the container launches, increasing the timeout to 120 seconds
# Use 'application' variable which is the WSGI app Gunicorn expects
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--timeout", "120", "main:application"]
