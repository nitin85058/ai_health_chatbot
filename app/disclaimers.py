def add_medical_disclaimer(response_text):
    """
    Appends a standard medical disclaimer to a response if it contains medical information.
    """
    medical_keywords = ['symptom', 'hospital', 'medicine', 'doctor', 'health', 'disease']
    
    # A simple check to see if the response is likely medical in nature
    if any(keyword in response_text.lower() for keyword in medical_keywords):
        disclaimer = "\n\n*Disclaimer: This information is for educational purposes only and is not a substitute for professional medical advice. Always consult a healthcare provider for any health concerns.*"
        return response_text + disclaimer
    
    return response_text