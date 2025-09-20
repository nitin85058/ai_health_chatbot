# Swasthya Sahayak - Healthcare AI Chatbot

A Flask-based healthcare chatbot application that provides SMS-based medical assistance through natural language processing and integrations with various AI and healthcare APIs.

## Features

- **Symptom Analysis**: Uses DxGPT AI to analyze medical symptoms and provide potential diagnoses
- **Hospital Search**: Finds nearby hospitals using Google Maps API
- **Medicine Information**: Searches and provides information about medicines using Google Search
- **SMS Interface**: Twilio integration for seamless SMS conversations
- **AI-Powered NLU**: Leverage Google's Gemini AI for intent classification and response generation
- **Conversation Logging**: Firebase integration for storing chat history
- **Medical Disclaimers**: Automatic inclusion of medical disclaimers in responses
- **Containerized Deployment**: Docker support for easy deployment

## Technology Stack

- **Backend**: Flask (Python web framework)
- **AI/ML**: Google Gemini 1.5 Pro, DxGPT medical AI
- **APIs**: Google Maps API, Google Custom Search API, Twilio SMS
- **Database**: Firebase Firestore
- **Deployment**: Google Cloud Run / App Engine
- **Containerization**: Docker
- **Version Control**: Git

## Prerequisites

- Python 3.8+
- Docker (for containerized deployment)
- Google Cloud Platform account with enabled APIs
- Twilio account
- Firebase project

## Installation

### Local Development

1. Clone the repository:
```bash
git clone <repository-url>
cd swasthya-sahayak-new
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create environment variables file (`.env`) with required API keys:
```env
SECRET_KEY=your-secret-key
TWILIO_ACCOUNT_SID=your-twilio-account-sid
TWILIO_AUTH_TOKEN=your-twilio-auth-token
TWILIO_PHONE_NUMBER=your-twilio-phone-number
DIALOGFLOW_PROJECT_ID=your-dialogflow-project-id
DXGPT_API_KEY=your-dxgpt-api-key
GOOGLE_MAPS_API_KEY=your-google-maps-api-key
GOOGLE_SEARCH_API_KEY=your-google-search-api-key
GOOGLE_CSE_ID=your-custom-search-engine-id
GEMINI_API_KEY=your-gemini-api-key
FIREBASE_DATABASE_URL=your-firebase-database-url
GAE_ENV=standard  # Set to 'standard' for Google App Engine
```

4. Run the application:
```bash
python main.py
```

The application will run on `http://0.0.0.0:8080` by default.

## API Endpoints

- `GET /`: Main index page
- `GET /health`: Health check endpoint
- `POST /warmup`: App Engine warmup endpoint
- `POST /sms`: SMS webhook for Twilio (handles incoming messages)
- `POST /send-notification`: Send notifications via Twilio

### SMS Interface

Send SMS messages to your configured Twilio number to interact with the chatbot. The bot can handle:
- Symptom descriptions
- Hospital search requests
- Medicine information queries

## Usage Examples

### SMS Commands
- "I have fever and headache" → Symptom analysis
- "Find hospitals in Mumbai" → Hospital search
- "What is Paracetamol used for?" → Medicine information
- "Hello" → Greeting response

### HTTP Requests
Send notifications programmatically:
```bash
curl -X POST http://localhost:8080/send-notification \
  -H "Content-Type: application/json" \
  -d '{"recipient": "+1234567890", "message": "Test message"}'
```

## Architecture Overview

### Core Components

1. **Flask Application** (`main.py`, `app/__init__.py`)
   - Main application entry point
   - Initializes Flask app, Google Cloud Logging, and Firebase

2. **Routes Module** (`app/routes.py`)
   - Defined HTTP endpoints
   - SMS handling and Twilio integration
   - Notification sending functionality

3. **Aggregator** (`app/aggregator.py`)
   - Orchestrates the chatbot workflow
   - Uses Gemini for NLU (Natural Language Understanding)
   - Routes to appropriate APIs based on intent

4. **Client Modules**
   - `gemini_client.py`: Gemini AI operations and response enhancement
   - `dxgpt_client.py`: Symptom analysis via DxGPT
   - `maps_client.py`: Hospital search using Google Maps
   - `search_client.py`: Medicine search using Google Search
   - `firebase_client.py`: Conversation logging to Firebase
   - `healthcare_nlp_client.py`: Medical entity extraction

5. **Configuration** (`app/config.py`)
   - Environment-based configuration
   - API keys and settings management

### Data Flow

1. User sends SMS → Twilio webhook → `/sms` route
2. Route processes message → Calls `aggregator.get_reply()`
3. Aggregator uses Gemini for intent classification
4. Based on intent, calls relevant APIs (DxGPT, Maps, Search)
5. Gemini synthesizes API results into conversational response
6. Medical disclaimer added
7. Response sent back via SMS → Conversation logged to Firebase

## Deployment

### Google Cloud Run

1. Build the Docker image:
```bash
docker build -t swasthya-sahayak .
```

2. Push to Google Container Registry:
```bash
gcloud run deploy swasthya-sahayak \
  --source . \
  --platform managed \
  --region your-region \
  --allow-unauthenticated \
  --set-env-vars GAE_ENV=standard
```

3. Configure environment variables in Cloud Run service.

### Google App Engine

1. Ensure app.yaml is configured for Python application
2. Deploy using gcloud:
```bash
gcloud app deploy
```

## Configuration

The application uses environment variables for configuration. Key variables include:

- `SECRET_KEY`: Flask secret key
- `TWILIO_*`: Twilio SMS configuration
- `GOOGLE_MAPS_API_KEY`: Google Maps API access
- `GOOGLE_SEARCH_API_KEY`: Google Search API access
- `GEMINI_API_KEY`: Google Gemini AI access
- `FIREBASE_DATABASE_URL`: Firebase database connection
- `DXGPT_API_KEY`: DxGPT medical AI access
- `PORT`: Application port (default: 8080)

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Testing

Run tests using:
```bash
python -m pytest test_app.py
```

## Security Considerations

- All API keys stored as environment variables
- Medical disclaimers included in all responses
- Input validation for SMS messages
- HTTPS only in production

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Disclaimer

This application is for informational purposes only and should not be used as a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of your physician or other qualified health provider with any questions you may have regarding a medical condition.

## Contact

For questions or support, please open an issue in the repository.
