import requests
import logging
from datetime import datetime, timedelta
from config.config import Config

logger = logging.getLogger(__name__)

class GitHubService:
    def __init__(self):
        self.username = Config.GITHUB_USERNAME
        self.token = Config.GITHUB_TOKEN
        self.base_url = "https://api.github.com"
        
        # Setup headers
        self.headers = {
            'Accept': 'application/vnd.github.v3+json',
            'User-Agent': 'Vaibhav-Voice-Agent'
        }
        
        if self.token:
            self.headers['Authorization'] = f'token {self.token}'
    
    def get_latest_projects(self, limit=5):
        """Get latest repositories from GitHub"""
        try:
            if not self.username:
                logger.error("GitHub username not configured")
                return {"error": "GitHub username not configured"}
            
            url = f"{self.base_url}/users/{self.username}/repos"
            params = {
                'sort': 'updated',
                'direction': 'desc',
                'per_page': limit
            }
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            
            # Log response for debugging
            logger.info(f"GitHub API Response Status: {response.status_code}")
            
            if response.status_code == 401:
                logger.error("GitHub API 401 - Check if username is correct or try without token")
                # Retry without authentication token
                headers_no_auth = {
                    'Accept': 'application/vnd.github.v3+json',
                    'User-Agent': 'Vaibhav-Voice-Agent'
                }
                response = requests.get(url, headers=headers_no_auth, params=params, timeout=10)
            
            response.raise_for_status()
            
            repos = response.json()
            
            # Format repository data for AI consumption
            projects = []
            for repo in repos:
                project = {
                    'name': repo['name'],
                    'description': repo['description'] or 'No description available',
                    'language': repo['language'] or 'Not specified',
                    'stars': repo['stargazers_count'],
                    'forks': repo['forks_count'],
                    'updated_at': repo['updated_at'],
                    'created_at': repo['created_at'],
                    'topics': repo.get('topics', []),
                    'url': repo['html_url'],
                    'is_fork': repo['fork']
                }
                projects.append(project)
            
            logger.info(f"Retrieved {len(projects)} projects from GitHub")
            return projects
            
        except requests.exceptions.RequestException as e:
            logger.error(f"GitHub API error: {str(e)}")
            return {"error": f"Failed to fetch GitHub data: {str(e)}"}
        except Exception as e:
            logger.error(f"Unexpected error in GitHub service: {str(e)}")
            return {"error": f"GitHub service error: {str(e)}"}
    
    def get_project_details(self, repo_name):
        """Get detailed information about a specific repository"""
        try:
            url = f"{self.base_url}/repos/{self.username}/{repo_name}"
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            
            repo = response.json()
            
            # Get README if available
            readme_content = self.get_readme_content(repo_name)
            
            # Get recent commits
            recent_commits = self.get_recent_commits(repo_name, limit=3)
            
            project_details = {
                'name': repo['name'],
                'description': repo['description'] or 'No description available',
                'language': repo['language'] or 'Not specified',
                'languages_used': self.get_languages_used(repo_name),
                'stars': repo['stargazers_count'],
                'forks': repo['forks_count'],
                'created_at': repo['created_at'],
                'updated_at': repo['updated_at'],
                'topics': repo.get('topics', []),
                'readme_content': readme_content,
                'recent_commits': recent_commits,
                'url': repo['html_url'],
                'clone_url': repo['clone_url']
            }
            
            return project_details
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching project details: {str(e)}")
            return {"error": f"Failed to fetch project details: {str(e)}"}
    
    def get_readme_content(self, repo_name):
        """Get README content for a repository"""
        try:
            url = f"{self.base_url}/repos/{self.username}/{repo_name}/readme"
            response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                readme_data = response.json()
                # The content is base64 encoded
                import base64
                content = base64.b64decode(readme_data['content']).decode('utf-8')
                # Return first 500 characters for AI processing
                return content[:500] + "..." if len(content) > 500 else content
            
            return "No README available"
            
        except Exception as e:
            logger.error(f"Error fetching README: {str(e)}")
            return "README not accessible"
    
    def get_recent_commits(self, repo_name, limit=3):
        """Get recent commits for a repository"""
        try:
            url = f"{self.base_url}/repos/{self.username}/{repo_name}/commits"
            params = {'per_page': limit}
            
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            
            commits = response.json()
            
            formatted_commits = []
            for commit in commits:
                formatted_commits.append({
                    'message': commit['commit']['message'][:100],  # Truncate long messages
                    'date': commit['commit']['author']['date'],
                    'author': commit['commit']['author']['name']
                })
            
            return formatted_commits
            
        except Exception as e:
            logger.error(f"Error fetching commits: {str(e)}")
            return []
    
    def get_languages_used(self, repo_name):
        """Get programming languages used in a repository"""
        try:
            url = f"{self.base_url}/repos/{self.username}/{repo_name}/languages"
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            
            languages = response.json()
            
            # Convert to percentage
            total_bytes = sum(languages.values())
            if total_bytes > 0:
                language_percentages = {
                    lang: round((bytes_count / total_bytes) * 100, 1)
                    for lang, bytes_count in languages.items()
                }
                return language_percentages
            
            return {}
            
        except Exception as e:
            logger.error(f"Error fetching languages: {str(e)}")
            return {}
    
    def get_user_stats(self):
        """Get overall GitHub user statistics"""
        try:
            url = f"{self.base_url}/users/{self.username}"
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            
            user_data = response.json()
            
            stats = {
                'name': user_data.get('name') or self.username,
                'bio': user_data.get('bio') or 'No bio available',
                'public_repos': user_data['public_repos'],
                'followers': user_data['followers'],
                'following': user_data['following'],
                'created_at': user_data['created_at'],
                'location': user_data.get('location') or 'Not specified',
                'company': user_data.get('company') or 'Not specified',
                'blog': user_data.get('blog') or 'No blog specified'
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Error fetching user stats: {str(e)}")
            return {"error": f"Failed to fetch user stats: {str(e)}"}
    
    def search_repositories(self, query, limit=5):
        """Search for repositories by query"""
        try:
            url = f"{self.base_url}/search/repositories"
            params = {
                'q': f'user:{self.username} {query}',
                'sort': 'updated',
                'order': 'desc',
                'per_page': limit
            }
            
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            
            search_results = response.json()
            
            projects = []
            for repo in search_results.get('items', []):
                project = {
                    'name': repo['name'],
                    'description': repo['description'] or 'No description available',
                    'language': repo['language'] or 'Not specified',
                    'stars': repo['stargazers_count'],
                    'updated_at': repo['updated_at']
                }
                projects.append(project)
            
            return projects
            
        except Exception as e:
            logger.error(f"Error searching repositories: {str(e)}")
            return {"error": f"Search failed: {str(e)}"}
    
    def format_for_ai_response(self, projects_data, query_type="latest"):
        """Format GitHub data for AI consumption"""
        if isinstance(projects_data, dict) and "error" in projects_data:
            return f"Sorry, I couldn't fetch GitHub data: {projects_data['error']}"
        
        if not projects_data:
            return "No projects found."
        
        if query_type == "latest":
            formatted = f"Vaibhav's {len(projects_data)} most recent projects:\n\n"
            
            for i, project in enumerate(projects_data[:3], 1):  # Limit to top 3 for voice
                updated = datetime.fromisoformat(project['updated_at'].replace('Z', '+00:00'))
                days_ago = (datetime.now().replace(tzinfo=updated.tzinfo) - updated).days
                
                formatted += f"{i}. **{project['name']}** ({project['language']})\n"
                formatted += f"   {project['description']}\n"
                formatted += f"   Updated {days_ago} days ago, {project['stars']} stars\n\n"
            
            return formatted
        
        return str(projects_data)