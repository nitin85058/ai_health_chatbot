from flask import Flask
import os
from app.config import Config
from app.firebase_client import initialize_firebase
import google.cloud.logging

app = Flask(__name__)
app.config.from_object(Config)

# Set up Google Cloud Logging
if os.environ.get('GAE_ENV') == 'standard':
    client = google.cloud.logging.Client()
    client.get_default_handler()
    client.setup_logging()

# Initialize Firebase
initialize_firebase()

from app import routes
