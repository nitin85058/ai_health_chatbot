import os
from dotenv import load_dotenv
load_dotenv()
import google.generativeai as genai

# Configure the API key and initialize the model once when the module is loaded
api_key = os.environ.get("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)
model = genai.GenerativeModel('gemini-1.5-pro-latest')

def get_gemini_model():
    """Returns the pre-initialized Gemini model."""
    return model

def enhance_response(aggregated_data_json, user_query):
    """
    Enhances an aggregated JSON object from multiple APIs into a single, user-friendly response.
    """
    if not api_key:
        logging.error("GEMINI_API_KEY is not set.")
        return "I am currently unable to process your request due to a configuration issue."

    try:
        prompt = f"""
        **Objective:** You are a highly advanced AI assistant for a healthcare chatbot. Your primary function is to synthesize information from multiple health-related APIs into a single, coherent, and helpful response for the user.

        **User's Original Query:** "{user_query}"

        **Aggregated Data (JSON):**
        You have been provided with the following data, collected from various specialized APIs:
        ```json
        {aggregated_data_json}
        ```

        **Your Task:**
        Carefully analyze the aggregated JSON data and the user's original query. Then, craft a comprehensive, conversational, and easy-to-understand response.

        **Response Guidelines:**
        1.  **Acknowledge the User's Query:** Start by acknowledging the main points of the user's request.
        2.  **Synthesize, Don't Just List:** Do not just dump the raw data. Weave the information together into a natural-sounding response.
        3.  **Prioritize Key Information:**
            *   If `symptom_analysis` is present, explain the potential conditions in simple, clear terms. This is often the most critical information.
            *   If `hospital_search_results` are present, list the top 2-3 hospitals. For each hospital, you **MUST** include its **Name**, **Address**, and the full **Google Maps URL**. Format it clearly.
            *   If `medicine_search_results` are present, summarize the information found about the medicine.
            *   Use the `healthcare_nlp_analysis` to add context if it's helpful (e.g., "I noticed you mentioned 'headache', which is a common symptom...").
        4.  **Handle Missing Data Gracefully:** If a piece of information is missing (e.g., `hospital_search_results` is null or contains an error message), state that you couldn't find that specific information. For example: "I was able to analyze your symptoms, but I couldn't find any hospitals in the specified location."
        5.  **Be Conversational:** Use a friendly and empathetic tone.
        6.  **Strict Character Limit:** The entire response **MUST** be under 1600 characters to comply with SMS standards. Be concise.
        7.  **No Disclaimers:** Do not add any medical disclaimers. They will be appended automatically later.

        **Example Scenario:**
        *   If the JSON contains both `symptom_analysis` and `hospital_search_results`, your response should combine them, like: "Based on the symptoms you described, here are a few possibilities... Also, I found a few hospitals nearby for you. Here are the details: [Hospital 1 Name, Address, Map Link]..."

        **Begin Your Enhanced Response:**
        """
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        logging.error(f"Error calling Gemini API for enhancement: {e}")
        return "I'm sorry, but I encountered an error while trying to put together a response for you. Please try rephrasing your request."

def enhance_medicine_info(medicine_name, search_results, user_context=""):
    """
    Uses Gemini to analyze search results and provide comprehensive medicine information.

    Args:
        medicine_name (str): The medicine being queried
        search_results (list): List of search result dictionaries
        user_context (str): Additional context from user (age, gender, etc.)

    Returns:
        str: Enhanced, user-friendly medicine information
    """
    import json

    if not api_key:
        return f"I couldn't access my analysis tools for {medicine_name}. Please try again later."

    if not search_results:
        return f"I couldn't find detailed information about {medicine_name}. Please try a different spelling or be more specific."

    # Calculate total snippets length for warning
    total_length = sum(len(result.get('snippet', '')) for result in search_results)
    if total_length > 5000:  # Gemini context limit consideration
        search_results = search_results[:3]  # Limit to top 3 results

    # Format search results for Gemini
    results_text = ""
    for i, result in enumerate(search_results, 1):
        results_text += f"\n{i}. {result['title']}\n"
        results_text += f"   {result['snippet']}\n"
        results_text += f"   Source: {result['display_link']}\n"

    prompt = f"""
    **MEDICAL INFORMATION ANALYST ROLE**

    Analyze these search results about the medicine **{medicine_name}** and provide a comprehensive, user-friendly response in SMS format.

    **SEARCH RESULTS:**
    {results_text}

    **ADDITIONAL CONTEXT:** {user_context}

    **ANALYSIS REQUIREMENTS:**
    - **Main Purpose/Uses**: What is this medicine primarily used for?
    - **Benefits**: Key benefits and advantages
    - **Side Effects**: Common and serious side effects
    - **Precautions**: Important warnings and contraindications
    - **Dosage**: General dosage information (if available)
    - **Interactions**: Known drug interactions (if mentioned)

    **RESPONSE GUIDELINES:**
    - Keep UNDER 1000 characters for SMS compatibility
    - Be conversational and easy to understand
    - Focus on evidence-based information
    - Prioritize safety and precautions
    - Include 1-2 source attributions
    - End with healthcare provider consultation advice
    - Use clear bullets for key points

    **FORMAT:**
    Use clear sentences with some bullets for important info.
    """

    try:
        model = get_gemini_model()
        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        logging.error(f"Error with Gemini enhancement: {e}")
        return f":warning: I found information about {medicine_name}, but had trouble analyzing it comprehensively. Please consult a healthcare provider for complete details."

def extract_preventive_info(search_results, query_type):
    """
    Uses Gemini to analyze preventive health search results and provide structured, user-friendly information.

    Args:
        search_results (list): List of search result dictionaries from health authorities
        query_type (str): Type of preventive query ('vaccination_schedule', 'prevention_{disease}', 'health_awareness')

    Returns:
        str: Structured preventive health information in SMS format
    """
    import json

    if not api_key:
        return "I couldn't access my analysis tools for this preventive health information. Please try again later."

    if not search_results:
        return f"I couldn't find official information about this preventive health topic. Please consult your local health department for current guidelines."

    # Limit results to manage context
    if len(search_results) > 4:
        search_results = search_results[:4]

    # Format search results for Gemini
    results_text = ""
    for i, result in enumerate(search_results, 1):
        results_text += f"\n{i}. {result['title']}\n"
        results_text += f"   {result['snippet']}\n"
        results_text += f"   Source: {result['display_link']}\n"
        results_text += f"   Authority: {result.get('source_type', 'health_authority')}\n"

    # Determine analysis type for specific prompts
    if 'vaccination' in query_type.lower():
        analysis_focus = "vaccination schedules and immunization guidelines"
        format_instruction = "• List vaccines by age groups with timing\n• Include number of doses required\n• Note any special considerations"
    elif 'prevention' in query_type.lower():
        analysis_focus = "disease prevention and control measures"
        format_instruction = "• List key prevention methods\n• Include community and personal measures\n• Note seasonal or regional considerations"
    else:
        analysis_focus = "health awareness and public health programs"
        format_instruction = "• Explain the health program or awareness topic\n• Include key benefits or objectives\n• Provide contact or additional resource information"

    prompt = f"""
    **PREVENTIVE HEALTH INFORMATION ANALYST ROLE**

    Analyze these search results from trusted health authorities about **{query_type}** and provide clear, actionable guidance in SMS format.

    **SEARCH RESULTS FROM HEALTH AUTHORITIES:**
    {results_text}

    **ANALYSIS FOCUS:** {analysis_focus}

    **RESPONSE REQUIREMENTS:**
    - Keep UNDER 1200 characters for SMS compatibility
    - Structure information clearly and accessibly
    - Use government-approved guidelines when available
    - {format_instruction}
    - Include source attribution (e.g., "per MoHFW guidelines")
    - End with consultation advice

    **RESPONSE GUIDELINES:**
    - Be conversational and encouraging
    - Use simple, rural-friendly language appropriate for India
    - Focus on actionable preventive measures
    - Include regional considerations where relevant (e.g., monsoon health)
    - Prioritize safety and evidence-based advice

    **FORMAT:**
    Provide direct, helpful information with bullets for key points. Start with a brief acknowledgment.
    """

    try:
        model = get_gemini_model()
        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        logging.error(f"Error with Gemini preventive info extraction: {e}")
        return ":warning: I found some information, but had trouble processing it reliably. Please visit the official health department website or consult a healthcare provider."

def enhance_general_response(search_results, user_query):
    """
    Enhance general search results into helpful responses for rural community context.

    Args:
        search_results (list): General search results from Google
        user_query (str): Original user query

    Returns:
        str: Enhanced, community-friendly response in SMS format
    """
    if not search_results or len(search_results) == 0:
        return "I'm sorry, I'm having trouble understanding. Could you please rephrase your healthcare question?"

    # Format search results for Gemini analysis
    results_text = ""
    for i, result in enumerate(search_results[:3], 1):
        results_text += f"\n{i}. {result['title']}\n   {result['snippet'][:150]}\n   Source: {result['display_link']} (Score: {result.get('reliability_score', 0)})\n"

    prompt = f"""
    GENERAL ASSISTANCE ANALYST FOR RURAL COMMUNITIES

    User query: "{user_query}"

    SEARCH RESULTS (ranked by reliability):
    {results_text}

    TASK: Provide a helpful, clear response (under 700 chars) that:
    - Uses ONLY reliable information from the top results
    - Focuses on community benefit for rural India context
    - Keeps a friendly, helpful tone
    - Directs users toward official government/health resources when relevant
    - If medical-related: advises consulting healthcare professionals
    - If general topic: provides actionable information where safe
    - Avoids promoting misinformation or unsafe practices
    - Acknowledges if query might be better answered by experts

    FORMAT: Natural, conversational SMS-style response. Be directly helpful.
    """

    try:
        model = get_gemini_model()
        response = model.generate_content(prompt)
        enhanced_text = response.text.strip()

        # Ensure response is properly formatted and not too long
        if len(enhanced_text) > 800:
            enhanced_text = enhanced_text[:790] + "..."

        return enhanced_text

    except Exception as e:
        logging.error(f"Error with Gemini general response enhancement: {e}")
        return "I'm sorry, I'm having trouble finding helpful information on that topic. Could you ask about healthcare or health programs?"
