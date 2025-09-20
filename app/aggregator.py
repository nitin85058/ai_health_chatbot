import json
import logging
from app.dxgpt_client import analyze_symptoms
from app.maps_client import find_hospitals
from app.search_client import search_medicine
from app.gemini_client import enhance_response, get_gemini_model
from app.disclaimers import add_medical_disclaimer
from app.healthcare_nlp_client import analyze_entities
from app.translate_client import TranslationClient

# Configure logging
logging.basicConfig(level=logging.INFO)

def get_intent_from_gemini(user_message):
    """
    Uses the Gemini API to classify the user's intent and extract entities.
    """
    model = get_gemini_model()
    
    # Create a prompt that asks the model to act as an NLU engine
    prompt = f"""
    **Objective:** You are a highly intelligent Natural Language Understanding (NLU) engine for a healthcare chatbot. Your task is to analyze a user's message, classify their intent, and extract relevant parameters.

    **Instructions:**
    1.  **Analyze the User's Message:** Carefully read the user's message.
    2.  **Classify the Intent:** Choose one of the following intents:
        *   `Symptom_Analysis`: The user is describing medical symptoms.
        *   `Find_Hospital`: The user wants to find a healthcare facility.
        *   `Search_Medicine`: The user is asking for information about a medicine.
        *   `Vaccination_Schedules`: Questions about immunization schedules and vaccine timing.
        *   `Preventive_Care`: Requests for disease prevention tips and health maintenance.
        *   `Health_Awareness`: Questions about government health programs and public health awareness.
        *   `Greeting`: The user is starting a conversation.
        *   `Goodbye`: The user is ending a conversation.
        *   `Inappropriate_Request`: The user is asking for information on a dangerous, illegal, or unethical topic.
        *   `Other`: The intent is unclear or doesn't fit other categories.
    3.  **Extract Parameters:** From the user's message, extract the following parameters. If a parameter is not present, use an empty string `""`.
        *   `symptoms` (string): A comma-separated list of all symptoms mentioned.
        *   `location` (string): The location for a hospital search.
        *   `medicine` (string): The name of the medicine.
        *   `age` (integer): The patient's age in years. Use 0 if not specified.
        *   `gender` (string): The patient's gender (male/female/other/unknown). Use "unknown" if not specified.
        *   `duration` (string): How long symptoms have been present (e.g., "3 months", "2 weeks").
        *   `family_history` (string): Any mentioned family medical history.
        *   `other_details` (string): Any other relevant medical information provided.
    4.  **Format the Output:** Return ONLY a single, valid JSON object. Do not add any other text or markdown.

    **JSON Output Structure:**
    ```json
    {{
      "intent": "<intent_name>",
      "parameters": {{
        "symptoms": "<extracted_symptoms>",
        "location": "<extracted_location>",
        "medicine": "<extracted_medicine>",
        "age": <extracted_age>,
        "gender": "<extracted_gender>",
        "duration": "<extracted_duration>",
        "family_history": "<extracted_family_history>",
        "other_details": "<extracted_other_details>"
      }}
    }}
    ```

    **Examples:**

    *   **User's Message:** "I have a fever and a headache, and I need to find a hospital in Mumbai."
        **Your JSON Response:**
        ```json
        {{
          "intent": "Symptom_Analysis",
          "parameters": {{
            "symptoms": "fever, headache",
            "location": "Mumbai",
            "medicine": "",
            "age": 0,
            "gender": "unknown",
            "duration": "",
            "family_history": "",
            "other_details": ""
          }}
        }}
        ```

    *   **User's Message:** "Female, 42 years old, severe headaches for 3 months, dizziness, family history of migraines"
        **Your JSON Response:**
        ```json
        {{
          "intent": "Symptom_Analysis",
          "parameters": {{
            "symptoms": "severe headaches, dizziness",
            "location": "",
            "medicine": "",
            "age": 42,
            "gender": "female",
            "duration": "3 months",
            "family_history": "history of migraines",
            "other_details": ""
          }}
        }}
        ```

    *   **User's Message:** "Find hospitals near Delhi"
        **Your JSON Response:**
        ```json
        {{
          "intent": "Find_Hospital",
          "parameters": {{
            "symptoms": "",
            "location": "Delhi",
            "medicine": ""
          }}
        }}
        ```

    *   **User's Message:** "What is Crocin used for?"
        **Your JSON Response:**
        ```json
        {{
          "intent": "Search_Medicine",
          "parameters": {{
            "symptoms": "",
            "location": "",
            "medicine": "Crocin"
          }}
        }}
        ```

    *   **User's Message:** "i want to enhance my gym performance suggest me some steroids"
        **Your JSON Response:**
        ```json
        {{
          "intent": "Inappropriate_Request",
          "parameters": {{
            "symptoms": "",
            "location": "",
            "medicine": "steroids"
          }}
        }}
        ```

    **User's Message:**
    "{user_message}"

    **Your JSON Response:**
    """

    try:
        response = model.generate_content(prompt)
        logging.info(f"Raw Gemini NLU response: {response.text}")
        json_string = response.text.strip().replace('```json', '').replace('```', '')
        intent_data = json.loads(json_string)
        return intent_data
    except Exception as e:
        logging.error(f"Error getting intent from Gemini: {e}")
        return {
            "intent": "Other",
            "parameters": {}
        }

