import os
from googleapiclient.discovery import build
from dotenv import load_dotenv
load_dotenv()
def search_medicine(query, num_results=5, user_context=None):
    """
    Enhanced medicine information search using Google Custom Search API.
    Supports contextual search with reliability filtering.

    Args:
        query (str): The medicine name or search query
        num_results (int): Number of results to fetch (default: 5)
        user_context (dict): User medical context (age, gender, symptoms, etc.)

    Returns:
        list: List of search result dictionaries, or error dict
    """
    api_key = os.environ.get("GOOGLE_SEARCH_API_KEY")
    cse_id = os.environ.get("GOOGLE_CSE_ID")

    try:
        service = build("customsearch", "v1", developerKey=api_key)

        # Expand query based on user context for better medical suggestions
        enhanced_query = build_medicine_query(query, user_context)
        print(f"Enhanced medicine search query: {enhanced_query}")

        # Add dateRestrict to get recent medical information
        res = service.cse().list(
            q=enhanced_query,
            cx=cse_id,
            num=num_results,
            dateRestrict='y2'  # Limit to last 2 years for up-to-date info
        ).execute()

        results = []
        if 'items' in res:
            ranked_results = rank_medical_sources(res['items'])
            for item in ranked_results:
                result = {
                    'title': item.get('title', ''),
                    'snippet': item.get('snippet', ''),
                    'link': item.get('link', ''),
                    'display_link': item.get('displayLink', ''),
                    'formatted_url': item.get('formattedUrl', ''),
                    'pagemap': item.get('pagemap', {}),
                    'reliability_score': item.get('reliability_score', 0),
                    'source_type': item.get('source_type', 'general')
                }
                results.append(result)

        return results

    except Exception as e:
        print(f"Error calling Google Search API: {e}")
        return {"error": f"Could not search for medicine information: {str(e)}"}

# Backward compatibility function for existing aggregator
def search_medicine_legacy(query):
    """
    Legacy function for existing aggregator compatibility.
    Maintains original format while using enhanced search.
    """
    results = search_medicine(query, num_results=5)
    if isinstance(results, dict) and 'error' in results:
        return results['error']

    if not results:
        return f"I couldn't find any information about {query}."

    # Format first result in legacy format
    top_result = results[0]
    response = (
        f"Here's what I found about {query}:\n\n"
        f"**{top_result['title']}**\n"
        f"{top_result['snippet']}\n"
        f"Read more: {top_result['link']}\n\n"
        f"*Disclaimer: This information is for educational purposes only and is not a substitute for professional medical advice. Always consult a healthcare provider for any health concerns.*"
    )
    return response

def build_medicine_query(base_query, user_context=None):
    """
    Builds enhanced search query for medicine information with anti-ambiguity measures.

    Args:
        base_query (str): Medicine name
        user_context (dict): User context information

    Returns:
        str: Enhanced search query designed to avoid word ambiguity
    """
    # CRITICAL FIX: Be more specific to avoid 'sardines' vs 'Saridon' confusion
    # Add pharmaceutical/drug context explicitly
    query_parts = [f'"{base_query}" tablet medicine drug pharmaceutical medication']

    # Exclude common ambiguous terms (especially fish/other meanings)
    exclude_terms = ['fish', 'seafood', 'cooking', 'recipe', 'food', 'sardine']
    exclude_query = ' '.join(f'-{term}' for term in exclude_terms)
    query_parts.append(exclude_query)

    # Medical-specific search terms
    aspects = ['drug information', 'medicinal uses', 'side effects', 'dosage instructions']

    if user_context:
        # Age-specific medical context
        age = user_context.get('age')
        if age and isinstance(age, (int, str)):
            age_int = int(age) if isinstance(age, str) and age.isdigit() else age
            if isinstance(age_int, int):
                if age_int < 12:
                    aspects.append('pediatric child dosage')
                    query_parts.append('safe for children pediatric')
                elif age_int > 65:
                    aspects.append('geriatric elderly')
                    query_parts.append('safe for elderly seniors')
                else:
                    aspects.append('adult')

        # Gender-specific medical considerations
        gender = user_context.get('gender', '').lower()
        if gender in ['female', 'woman', 'f']:
            aspects.append('female women pregnancy')
        elif gender in ['male', 'man', 'm']:
            aspects.append('male men')

    # Build pharmaceutical-focused query
    aspects_query = ' OR '.join(f'"{aspect}"' for aspect in aspects)
    query_parts.append(f'({aspects_query})')

    # IMPROVED: Prioritize pharmacological/medical sources first
    medical_sources = [
        'site:drugs.com', 'site:rxlist.com', 'site:drugbank.ca',
        'site:dailymed.nlm.nih.gov', 'site:medlineplus.gov',
        'site:nih.gov/medlineplus/druginfo', 'site:cdsco.gov.in'
    ]

    enhanced_query = ' '.join(query_parts)
    source_bias = ' OR '.join(medical_sources[:3])  # Top medical pharma sources

    # FINAL QUERY: Pharmaceutical focus with medical source bias
    final_query = f'{enhanced_query} {source_bias}'

    print(f"[MEDICAL_SEARCH] Final query: {final_query}")
    return final_query

