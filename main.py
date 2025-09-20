# Import the Flask app - this creates the 'application' variable that Gunicorn uses
from app import app
application = app  # Gunicorn needs this variable name

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

if __name__ == "__main__":
    # Get port from environment variable (required for Cloud Run)
    port = int(os.environ.get("PORT", 8080))

    # In production (Cloud Run), debug should be False and use GAE_ENV check
    debug_mode = os.environ.get("GAE_ENV") != "standard" and os.environ.get("DEBUG", "False").lower() == "true"

    application.run(host="0.0.0.0", port=port, debug=debug_mode)
