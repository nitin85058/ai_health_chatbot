import firebase_admin
from firebase_admin import credentials, db
import os

def initialize_firebase():
    """
    Initializes the Firebase Admin SDK.
    """
    # Note: The GOOGLE_APPLICATION_CREDENTIALS environment variable must be set
    # to the path of your Firebase service account key file.
    cred = credentials.ApplicationDefault()
    
    firebase_admin.initialize_app(cred, {
        'databaseURL': os.environ.get('FIREBASE_DATABASE_URL')
    })

def log_conversation(session_id, user_message, bot_response):
    """
    Logs a user's message and the bot's response to the Firebase Realtime Database.
    """
    try:
        ref = db.reference(f'conversations/{session_id}')
        new_log_entry = ref.push()
        new_log_entry.set({
            'user_message': user_message,
            'bot_response': bot_response,
            'timestamp': {'.sv': 'timestamp'}  # Firebase server-side timestamp
        })
    except Exception as e:
        print(f"Error logging to Firebase: {e}")