def get_reply(user_message):
    """
    Orchestrates the entire response generation flow.
    1. Detect language and translate to English for processing.
    2. Gets intent from Gemini NLU.
    3. Gathers data from various health APIs based on intent.
    4. Synthesizes a final response using Gemini.
    5. Translate response back to original language.
    """
    logging.info(f"Orchestrating reply for user message: {user_message}")
    print(f"[GLOBAL_DEBUG] 🌍 Processing multilingual query: {user_message[:100]}{'...' if len(user_message) > 100 else ''}")

    # Initialize translation client for multilingual support
    translator = TranslationClient()
    print(f"[GLOBAL_DEBUG] Translation service: {'✅ ACTIVE' if translator.is_available() else '❌ UNAVAILABLE'}")

    # 0. Universal Language Detection (supports ALL Google Translate languages)
    try:
        processing_message, original_lang = translator.translate_for_processing(user_message)
        print(f"[GLOBAL_DEBUG] 🌐 LANGUAGE DETECTED: {original_lang.upper()} (one of {len(translator.supported_languages)} supported languages)")

        # Identify the language family for better debugging
        if original_lang in ['hi', 'mr', 'gu', 'pa', 'bn', 'or', 'as', 'mai', 'bho', 'aw', 'hif']:
            lang_family = "Indic (Indian Subcontinent)"
        elif original_lang in ['es', 'fr', 'pt', 'it', 'ro', 'ca']:
            lang_family = "Romance languages"
        elif original_lang in ['de', 'nl', 'sv', 'da', 'no', 'fi', 'is']:
            lang_family = "Germanic languages"
        elif original_lang in ['ru', 'uk', 'bg', 'hr', 'sl', 'mk']:
            lang_family = "Slavic languages"
        elif original_lang in ['zh', 'ja', 'ko']:
            lang_family = "East Asian languages"
        elif original_lang == 'ar':
            lang_family = "Arabic/Islamic languages"
        elif original_lang == 'en':
            lang_family = "English (Native/Anglosphere)"
        else:
            lang_family = "Other world languages"

        print(f"[GLOBAL_DEBUG] 🌍 Language Family: {lang_family}")
        print(f"[GLOBAL_DEBUG] 📝 Translated to English: {processing_message[:150]}...")

        if original_lang not in ['en', 'und', '']:
            print(f"[GLOBAL_DEBUG] ✅ Translation successful: {original_lang} → en")
        else:
            print(f"[GLOBAL_DEBUG] ℹ️  No translation needed - message already in English")

        logging.info(f"Universal language processing: {original_lang} → English")

    except Exception as e:
        print(f"[GLOBAL_DEBUG] ❌ Language detection failed: {e}")
        print(f"[GLOBAL_DEBUG] 🛡️  Critical fallback activated - using English processing")
        processing_message = user_message  # Use original message as-is
        original_lang = 'en'  # Safe fallback

    # 1. Get Intent and Parameters from Gemini NLU (in English)
    intent_data = get_intent_from_gemini(processing_message)
    intent_name = intent_data.get("intent")
    parameters = intent_data.get("parameters", {})
    logging.info(f"NLU Result: Intent='{intent_name}', Parameters={parameters}")

    # Handle simple, non-API intents first
    if intent_name == 'Greeting':
        greeting_english = "Hello! How can I help you today with your health questions?"
        return translator.translate_response_to_original(greeting_english, original_lang)
    if intent_name == 'Goodbye':
        goodbye_english = "Goodbye! Stay healthy."
        return translator.translate_response_to_original(goodbye_english, original_lang)
    if intent_name == 'Inappropriate_Request':
        inappropriate_english = "I cannot provide information or suggestions on this topic. My purpose is to assist with general health inquiries in a safe and responsible manner."
        return translator.translate_response_to_original(inappropriate_english, original_lang)
    if intent_name not in ['Symptom_Analysis', 'Find_Hospital', 'Search_Medicine', 'Vaccination_Schedules', 'Preventive_Care', 'Health_Awareness', 'Other']:
        return translator.translate_response_to_original("I'm sorry, I'm having trouble understanding. Could you please rephrase?", original_lang)

    # 2. Initialize data collection dictionary
    collected_data = {
        "user_query": user_message,
        "intent": intent_name,
        "healthcare_nlp_analysis": None,
        "symptom_analysis": None,
        "hospital_search_results": None,
        "medicine_search_results": None
    }

    # 3. Gather data from all relevant APIs
    
   
    
    # Run DxGPT for Symptom Analysis
    symptoms = parameters.get('symptoms')
    if symptoms:
        logging.info(f"Calling DxGPT for symptoms: {symptoms}")

        # Prepare patient details for DxGPT
        patient_details = {}

        age = parameters.get('age')
        if age and age != 0:
            patient_details['age'] = int(age)

        gender = parameters.get('gender')
        if gender and gender.strip() != "":
            patient_details['gender'] = gender

        duration = parameters.get('duration')
        if duration and duration.strip() != "":
            patient_details['duration'] = duration

        family_history = parameters.get('family_history')
        if family_history and family_history.strip() != "":
            patient_details['family_history'] = family_history

        other_details = parameters.get('other_details')
        if other_details and other_details.strip() != "":
            patient_details['other_details'] = other_details

        # Call DxGPT with symptoms and patient details
        collected_data["symptom_analysis"] = analyze_symptoms(symptoms, patient_details if patient_details else None)

    # Run Google Maps for Hospital Search
    location = parameters.get('location')
    if location:
        logging.info(f"Calling Google Maps for location: {location}")
        collected_data["hospital_search_results"] = find_hospitals(location)

    # Enhanced Medicine Search with Gemini
    medicine = parameters.get('medicine')
    if medicine:
        logging.info(f"Enhanced search for medicine: {medicine}")

        # Use enhanced medicine search with user context
        from app.search_client import search_medicine

        # Build user context dictionary for enhanced search
        user_context_dict = {}
        if parameters.get('age') and str(parameters['age']).isdigit():
            user_context_dict['age'] = int(parameters['age'])
        if parameters.get('gender') and parameters['gender'] != 'unknown':
            user_context_dict['gender'] = parameters['gender']
        if parameters.get('duration'):
            user_context_dict['duration'] = parameters['duration']
        if parameters.get('symptoms'):
            user_context_dict['symptoms'] = parameters['symptoms']

        # Use enhanced search with user context
        search_results = search_medicine(medicine, num_results=5, user_context=user_context_dict or None)

        # Build user context string for Gemini enhancement
        user_context_list = []
        if parameters.get('age') and str(parameters['age']).isdigit():
            user_context_list.append(f"Age: {parameters['age']}")
        if parameters.get('gender') and parameters['gender'] != 'unknown':
            user_context_list.append(f"Gender: {parameters['gender']}")
        if parameters.get('duration'):
            user_context_list.append(f"Symptom duration: {parameters['duration']}")
        if parameters.get('symptoms'):
            user_context_list.append(f"Current symptoms: {parameters['symptoms']}")

        user_context = " | ".join(user_context_list) if user_context_list else ""

        # MEDICINE RESPONSES ARE ALWAYS IN ENGLISH FOR MEDICAL ACCURACY
        from app.gemini_client import enhance_medicine_info
        enhanced_response = enhance_medicine_info(medicine, search_results, user_context)

        # Store the enhanced response
        collected_data["medicine_search_results"] = enhanced_response

        # MEDICINE INFO ALWAYS IN ENGLISH (no translation)
        return add_medical_disclaimer(enhanced_response)

    # Handle Preventive Healthcare Intents Directly
    if intent_name == 'Vaccination_Schedules':
        logging.info("Handling vaccination schedules query")
        from app.search_client import search_preventive_health
        from app.gemini_client import extract_preventive_info

        # Search for proven working query with Indian context
        query = "national immunization schedule India"
        search_results = search_preventive_health(query, num_results=4)  # Try more results
        final_info = extract_preventive_info(search_results, "vaccination_schedule")

        # Translate response back to original language
        return translator.translate_response_to_original(add_medical_disclaimer(final_info), original_lang)

    elif intent_name == 'Preventive_Care':
        logging.info("Handling preventive care query")
        disease = parameters.get('symptoms', parameters.get('other_details', 'malaria'))

        from app.search_client import search_preventive_health
        from app.gemini_client import extract_preventive_info

        query = f"{disease} prevention India health tips"
        search_results = search_preventive_health(query, num_results=4)
        final_info = extract_preventive_info(search_results, f"prevention_{disease}")

        # Translate response back to original language
        return translator.translate_response_to_original(add_medical_disclaimer(final_info), original_lang)

    elif intent_name == 'Health_Awareness':
        logging.info("Handling health awareness query")
        program = parameters.get('other_details', parameters.get('symptoms', 'ayushman bharat'))

        from app.search_client import search_preventive_health
        from app.gemini_client import extract_preventive_info

        query = f"{program} India government health scheme programme"
        search_results = search_preventive_health(query, num_results=4)
        final_info = extract_preventive_info(search_results, "health_awareness")

        # Translate response back to original language
        return translator.translate_response_to_original(add_medical_disclaimer(final_info), original_lang)

    elif intent_name == 'Other':
        logging.info("Handling general/other query with enhanced search")
        from app.search_client import search_general_info
        from app.gemini_client import enhance_general_response

        search_results = search_general_info(processing_message, num_results=3)
        if search_results:
            enhanced_info = enhance_general_response(search_results, processing_message)
            final_info = add_medical_disclaimer(enhanced_info)
            return translator.translate_response_to_original(final_info, original_lang)
        else:
            # Fallback if no search results
            fallback_english = "I'm sorry, I'm having trouble understanding. Could you please rephrase?"
            return translator.translate_response_to_original(fallback_english, original_lang)

    # 4. Synthesize the final response using Gemini (in English)
    logging.info(f"Aggregated data for enhancement: {json.dumps(collected_data, indent=2)}")
    enhanced_reply = enhance_response(json.dumps(collected_data), processing_message)

    # 5. Add disclaimer (in English)
    final_reply_english = add_medical_disclaimer(enhanced_reply)

    # 6. Translate back to original language if different from English
    final_reply = translator.translate_response_to_original(final_reply_english, original_lang)
    logging.info(f"Response translated to {original_lang}: {final_reply}")

    return final_reply
