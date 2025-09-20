import os
import googlemaps
from dotenv import load_dotenv
load_dotenv()
def find_hospitals(location):
    """
    Finds hospitals near a given location using the Google Maps API.
    """
    api_key = os.environ.get("GOOGLE_MAPS_API_KEY")
    gmaps = googlemaps.Client(key=api_key)

    try:
        # Geocode the location to get coordinates
        geocode_result = gmaps.geocode(location)
        if not geocode_result:
            return "Could not find the specified location."

        lat = geocode_result[0]['geometry']['location']['lat']
        lng = geocode_result[0]['geometry']['location']['lng']

        # Search for nearby hospitals
        places_result = gmaps.places_nearby(location=(lat, lng), keyword='hospital', radius=5000)

        if not places_result.get('results'):
            return "No hospitals found nearby."

        # Format the results
        response = "Here are some hospitals near you:\n"
        for place in places_result['results'][:3]: # Limit to 3 results
            name = place['name']
            address = place.get('vicinity', 'No address provided.')
            maps_url = f"https://www.google.com/maps/search/?api=1&query={name.replace(' ', '+')}&query_place_id={place['place_id']}"
            response += f"\n- {name}\n  Address: {address}\n  Map: {maps_url}\n"

        return response

    except Exception as e:
        print(f"Error calling Google Maps API: {e}")
        return "I'm sorry, I'm having trouble finding hospitals right now. Please try again later."