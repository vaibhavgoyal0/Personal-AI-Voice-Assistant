from groq import Groq
import logging
from config.config import Config
from config.prompts import Prompts

logger = logging.getLogger(__name__)

class AIService:
    def __init__(self):
        self.client = Groq(api_key=Config.GROQ_API_KEY)
        self.model = Config.GROQ_MODEL
        
    def detect_language(self, text):
        """Detect if text is English or Hindi"""
        try:
            prompt = Prompts.LANGUAGE_DETECTION_PROMPT.format(text=text)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=10
            )
            
            language = response.choices[0].message.content.strip().lower()
            
            # Validate response
            if language in ['en', 'hi']:
                logger.info(f"Detected language: {language}")
                return language
            else:
                logger.warning(f"Invalid language detection: {language}, defaulting to 'en'")
                return 'en'
                
        except Exception as e:
            logger.error(f"Error detecting language: {str(e)}")
            return 'en'  # Default to English
    
    def classify_intent(self, query):
        """Classify user intent (github, cv, or general)"""
        try:
            prompt = Prompts.INTENT_CLASSIFICATION_PROMPT.format(query=query)
            
            logger.info(f"Intent classification prompt: {prompt[:100]}...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=20
            )
            
            intent = response.choices[0].message.content.strip().lower()
            
            logger.info(f"Raw Groq response for intent: '{intent}'")
            
            # Extract just the intent word if there's extra text
            if 'github' in intent:
                intent = 'github'
            elif 'cv' in intent:
                intent = 'cv'
            else:
                intent = 'general'
            
            # Validate intent
            valid_intents = ['github', 'cv', 'general']
            if intent in valid_intents:
                logger.info(f"Classified intent: {intent}")
                return intent
            else:
                logger.warning(f"Invalid intent: {intent}, defaulting to 'general'")
                return 'general'
                
        except Exception as e:
            logger.error(f"Error classifying intent: {str(e)}")
            return 'general'
    
    def generate_github_response(self, query, language, projects_data):
        """Generate response about GitHub projects"""
        try:
            # Format projects data for the prompt
            if isinstance(projects_data, dict) and "error" in projects_data:
                formatted_data = "Error fetching GitHub data"
            elif not projects_data:
                formatted_data = "No projects available"
            else:
                formatted_data = ""
                for i, project in enumerate(projects_data[:3], 1):
                    formatted_data += f"{i}. {project['name']} - {project['description']} (Language: {project['language']}, Stars: {project['stars']})\n"
            
            prompt = Prompts.GITHUB_RESPONSE_PROMPT.format(
                query=query,
                language="Hindi" if language == "hi" else "English",
                projects_data=formatted_data
            )
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": Prompts.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=200
            )
            
            ai_response = response.choices[0].message.content.strip()
            logger.info(f"Generated GitHub response in {language}")
            return ai_response
            
        except Exception as e:
            logger.error(f"Error generating GitHub response: {str(e)}")
            return Prompts.ERROR_RESPONSE.get(language, Prompts.ERROR_RESPONSE['en'])
    
    def generate_cv_response(self, query, language, cv_data):
        """Generate response about CV/professional background"""
        try:
            # Format CV data for the prompt
            if isinstance(cv_data, dict) and "error" in cv_data:
                formatted_data = "Error fetching CV data"
            elif not cv_data:
                formatted_data = "No CV data available"
            else:
                # Format CV data in a clear, structured way
                formatted_data = f"""
Summary: {cv_data.get('summary', 'N/A')}

Skills: {', '.join(cv_data.get('skills', [])[:15])}

Experience:
{chr(10).join(cv_data.get('experience', ['No experience listed'])[:5])}

Education:
{chr(10).join(cv_data.get('education', ['No education listed'])[:3])}

Projects:
{chr(10).join(cv_data.get('projects', ['No projects listed'])[:3])}
"""
            
            logger.info(f"Formatted CV data length: {len(formatted_data)} chars")
            
            prompt = Prompts.CV_RESPONSE_PROMPT.format(
                query=query,
                language="Hindi" if language == "hi" else "English",
                cv_data=formatted_data
            )
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": Prompts.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=250
            )
            
            ai_response = response.choices[0].message.content.strip()
            logger.info(f"Generated CV response in {language}")
            return ai_response
            
        except Exception as e:
            logger.error(f"Error generating CV response: {str(e)}")
            return Prompts.ERROR_RESPONSE.get(language, Prompts.ERROR_RESPONSE['en'])
    
    def generate_general_response(self, query, language):
        """Generate response for general queries"""
        try:
            prompt = Prompts.GENERAL_RESPONSE_PROMPT.format(
                query=query,
                language="Hindi" if language == "hi" else "English"
            )
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": Prompts.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=150
            )
            
            ai_response = response.choices[0].message.content.strip()
            logger.info(f"Generated general response in {language}")
            return ai_response
            
        except Exception as e:
            logger.error(f"Error generating general response: {str(e)}")
            return Prompts.ERROR_RESPONSE.get(language, Prompts.ERROR_RESPONSE['en'])
    
    def process_query(self, transcription, language, github_service, knowledge_service):
        """Main processing pipeline: detect intent and generate appropriate response"""
        try:
            logger.info(f"Processing query: {transcription}")
            
            # Detect language if not provided
            if not language or language not in Config.SUPPORTED_LANGUAGES:
                language = self.detect_language(transcription)
            
            # Classify intent
            intent = self.classify_intent(transcription)
            
            # Generate response based on intent
            if intent == 'github':
                projects = github_service.get_latest_projects(limit=5)
                response = self.generate_github_response(transcription, language, projects)
                
            elif intent == 'cv':
                cv_data = knowledge_service.get_cv_summary()
                response = self.generate_cv_response(transcription, language, cv_data)
                
            else:  # general
                response = self.generate_general_response(transcription, language)
            
            logger.info(f"Successfully processed query with intent: {intent}")
            return response
            
        except Exception as e:
            logger.error(f"Error in process_query: {str(e)}")
            return Prompts.ERROR_RESPONSE.get(language, Prompts.ERROR_RESPONSE['en'])