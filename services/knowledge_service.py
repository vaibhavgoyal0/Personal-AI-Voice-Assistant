import logging
import os
from config.config import Config
import PyPDF2

logger = logging.getLogger(__name__)

class KnowledgeService:
    def __init__(self):
        self.cv_data = None
        self.load_cv_data()
    
    def load_cv_data(self):
        """Load and parse CV data from PDF or text file"""
        try:
            cv_path = Config.CV_FILE_PATH
            
            # Check if CV file exists
            if not os.path.exists(cv_path):
                raise FileNotFoundError(f"CV file not found at {cv_path}")
            
            if cv_path.endswith('.pdf'):
                self.cv_data = self.parse_pdf(cv_path)
            else:
                self.cv_data = self.load_text_file(cv_path)
                
            logger.info("CV data loaded successfully")
                
        except Exception as e:
            logger.error(f"Error loading CV data: {str(e)}")
            raise e
    
    def parse_pdf(self, pdf_path):
        """Parse PDF CV file"""
        try:
            text = ""
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text()
            
            if not text.strip():
                raise ValueError("PDF is empty or could not be read")
            
            return self.structure_cv_data(text)
            
        except Exception as e:
            logger.error(f"Error parsing PDF: {str(e)}")
            raise e
    
    def load_text_file(self, text_path):
        """Load text CV file"""
        try:
            with open(text_path, 'r', encoding='utf-8') as file:
                text = file.read()
            
            if not text.strip():
                raise ValueError("Text file is empty")
            
            return self.structure_cv_data(text)
            
        except Exception as e:
            logger.error(f"Error loading text file: {str(e)}")
            raise e
    
    def structure_cv_data(self, raw_text):
        """Structure raw CV text into organized data"""
        return {
            'raw_text': raw_text[:1000],  # First 1000 chars for quick reference
            'full_text': raw_text,  # Complete text for detailed queries
            'summary': self.extract_summary(raw_text),
            'skills': self.extract_skills(raw_text),
            'experience': self.extract_experience(raw_text),
            'education': self.extract_education(raw_text),
            'projects': self.extract_projects(raw_text)
        }
    
    def extract_summary(self, text):
        """Extract professional summary"""
        lines = text.split('\n')
        summary = []
        
        # Look for summary/objective section
        for i, line in enumerate(lines):
            line_lower = line.lower()
            if any(keyword in line_lower for keyword in ['summary', 'objective', 'about']):
                # Get next few lines after summary heading
                for j in range(i+1, min(i+5, len(lines))):
                    if len(lines[j].strip()) > 50:
                        summary.append(lines[j].strip())
                break
        
        # If no summary section found, take first meaningful paragraph
        if not summary:
            for line in lines[:15]:
                if len(line.strip()) > 50 and not line.strip().isupper():
                    summary.append(line.strip())
                    if len(summary) >= 2:
                        break
        
        return ' '.join(summary) if summary else text[:200]
    
    def extract_skills(self, text):
        """Extract skills from CV"""
        skills_keywords = [
            'python', 'javascript', 'java', 'c++', 'c#', 'react', 'angular', 'vue',
            'flask', 'django', 'fastapi', 'nodejs', 'express',
            'machine learning', 'deep learning', 'ai', 'nlp', 'computer vision',
            'sql', 'mysql', 'postgresql', 'mongodb', 'redis',
            'html', 'css', 'tailwind', 'bootstrap',
            'git', 'github', 'docker', 'kubernetes', 'aws', 'azure', 'gcp',
            'pandas', 'numpy', 'tensorflow', 'pytorch', 'scikit-learn',
            'rest api', 'graphql', 'microservices',
            'agile', 'scrum', 'ci/cd'
        ]
        
        text_lower = text.lower()
        found_skills = []
        
        for skill in skills_keywords:
            if skill in text_lower:
                found_skills.append(skill.title())
        
        # Remove duplicates and maintain order
        found_skills = list(dict.fromkeys(found_skills))
        
        return found_skills
    
    def extract_experience(self, text):
        """Extract work experience"""
        experience_lines = []
        lines = text.split('\n')
        
        in_experience_section = False
        
        for line in lines:
            line_lower = line.lower()
            
            # Check if we're in experience section
            if any(keyword in line_lower for keyword in ['experience', 'work history', 'employment']):
                in_experience_section = True
                continue
            
            # Stop at next major section
            if in_experience_section and any(keyword in line_lower for keyword in ['education', 'skills', 'projects', 'certifications']):
                break
            
            # Extract experience entries
            if in_experience_section or any(keyword in line_lower for keyword in ['intern', 'developer', 'engineer', 'analyst', 'months', 'years']):
                if len(line.strip()) > 20:
                    experience_lines.append(line.strip())
        
        return experience_lines[:10]  # Return up to 10 lines
    
    def extract_education(self, text):
        """Extract education details"""
        education_lines = []
        lines = text.split('\n')
        
        in_education_section = False
        
        for line in lines:
            line_lower = line.lower()
            
            # Check if we're in education section
            if any(keyword in line_lower for keyword in ['education', 'academic', 'qualification']):
                in_education_section = True
                continue
            
            # Stop at next major section
            if in_education_section and any(keyword in line_lower for keyword in ['experience', 'skills', 'projects', 'certifications']):
                break
            
            # Extract education entries
            if in_education_section or any(keyword in line_lower for keyword in ['university', 'college', 'bachelor', 'master', 'degree', 'b.tech', 'm.tech', 'bca', 'mca', 'b.sc', 'm.sc']):
                if len(line.strip()) > 10:
                    education_lines.append(line.strip())
        
        return education_lines[:5]
    
    def extract_projects(self, text):
        """Extract project details"""
        project_lines = []
        lines = text.split('\n')
        
        in_projects_section = False
        
        for line in lines:
            line_lower = line.lower()
            
            # Check if we're in projects section
            if 'project' in line_lower and len(line.strip()) < 30:
                in_projects_section = True
                continue
            
            # Stop at next major section
            if in_projects_section and any(keyword in line_lower for keyword in ['experience', 'education', 'skills', 'certifications']):
                break
            
            # Extract project entries
            if in_projects_section or any(keyword in line_lower for keyword in ['developed', 'built', 'created', 'implemented', 'designed']):
                if len(line.strip()) > 30:
                    project_lines.append(line.strip())
        
        return project_lines[:10]
    
    def get_cv_summary(self):
        """Get complete CV summary for AI processing"""
        if not self.cv_data:
            raise ValueError("CV data not loaded")
        
        return self.cv_data
    
    def search_cv(self, query):
        """Search CV data based on query"""
        if not self.cv_data:
            raise ValueError("CV data not loaded")
        
        query_lower = query.lower()
        results = {}
        
        # Search in different sections based on query
        if any(keyword in query_lower for keyword in ['skill', 'technology', 'tech', 'language', 'framework', 'tool']):
            results['skills'] = self.cv_data.get('skills', [])
        
        if any(keyword in query_lower for keyword in ['experience', 'work', 'job', 'role', 'position']):
            results['experience'] = self.cv_data.get('experience', [])
        
        if any(keyword in query_lower for keyword in ['education', 'degree', 'university', 'college', 'study', 'qualification']):
            results['education'] = self.cv_data.get('education', [])
        
        if any(keyword in query_lower for keyword in ['project', 'built', 'created', 'developed', 'portfolio']):
            results['projects'] = self.cv_data.get('projects', [])
        
        # If no specific section found, return summary and skills
        if not results:
            results = {
                'summary': self.cv_data.get('summary', ''),
                'skills': self.cv_data.get('skills', [])[:10]
            }
        
        return results