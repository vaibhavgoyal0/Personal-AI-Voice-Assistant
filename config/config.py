import os
from decouple import config

class Config:
    # ElevenLabs Configuration
    ELEVENLABS_API_KEY = config('ELEVENLABS_API_KEY', default='')
    ELEVENLABS_VOICE_ID = config('ELEVENLABS_VOICE_ID', default='xoV6iGVuOGYHLWjXhVC7')
    
    # Groq Configuration
    GROQ_API_KEY = config('GROQ_API_KEY', default='')
    GROQ_MODEL = config('GROQ_MODEL', default='llama-3.3-70b-versatile')
    
    # GitHub Configuration
    GITHUB_USERNAME = config('GITHUB_USERNAME', default='')
    GITHUB_TOKEN = config('GITHUB_TOKEN', default=None)
    
    # Application Settings
    FLASK_ENV = config('FLASK_ENV', default='development')
    LOG_LEVEL = config('LOG_LEVEL', default='INFO')
    BASE_URL = config('BASE_URL', default='http://localhost:5000')
    
    # Audio Settings
    AUDIO_FORMAT = 'wav'
    SAMPLE_RATE = 16000
    MAX_RECORDING_LENGTH = 30  # seconds
    
    # Language Settings
    SUPPORTED_LANGUAGES = ['en', 'hi']
    DEFAULT_LANGUAGE = 'en'
    
    # File Paths
    CV_FILE_PATH = config('CV_FILE_PATH')
    AUDIO_TEMP_DIR = 'data/audio/temp'
    STATIC_AUDIO_DIR = 'static/audio'
    LOGS_DIR = 'logs'
    
    # WebRTC Settings
    MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB max upload
    ALLOWED_AUDIO_EXTENSIONS = {'wav', 'mp3', 'webm', 'ogg'}