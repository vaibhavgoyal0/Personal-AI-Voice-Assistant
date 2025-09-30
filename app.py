from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
import logging
import os
from dotenv import load_dotenv
import uuid
from datetime import datetime

# Load environment variables
load_dotenv()

# Import config
from config.config import Config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Store active sessions
active_sessions = {}

@app.route("/", methods=['GET'])
def home():
    """Serve the voice agent web interface"""
    return render_template('index.html')

@app.route("/health", methods=['GET'])
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy", 
        "message": "Vaibhav's WebRTC Voice AI Agent is running",
        "timestamp": datetime.now().isoformat(),
        "config_check": {
            "elevenlabs_configured": bool(Config.ELEVENLABS_API_KEY),
            "groq_configured": bool(Config.GROQ_API_KEY),
            "github_configured": bool(Config.GITHUB_USERNAME),
            "cv_configured": bool(Config.CV_FILE_PATH)
        }
    }

@app.route("/test-config", methods=['GET'])
def test_config():
    """Test configuration endpoint"""
    try:
        return {
            "elevenlabs_key": Config.ELEVENLABS_API_KEY[:10] + "..." if Config.ELEVENLABS_API_KEY else "Not configured",
            "groq_key": Config.GROQ_API_KEY[:10] + "..." if Config.GROQ_API_KEY else "Not configured",
            "github_username": Config.GITHUB_USERNAME if Config.GITHUB_USERNAME else "Not configured",
            "cv_path": Config.CV_FILE_PATH,
            "cv_exists": os.path.exists(Config.CV_FILE_PATH),
            "voice_id": Config.ELEVENLABS_VOICE_ID,
            "model": Config.GROQ_MODEL
        }
    except Exception as e:
        return {"error": str(e)}, 500

