import os
from flask import request, jsonify
from twilio.twiml.messaging_response import MessagingResponse
from twilio.rest import Client
from app import app
from app.aggregator import get_reply
from app.firebase_client import log_conversation
import logging

@app.route("/")
def index():
    return "<h1>Swasthya Sahayak</h1>"

@app.route("/health")
def health():
    """Health check endpoint for Cloud Run."""
    return {"status": "healthy", "message": "Swasthya Sahayak is running"}, 200

@app.route("/_ah/warmup")
def warmup():
    """App Engine warmup endpoint."""
    return {"status": "warmed", "message": "Warmup completed"}, 200

@app.route("/sms", methods=['POST'])
def sms_reply():
    """Receive and reply to incoming messages."""
    # Get the message the user sent our Twilio number
    body = request.values.get('Body', '').lower()
    session_id = request.values.get('From', '')

    # Log the incoming message
    logging.info(f"Received message from {session_id}: {body}")

    # Start our TwiML response
    resp = MessagingResponse()

    # Get the reply from the aggregator
    reply = get_reply(body)
    resp.message(reply)

    # Log the outgoing response
    logging.info(f"Sent message to {session_id}: {reply}")

    # Log the conversation to Firebase
    log_conversation(session_id, body, reply)

    return str(resp)

def send_notification(recipient, message):
    """
    Sends a notification to a user via Twilio.
    """
    account_sid = os.environ.get('TWILIO_ACCOUNT_SID')
    auth_token = os.environ.get('TWILIO_AUTH_TOKEN')
    twilio_number = os.environ.get('TWILIO_PHONE_NUMBER')

    if not all([account_sid, auth_token, twilio_number]):
        print("Twilio credentials are not fully configured.")
        return {"error": "Notification service is not configured."}, 500

    client = Client(account_sid, auth_token)

    try:
        message = client.messages.create(
            body=message,
            from_=twilio_number,
            to=recipient
        )
        print(f"Message sent to {recipient}: {message.sid}")
        return {"status": "success", "sid": message.sid}, 200
    except Exception as e:
        print(f"Error sending notification to {recipient}: {e}")
        return {"error": str(e)}, 500

@app.route('/send-notification', methods=['POST'])
def handle_notification_request():
    """
    Handles incoming HTTP POST requests to send notifications.
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid JSON"}), 400

    recipient = data.get('recipient')
    message = data.get('message')

    if not recipient or not message:
        return jsonify({"error": "Missing 'recipient' or 'message' in request body"}), 400

    result, status_code = send_notification(recipient, message)
    return jsonify(result), status_code
