import os
try:
    from google.cloud import translate_v3 as translate
except ImportError:
    try:
        from google.cloud import translate
    except ImportError:
        print("Google Cloud Translate not available")
        translate = None

from dotenv import load_dotenv
load_dotenv()

class TranslationClient:
    """
    Universal translation client supporting all Google Translate languages.
    Supports multiple Google Cloud Translate versions.
    """
    def __init__(self):
        """Initialize Google Translate client."""
        try:
            if translate is None:
                raise ImportError("Translation libraries not available")

            # Try v3 API first (newer)
            try:
                if hasattr(translate, 'TranslationServiceClient'):
                    # V3 API
                    self.client = translate.TranslationServiceClient()
                    self.is_v3 = True
                    print("✅ Translation client initialized with V3 API")
                else:
                    raise ImportError("V3 API not available")
            except ImportError:
                # Fall back to V2 API
                if hasattr(translate, 'Client'):
                    self.client = translate.Client()
                    self.is_v3 = False
                    print("✅ Translation client initialized with V2 API")
                else:
                    raise ImportError("No translation client available")

            # Google Translate supports ALL major world languages
            self.supported_languages = [
                'en', 'hi', 'or', 'te', 'ta', 'bn', 'mr', 'gu', 'kn', 'pa', 'ur', 'ml',
                'es', 'fr', 'de', 'it', 'pt', 'ru', 'zh', 'ja', 'ko', 'ar', 'ms', 'th',
                'id', 'vi', 'tl', 'fa', 'tr', 'pl', 'uk', 'nl', 'sv', 'da', 'no', 'fi',
                'he', 'el', 'hu', 'cs', 'sk', 'bg', 'hr', 'sl', 'et', 'lv', 'lt', 'mt',
                'ga', 'cy', 'gd', 'is', 'fo', 'rm', 'sq', 'mk', 'sr', 'bs', 'sh', 'iw'
            ]

            self.processing_language = 'en'  # English for AI processing

        except Exception as e:
            print(f"⚠️ Translation client initialization failed: {e}")
            print("ℹ️ Translation features will be disabled - using English fallback")
            print("⤷ All responses will be in English until translation is fixed")
            # Fallback without translation
            self.client = None
            self.is_v3 = False

    def detect_language(self, text):
        """
        Detect the language of input text using Google Translate API.

        Args:
            text (str): Text to detect language for

        Returns:
            str: Language code (e.g., 'en', 'hi', 'or', 'te')
        """
        if not self.client or not text.strip():
            print("[DETECT_DEBUG] No client or empty text, defaulting to English")
            return self.processing_language  # Default to English

        try:
            if self.is_v3:
                # V3 API
                from google.cloud.translate_v3 import types
                from google.cloud.translate_v3.services.translation_service import TranslationServiceClient

                request = types.DetectLanguageRequest(
                    content=text,
                    parent=f"projects/{os.environ.get('GOOGLE_CLOUD_PROJECT', 'swasthya-sahayak-new-20250913')}/locations/global"
                )
                response = self.client.detect_language(request)
                detected_lang = response.languages[0].language_code if response.languages else 'en'

            else:
                # V2 API fallback
                try:
                    result = self.client.detect_language(text)
                    detected_lang = result.get('language', self.processing_language)
                except:
                    # If both fail, manually check for common patterns
                    detected_lang = self._manual_language_detection(text)

            # Validate we can work with this language
            if detected_lang in ['und', '', None] or len(detected_lang) > 3:
                print(f"[DETECT_DEBUG] Invalid/undetermined language detected: '{detected_lang}', using manual detection")
                detected_lang = self._manual_language_detection(text)

            print(f"[DETECT_DEBUG] Language detected: {detected_lang} for text: {text[:30]}...")
            return detected_lang.lower()

        except Exception as e:
            print(f"[DETECT_DEBUG] Language detection failed: {e}, using manual detection")
            return self._manual_language_detection(text)

    def _manual_language_detection(self, text):
        """
        Manual language detection with robust English detection.

        Args:
            text (str): Input text

        Returns:
            str: Detected language code
        """
        # CRITICAL FIX: Pure ASCII text = English
        # Check if all characters are within basic ASCII range (no fancy characters)
        if all(ord(c) < 128 for c in text):
            print("[LANGUAGE_DEBUG] Pure ASCII detected → English")
            return 'en'

        # Odia script detection (ଓଡ଼ିଆ Unicode range)
        if any(0x0B00 <= ord(c) <= 0x0B7F for c in text):
            print("[LANGUAGE_DEBUG] Odia script detected")
            return 'or'

        # Hindi script detection (देवनागरी)
        if any(0x0900 <= ord(c) <= 0x097F for c in text):
            # Distinguish between languages using Devanagari
            if 'हिंदी' in text or 'है' in text or text.count('ह') > 1:
                return 'hi'
            elif 'తెలుగు' in text or 'అంటే' in text:
                return 'te'
            elif 'ತಮಿಳ' in text or 'ஆம்' in text or any(0x0B80 <= ord(c) <= 0x0BFF for c in text):
                return 'ta'
            elif 'ਪੰਜਾਬੀ' in text or 'ਦੇ' in text or any(0x0A00 <= ord(c) <= 0x0A7F for c in text):
                return 'pa'
            else:
                return 'hi'  # Default to Hindi for Devanagari

        # Common European patterns (Spanish, French, German, etc.)
        if any(c in 'ñüçéàèùâêîôûëïöÿáíóú¿¡' for c in text.lower()):
            return 'es'  # Spanish

        # Default fallback - should be English for unrecognized scripts
        print(f"[LANGUAGE_DEBUG] Unrecognized script, defaulting to English: {text[:50]}...")
        return 'en'

    def translate_text(self, text, target_lang, source_lang=None):
        """
        Translate text between any supported languages.

        Args:
            text (str): Text to translate
            target_lang (str): Target language code
            source_lang (str): Source language code (optional, auto-detected if None)

        Returns:
            str: Translated text
        """
        if not self.client or not text.strip():
            return text

        if source_lang == target_lang:
            return text  # No translation needed

        try:
            if self.is_v3:
                # V3 API translation
                from google.cloud.translate_v3 import types

                request = types.TranslateTextRequest(
                    contents=[text],
                    target_language_code=target_lang,
                    parent=f"projects/{os.environ.get('GOOGLE_CLOUD_PROJECT', 'swasthya-sahayak-new-20250913')}/locations/global"
                )

                if source_lang and source_lang != 'auto':
                    request.source_language_code = source_lang

                response = self.client.translate_text(request)
                return response.translations[0].translated_text

            else:
                # V2 API translation
                result = self.client.translate(
                    text,
                    target_language=target_lang,
                    source_language=source_lang,
                    format_='text'
                )
                return result['translatedText']

        except Exception as e:
            print(f"[TRANSLATE_DEBUG] Translation failed with {e}, returning original text")
            return text  # Return original text on failure

    def translate_for_processing(self, text):
        """
        Detect language and translate to English for AI processing.

        Args:
            text (str): User input text

        Returns:
            tuple: (translated_text, original_language)
        """
        if not text.strip():
            return text, self.processing_language

        detected_lang = self.detect_language(text)

        if detected_lang in [self.processing_language, 'und', '']:
            return text, detected_lang  # Already in processing language or undetermined

        translated = self.translate_text(text, self.processing_language, detected_lang)
        return translated, detected_lang

    def translate_response_to_original(self, text, original_lang):
        """
        Translate English response back to user's original language.

        Args:
            text (str): English response text
            original_lang (str): Original user language code

        Returns:
            str: Response in original language
        """
        print(f"[TRANSLATE_DEBUG] translate_response_to_original called with lang: {original_lang}")

        if not text.strip():
            print("[TRANSLATE_DEBUG] Empty text, skipping translation")
            return text

        if original_lang in [self.processing_language, 'und', '', None]:
            print(f"[TRANSLATE_DEBUG] Language {original_lang} is processing language or empty, returning original")
            return text  # Already in target language or undetermined

        try:
            print(f"[TRANSLATE_DEBUG] Translating '{text[:50]}...' from {self.processing_language} to {original_lang}")
            result = self.translate_text(text, original_lang, self.processing_language)
            print(f"[TRANSLATE_DEBUG] Translation successful: {result[:100]}...")
            return result
        except Exception as e:
            print(f"[TRANSLATE_DEBUG] Translation failed: {e}, returning original text")
            return text

    def get_supported_languages(self):
        """
        Get list of supported language codes.

        Returns:
            list: List of language codes
        """
        if not self.client:
            return ['en']

        try:
            languages = self.client.get_languages()
            return [lang['language'] for lang in languages]
        except Exception as e:
            print(f"Failed to get supported languages: {e}")
            return ['en']

    def is_available(self):
        """
        Check if translation service is available.

        Returns:
            bool: True if translation client is working
        """
        return self.client is not None