def rank_medical_sources(search_results, target_sources=None):
    """
    Ranks search results by medical source reliability.

    Args:
        search_results (list): Raw search results from Google
        target_sources (list): List of reliable medical domains

    Returns:
        list: Ranked and filtered search results
    """
    if target_sources is None:
        target_sources = [
            'nih.gov', 'fda.gov', 'cdc.gov', 'mayo.edu', 'webmd.com',
            'who.int', 'clevelandclinic.org', 'healthline.com',
            'emedicine.medscape.com', 'patient.info'
        ]

    for result in search_results:
        domain = result.get('displayLink', '').lower()
        score = 0
        source_type = 'general'

        # Score based on source reliability
        if 'nih.gov' in domain or 'fda.gov' in domain:
            score = 10
            source_type = 'government'
        elif 'mayo.edu' in domain or 'clevelandclinic.org' in domain:
            score = 9
            source_type = 'medical_institution'
        elif 'who.int' in domain or 'cdc.gov' in domain:
            score = 8
            source_type = 'international_organization'
        elif any(target_domain in domain for target_domain in ['medscape.com', 'webmd.com', 'healthline.com']):
            score = 7
            source_type = 'medical_portal'
        elif '.edu' in domain:
            score = 6
            source_type = 'educational'
        elif '.gov' in domain:
            score = 5
            source_type = 'government_general'
        else:
            score = 3
            source_type = 'general'

        # Title relevance scoring
        title = result.get('title', '').lower()
        relevance_keywords = ['medicine', 'drug', 'medication', 'treatment', 'prescription']
        if any(keyword in title for keyword in relevance_keywords):
            score += 2

        result['reliability_score'] = score
        result['source_type'] = source_type

    # Sort by reliability score (descending) and return results
    ranked_results = sorted(search_results, key=lambda x: x.get('reliability_score', 0), reverse=True)
    return ranked_results

def search_preventive_health(query, num_results=3):
    """
    Searches for preventive healthcare information from trusted government and health authority sources.
    Focuses on vaccination schedules, disease prevention, and health awareness content.

    Args:
        query (str): The preventive health search query (e.g., "vaccination schedule", "malaria prevention")
        num_results (int): Number of results to fetch (default: 3)

    Returns:
        list: List of search result dictionaries from health authorities
    """
    api_key = os.environ.get("GOOGLE_SEARCH_API_KEY")
    cse_id = os.environ.get("GOOGLE_CSE_ID")

    try:
        service = build("customsearch", "v1", developerKey=api_key)

        # Build query with trusted health sources
        enhanced_query = build_preventive_query(query)
        print(f"Preventive health search query: {enhanced_query}")

        # Search broadly for current health information, let ranking prioritize authoritative sources
        res = service.cse().list(
            q=enhanced_query,
            cx=cse_id,
            num=num_results,
            dateRestrict='y1'  # Last year for current health information
        ).execute()

        results = []
        if 'items' in res:
            # Rank results by health authority reliability
            ranked_results = rank_health_sources(res['items'])
            for item in ranked_results:
                result = {
                    'title': item.get('title', ''),
                    'snippet': item.get('snippet', ''),
                    'link': item.get('link', ''),
                    'display_link': item.get('displayLink', ''),
                    'formatted_url': item.get('formattedUrl', ''),
                    'reliability_score': item.get('reliability_score', 0),
                    'source_type': item.get('source_type', 'health_authority')
                }
                results.append(result)

        return results

    except Exception as e:
        print(f"Error calling Google Search API for preventive health: {e}")
        return {"error": f"Could not search for preventive health information: {str(e)}"}

def build_preventive_query(base_query):
    """
    Builds search query for preventive healthcare from broad authoritative sources.

    Args:
        base_query (str): Base preventive health query

    Returns:
        str: Base query with minimal enhancements for broad search
    """
    # For now, return the base query as-is to avoid overly complex queries
    # The query comes pre-optimized from the aggregator based on intent
    return base_query

