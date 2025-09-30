import requests
import logging
import os
from config.config import Config
from datetime import datetime

logger = logging.getLogger(__name__)

class TTSService:
    def __init__(self):
        self.api_key = Config.ELEVENLABS_API_KEY
        self.voice_id = Config.ELEVENLABS_VOICE_ID
        self.base_url = "https://api.elevenlabs.io/v1"
        
    def synthesize_speech(self, text, language='en', session_id=None):
        """
        Convert text to speech using ElevenLabs Text-to-Speech
        
        Args:
            text: Text to convert to speech
            language: Language code ('en' or 'hi')
            session_id: Session identifier for file naming
            
        Returns:
            str: Path to generated audio file
        """
        try:
            url = f"{self.base_url}/text-to-speech/{self.voice_id}"
            
            headers = {
                'xi-api-key': self.api_key,
                'Content-Type': 'application/json'
            }
            
            # Voice settings optimized for clarity
            data = {
                'text': text,
                'model_id': 'eleven_multilingual_v2',
                'voice_settings': {
                    'stability': 0.5,
                    'similarity_boost': 0.75,
                    'style': 0.0,
                    'use_speaker_boost': True
                }
            }
            
            logger.info(f"Generating speech for text: {text[:50]}... (language: {language})")
            
            response = requests.post(
                url,
                headers=headers,
                json=data,
                timeout=30
            )
            
            response.raise_for_status()
            
            # Save audio file
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"response_{session_id}_{timestamp}.mp3" if session_id else f"response_{timestamp}.mp3"
            audio_path = os.path.join(Config.STATIC_AUDIO_DIR, filename)
            
            # Ensure directory exists
            os.makedirs(Config.STATIC_AUDIO_DIR, exist_ok=True)
            
            with open(audio_path, 'wb') as audio_file:
                audio_file.write(response.content)
            
            logger.info(f"Speech synthesis successful: {audio_path}")
            
            # Return URL path for web access
            audio_url = f"/static/audio/{filename}"
            return audio_url
            
        except requests.exceptions.RequestException as e:
            logger.error(f"ElevenLabs TTS API error: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response content: {e.response.text}")
            raise Exception(f"Text-to-speech failed: {str(e)}")
            
        except Exception as e:
            logger.error(f"Error in synthesize_speech: {str(e)}")
            raise Exception(f"Speech synthesis error: {str(e)}")
    
    def get_available_voices(self):
        """Get list of available voices from ElevenLabs"""
        try:
            url = f"{self.base_url}/voices"
            
            headers = {
                'xi-api-key': self.api_key
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            voices = response.json().get('voices', [])
            
            # Format voice information
            voice_list = []
            for voice in voices:
                voice_list.append({
                    'voice_id': voice.get('voice_id'),
                    'name': voice.get('name'),
                    'language': voice.get('labels', {}).get('language', 'unknown'),
                    'gender': voice.get('labels', {}).get('gender', 'unknown')
                })
            
            return voice_list
            
        except Exception as e:
            logger.error(f"Error fetching voices: {str(e)}")
            return []
    
    def cleanup_old_audio(self, max_age_hours=24):
        """Clean up old audio files from static directory"""
        try:
            audio_dir = Config.STATIC_AUDIO_DIR
            if not os.path.exists(audio_dir):
                return
            
            current_time = datetime.now()
            deleted_count = 0
            
            for filename in os.listdir(audio_dir):
                if filename.startswith('response_'):
                    file_path = os.path.join(audio_dir, filename)
                    file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                    age_hours = (current_time - file_time).total_seconds() / 3600
                    
                    if age_hours > max_age_hours:
                        os.remove(file_path)
                        deleted_count += 1
            
            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} old audio files")
                
        except Exception as e:
            logger.error(f"Error cleaning up audio files: {str(e)}")