import unittest
import os
from main import app

class BasicTestCase(unittest.TestCase):

    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def test_index(self):
        """Test that the index page returns a 200 status code."""
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)

    def test_sms_reply(self):
        """Test the /sms endpoint with a simple 'hello' message."""
        # Note: This test does not fully mock the backend services (Dialogflow, etc.)
        # but serves as a basic integration test for the Flask route.
        response = self.app.post('/sms', data=dict(
            Body='hello',
            From='+15551234567'
        ))
        self.assertEqual(response.status_code, 200)
        possible_responses = [
            'Hi! How are you doing?',
            'Hello! How can I help you?',
            'Good day! What can I do for you today?',
            'Greetings! How can I assist?'
        ]
        response_data = str(response.data)
        self.assertTrue(any(s in response_data for s in possible_responses))

if __name__ == '__main__':
    unittest.main()