def rank_health_sources(search_results):
    """
    Ranks search results by health authority credibility and relevance.

    Args:
        search_results (list): Raw Google search results

    Returns:
        list: Ranked results prioritizing government and international health sources
    """
    for result in search_results:
        domain = result.get('displayLink', '').lower()
        score = 0
        source_type = 'health_authority'

        # Scoring by source authority
        if 'mohfw.gov.in' in domain:
            score = 10
            source_type = 'indian_government'
        elif 'nhm.gov.in' in domain or 'nvbdcp.gov.in' in domain:
            score = 9
            source_type = 'indian_health_program'
        elif 'who.int' in domain:
            score = 9
            source_type = 'international_organization'
        elif 'unicef.org' in domain or 'icmr.nic.in' in domain:
            score = 8
            source_type = 'research_institution'
        elif 'cdc.gov' in domain:
            score = 7
            source_type = 'international_health'

        # Title relevance scoring
        title = result.get('title', '').lower()
        preventive_keywords = ['vaccination', 'immunization', 'prevention', 'control', 'guidelines', 'schedule', 'programme']
        if any(keyword in title for keyword in preventive_keywords):
            score += 2

        # Snippet relevance
        snippet = result.get('snippet', '').lower()
        if any(keyword in snippet for keyword in preventive_keywords):
            score += 1

        result['reliability_score'] = score
        result['source_type'] = source_type

    # Sort by reliability and relevance
    ranked_results = sorted(search_results, key=lambda x: x.get('reliability_score', 0), reverse=True)
    return ranked_results

def search_general_info(query, num_results=3):
    """
    Perform general Google search for "Other" intents to provide helpful information.

    Args:
        query (str): The general search query
        num_results (int): Number of results to fetch (default: 3)

    Returns:
        list: List of search result dictionaries with reliability ranking
    """
    api_key = os.environ.get("GOOGLE_SEARCH_API_KEY")
    cse_id = os.environ.get("GOOGLE_CSE_ID")

    try:
        service = build("customsearch", "v1", developerKey=api_key)

        # Enhanced query for better results
        enhanced_query = f'"{query}"'
        print(f"General search query: {enhanced_query}")

        # Search with recent content for current information
        res = service.cse().list(
            q=enhanced_query,
            cx=cse_id,
            num=num_results,
            dateRestrict='y1'  # Last year for current information
        ).execute()

        results = []
        if 'items' in res:
            # Use existing general ranking function with community focus
            ranked_results = rank_general_sources(res['items'])
            for item in ranked_results:
                result = {
                    'title': item.get('title', ''),
                    'snippet': item.get('snippet', ''),
                    'link': item.get('link', ''),
                    'display_link': item.get('displayLink', ''),
                    'reliability_score': item.get('reliability_score', 0),
                    'source_type': item.get('source_type', 'general')
                }
                results.append(result)

        return results

    except Exception as e:
        print(f"Error calling Google Search API for general query: {e}")
        return None

def rank_general_sources(search_results):
    """
    Rank general search results prioritizing reliable sources for community benefit.

    Args:
        search_results (list): Raw Google search results

    Returns:
        list: Ranked results prioritizing government and educational sources
    """
    for result in search_results:
        domain = result.get('displayLink', '').lower()
        score = 0
        source_type = 'general'

        # Scoring for community usefulness
        if 'gov.in' in domain:
            score = 10
            source_type = 'india_government'
        elif 'nic.in' in domain:
            score = 9
            source_type = 'india_government'
        elif 'edu' in domain:
            score = 7
            source_type = 'educational'
        elif 'org' in domain and any(trustworthy in domain for trustworthy in ['who.int', 'cdc.gov', 'unicef.org']):
            score = 8
            source_type = 'international_health'
        elif 'wikipedia.org' in domain:
            score = 5
            source_type = 'reference'
        elif 'org' in domain:
            score = 6
            source_type = 'organization'
        elif any(media in domain for media in ['hindustantimes.com', 'timesofindia.indiatimes.com', 'thehindu.com']):
            score = 3
            source_type = 'news'
        else:
            score = 2
            source_type = 'general'
            # Slightly boost if snippet mentions health/authoritative terms
            snippet = result.get('snippet', '').lower()
            if any(term in snippet for term in ['government', 'health', 'official', 'ministry']):
                score += 1

        result['reliability_score'] = score
        result['source_type'] = source_type

    # Sort by reliability score, but also keep original Google ranking as tiebreaker
    ranked_results = sorted(search_results, key=lambda x: (x.get('reliability_score', 0), x.get('rank', 0)), reverse=True)
    return ranked_results
