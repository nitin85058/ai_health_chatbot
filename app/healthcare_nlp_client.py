
import os
import logging
from googleapiclient.discovery import build

def analyze_entities(text_content):
    """
    Analyzes medical entities in a text string using the Healthcare NLP API via the generic Google API client.
    """
    location = "us-central1"  # The region for Healthcare NLP API
    parent = f"projects/{project_id}/locations/{location}"

    try:
        response = client.analyze_entities(
            parent=parent,
            document_content=text_content,
        )
        return response
    except Exception as e:
        print(f"Error calling Healthcare NLP API: {e}")
        return None