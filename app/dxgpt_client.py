import os
import requests
import uuid
from dotenv import load_dotenv
load_dotenv()
def analyze_symptoms(symptoms, patient_details=None):
    """
    Sends symptoms and patient details to the DxGPT API and returns the analysis.

    Args:
        symptoms (str): Description of symptoms
        patient_details (dict, optional): Additional patient information containing:
            - age (int): Patient's age
            - gender (str): Patient's gender (male/female/other)
            - duration (str): How long symptoms have been present
            - family_history (str, optional): Family medical history
            - other_details (str, optional): Any other relevant medical information
    """
    api_key = os.environ.get("DXGPT_API_KEY")  # Use the provided API key
    api_url = "https://dxgpt-apim.azure-api.net/api/diagnose"

    headers = {
        "Ocp-Apim-Subscription-Key": api_key,
        "Content-Type": "application/json",
    }

    # Build the description from symptoms and patient details
    description = symptoms
    if patient_details:
        details_list = []
        if 'age' in patient_details:
            details_list.append(f"Age: {patient_details['age']}")
        if 'gender' in patient_details:
            details_list.append(f"Gender: {patient_details['gender']}")
        if 'duration' in patient_details:
            details_list.append(f"Duration: {patient_details['duration']}")
        if 'family_history' in patient_details:
            details_list.append(f"Family history: {patient_details['family_history']}")
        if 'other_details' in patient_details:
            details_list.append(f"Other details: {patient_details['other_details']}")
        
        if details_list:
            description += " " + " ".join(details_list)

    data = {
        "description": description,
        "myuuid": str(uuid.uuid4()),
        "language": "en",

        "timezone": "America/New_York",  # Update this to your correct timezone
        "model": "gpt4o",
        "response_format": "json"
    }

    try:
        response = requests.post(api_url, headers=headers, json=data)
        response.raise_for_status()  # Raise an exception for bad status codes
        return response.json()
    except requests.exceptions.HTTPError as http_err:
        return {"error": f"HTTP error occurred: {http_err}", "details": response.text}
    except requests.exceptions.ConnectionError as conn_err:
        return {"error": f"Connection error occurred: {conn_err}"}
    except requests.exceptions.Timeout as timeout_err:
        return {"error": f"Timeout error occurred: {timeout_err}"}
    except requests.exceptions.RequestException as err:
        return {"error": f"An error occurred: {err}"}


#