@app.route("/test-github", methods=['GET'])
def test_github():
    """Test GitHub service"""
    try:
        from services.github_service import GitHubService
        
        github_service = GitHubService()
        projects = github_service.get_latest_projects(limit=3)
        
        return {
            "status": "success" if not isinstance(projects, dict) or "error" not in projects else "error",
            "projects": projects
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500
    
@app.route("/reload-cv", methods=['POST'])
def reload_cv():
    """Reload CV data without restarting server"""
    try:
        from services.knowledge_service import KnowledgeService
        
        # Create new instance which will reload CV
        knowledge_service = KnowledgeService()
        cv_data = knowledge_service.get_cv_summary()
        
        return {
            "status": "success",
            "message": "CV reloaded successfully",
            "cv_summary": {
                "skills_count": len(cv_data.get('skills', [])),
                "projects_count": len(cv_data.get('projects', [])),
                "education_count": len(cv_data.get('education', []))
            }
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500
    
@app.route("/test-cv", methods=['GET'])
def test_cv():
    """Test knowledge/CV service"""
    try:
        from services.knowledge_service import KnowledgeService
        
        knowledge_service = KnowledgeService()
        cv_data = knowledge_service.get_cv_summary()
        
        return {
            "status": "success",
            "cv_data": cv_data
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500

@app.route("/test-groq", methods=['GET'])
def test_groq():
    """Test Groq AI service"""
    try:
        from services.ai_service import AIService
        from services.github_service import GitHubService
        from services.knowledge_service import KnowledgeService
        
        ai_service = AIService()
        github_service = GitHubService()
        knowledge_service = KnowledgeService()
        
        # Test queries
        test_query = request.args.get('query', 'What are your latest projects?')
        
        # Detect language
        language = ai_service.detect_language(test_query)
        
        # Classify intent
        intent = ai_service.classify_intent(test_query)
        
        # Generate response based on intent
        response = ai_service.process_query(test_query, language, github_service, knowledge_service)
        
        return {
            "query": test_query,
            "language_detected": language,
            "intent_detected": intent,
            "ai_response": response
        }
    except Exception as e:
        return {"error": str(e)}, 500
    
@app.route("/test-tts", methods=['GET'])
def test_tts():
    """Test Text-to-Speech service"""
    try:
        from services.tts_service import TTSService
        
        tts_service = TTSService()
        
        # Test text
        test_text = request.args.get('text', 'Hello! This is a test of the text to speech service.')
        language = request.args.get('lang', 'en')
        
        # Generate speech
        audio_url = tts_service.synthesize_speech(test_text, language, 'test')
        
        return {
            "status": "success",
            "text": test_text,
            "language": language,
            "audio_url": audio_url,
            "full_url": f"http://localhost:5000{audio_url}"
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500

@app.route("/test-stt", methods=['POST'])
def test_stt():
    """Test Speech-to-Text service"""
    try:
        from services.stt_service import STTService
        
        # Get uploaded audio file
        audio_file = request.files.get('audio')
        if not audio_file:
            return {"error": "No audio file provided"}, 400
        
        # Save temporarily
        temp_path = os.path.join(Config.AUDIO_TEMP_DIR, 'test_stt.wav')
        audio_file.save(temp_path)
        
        stt_service = STTService()
        
        # Transcribe
        language = request.form.get('language', 'en')
        transcription = stt_service.transcribe_audio(temp_path, language)
        
        # Cleanup
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        return {
            "status": "success",
            "transcription": transcription,
            "language": language
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500
    

@app.route("/start-session", methods=['POST'])
def start_session():
    """Start a new voice session"""
    try:
        session_id = str(uuid.uuid4())
        active_sessions[session_id] = {
            "created_at": datetime.now(),
            "language": "en",
            "conversation_history": []
        }
        
        logger.info(f"Started new session: {session_id}")
        return {
            "session_id": session_id,
            "message": "Session started successfully",
            "welcome_message": "Hello! I'm Vaibhav's AI assistant. You can ask me about his projects or professional background."
        }
    except Exception as e:
        logger.error(f"Error starting session: {str(e)}")
        return {"error": str(e)}, 500

@app.route("/process-audio", methods=['POST'])
def process_audio():
    """Process uploaded audio and return AI response"""
    try:
        from services.stt_service import STTService
        from services.tts_service import TTSService
        from services.ai_service import AIService
        from services.github_service import GitHubService
        from services.knowledge_service import KnowledgeService
        import time
        
        start_time = time.time()
        
        session_id = request.form.get('session_id')
        if not session_id or session_id not in active_sessions:
            return {"error": "Invalid session"}, 400
        
        # Get uploaded audio file
        audio_file = request.files.get('audio')
        if not audio_file:
            return {"error": "No audio file provided"}, 400
        
        # Save uploaded audio temporarily
        temp_filename = f"{session_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.wav"
        temp_path = os.path.join(Config.AUDIO_TEMP_DIR, temp_filename)
        audio_file.save(temp_path)
        
        logger.info(f"Processing audio for session {session_id}: {temp_path}")
        
        # Get language preference from session
        language = active_sessions[session_id].get('language', 'en')
        
        # Initialize services
        stt_service = STTService()
        tts_service = TTSService()
        ai_service = AIService()
        github_service = GitHubService()
        knowledge_service = KnowledgeService()
        
        # Step 1: Speech-to-Text
        logger.info("Step 1: Transcribing audio...")
        transcription = stt_service.transcribe_audio(temp_path, language)
        
        if not transcription or len(transcription.strip()) == 0:
            return {"error": "Could not transcribe audio. Please try again."}, 400
        
        logger.info(f"Transcription: {transcription}")
        
        # Step 2: Detect language from transcription
        detected_language = ai_service.detect_language(transcription)
        logger.info(f"Detected language: {detected_language}")
        
        # Step 3: Generate AI response
        logger.info("Step 2: Generating AI response...")
        ai_response = ai_service.process_query(
            transcription, 
            detected_language, 
            github_service, 
            knowledge_service
        )
        
        logger.info(f"AI Response: {ai_response}")
        
        # Step 4: Text-to-Speech
        logger.info("Step 3: Generating speech...")
        audio_url = tts_service.synthesize_speech(ai_response, detected_language, session_id)
        
        # Calculate processing time
        processing_time = f"{time.time() - start_time:.2f}s"
        
        # Prepare response
        response_data = {
            "session_id": session_id,
            "transcription": transcription,
            "ai_response": ai_response,
            "audio_url": audio_url,
            "language_detected": detected_language,
            "processing_time": processing_time
        }
        
        # Update session history
        active_sessions[session_id]["conversation_history"].append({
            "timestamp": datetime.now().isoformat(),
            "user_input": transcription,
            "ai_response": ai_response,
            "language": detected_language
        })
        
        # Clean up temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        logger.info(f"Processing complete in {processing_time}")
        
        return response_data
        
    except Exception as e:
        logger.error(f"Error processing audio: {str(e)}")
        return {"error": f"Processing failed: {str(e)}"}, 500

@app.route("/end-session", methods=['POST'])
def end_session():
    """End a voice session"""
    try:
        session_id = request.json.get('session_id')
        
        if session_id in active_sessions:
            del active_sessions[session_id]
            logger.info(f"Ended session: {session_id}")
            return {"message": "Session ended successfully"}
        
        return {"error": "Session not found"}, 404
    except Exception as e:
        return {"error": str(e)}, 500

if __name__ == '__main__':
    # Ensure directories exist
    os.makedirs('logs', exist_ok=True)
    os.makedirs(Config.AUDIO_TEMP_DIR, exist_ok=True)
    os.makedirs('templates', exist_ok=True)
    
    # Start Flask app
    port = int(os.environ.get('PORT', 5000))
    logger.info(f"Starting Vaibhav's WebRTC Voice AI Agent on port {port}")
    app.run(host='0.0.0.0', port=port, debug=True)