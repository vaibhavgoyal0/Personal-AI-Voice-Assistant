import requests
import logging
from config.config import Config

logger = logging.getLogger(__name__)

class STTService:
    def __init__(self):
        self.api_key = Config.ELEVENLABS_API_KEY
        self.base_url = "https://api.elevenlabs.io/v1"
        
    def transcribe_audio(self, audio_file_path, language='en'):
        """
        Transcribe audio file to text using ElevenLabs Speech-to-Text
        
        Args:
            audio_file_path: Path to audio file
            language: Language code ('en' or 'hi')
        
        Returns:
            str: Transcribed text
        """
        try:
            url = f"{self.base_url}/speech-to-text"
            
            headers = {
                'xi-api-key': self.api_key
            }
            
            # Map language codes
            lang_map = {
                'en': 'en',
                'hi': 'hi'
            }
            
            # Open and send audio file
            with open(audio_file_path, 'rb') as audio_file:
                files = {
                    'file': audio_file
                }
                
                data = {
                    'model_id': 'scribe_v1',  # Changed to correct STT model
                    'language_code': lang_map.get(language, 'en')
                }
                
                logger.info(f"Sending audio file to ElevenLabs STT: {audio_file_path}")
                
                response = requests.post(
                    url,
                    headers=headers,
                    files=files,
                    data=data,
                    timeout=30
                )
                
                response.raise_for_status()
                result = response.json()
                
                transcription = result.get('text', '')
                logger.info(f"Transcription successful: {transcription[:100]}...")
                
                return transcription
                
        except requests.exceptions.RequestException as e:
            logger.error(f"ElevenLabs STT API error: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Speech-to-text failed: {str(e)}")
            
        except Exception as e:
            logger.error(f"Error in transcribe_audio: {str(e)}")
            raise Exception(f"Transcription error: {str(e)}")
    
    def transcribe_with_fallback(self, audio_file_path, detected_language='en'):
        """
        Transcribe audio with automatic language detection fallback
        
        Args:
            audio_file_path: Path to audio file
            detected_language: Initially detected language
            
        Returns:
            tuple: (transcription, detected_language)
        """
        try:
            # Try with detected language first
            transcription = self.transcribe_audio(audio_file_path, detected_language)
            
            if transcription and len(transcription.strip()) > 0:
                return transcription, detected_language
            
            # If empty, try other language
            other_lang = 'hi' if detected_language == 'en' else 'en'
            logger.info(f"Empty transcription, trying with {other_lang}")
            transcription = self.transcribe_audio(audio_file_path, other_lang)
            
            return transcription, other_lang
            
        except Exception as e:
            logger.error(f"Transcription with fallback failed: {str(e)}")
            raise e