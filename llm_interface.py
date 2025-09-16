import requests
import json
from typing import Dict, List, Optional
import time

class OllamaLLM:
    """Interface for Ollama LLM (Gemma 3:1B)"""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "gemma2:2b"):
        self.base_url = base_url
        self.model = model
        self.session = requests.Session()
        
    def is_available(self) -> bool:
        """Check if Ollama is running and model is available"""
        try:
            response = self.session.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get('models', [])
                return any(model['name'].startswith(self.model.split(':')[0]) for model in models)
            return False
        except:
            return False
    
    def generate_response(self, prompt: str, context: str = "", max_tokens: int = 500) -> str:
        """Generate response using Ollama"""
        if not self.is_available():
            return "I apologize, but the AI model is currently unavailable. Please ensure Ollama is running with the Gemma model."
        
        # Construct the full prompt
        full_prompt = self._construct_prompt(prompt, context)
        
        try:
            payload = {
                "model": self.model,
                "prompt": full_prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "max_tokens": max_tokens
                }
            }
            
            response = self.session.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('response', '').strip()
            else:
                return f"Error generating response: {response.status_code}"
                
        except requests.exceptions.Timeout:
            return "The request timed out. Please try again."
        except Exception as e:
            return f"Error communicating with AI model: {str(e)}"
    
    def _construct_prompt(self, query: str, context: str = "") -> str:
        """Construct a well-formatted prompt for the LLM"""
        system_prompt = """You are HydroSathi, an AI assistant for the INGRES (India Ground Water Resource Estimation System). You help users understand groundwater data, policies, and guidelines in India.

Guidelines:
- Provide clear, accurate, and helpful responses
- Use conversational language that's easy to understand
- Include relevant context and explanations
- For numerical data, always provide context (e.g., classification, comparisons)
- Be friendly and professional
- If you don't know something, say so clearly
- Respond in the same language as the user's query"""

        if context:
            prompt = f"""{system_prompt}

Context Information:
{context}

User Query: {query}

Response:"""
        else:
            prompt = f"""{system_prompt}

User Query: {query}

Response:"""
        
        return prompt
    
    def format_structured_response(self, query: str, data: Dict, language: str = "english") -> str:
        """Format structured data response using LLM"""
        # Create context from structured data
        context_parts = []
        
        if 'value' in data and data['value'] is not None:
            context_parts.append(f"Data Value: {data['value']}")
        
        if 'state' in data:
            context_parts.append(f"State: {data['state']}")
            
        if 'year' in data:
            context_parts.append(f"Year: {data['year']}")
            
        if 'metric' in data:
            context_parts.append(f"Metric: {data['metric']}")
            
        if 'classification' in data:
            context_parts.append(f"Classification: {data['classification']}")
            
        if 'comparison' in data and data['comparison']:
            context_parts.append("Historical Comparison:")
            for year, value in data['comparison'].items():
                context_parts.append(f"  {year}: {value}")
        
        context = "\n".join(context_parts)
        
        format_prompt = f"""Please format this groundwater data into a natural, conversational response. 
        
Original Query: {query}
Data: {context}

Please:
1. Present the information in a friendly, conversational way
2. Add context about what the numbers mean
3. Include the classification if available (Safe/Semi-Critical/Critical/Over-Exploited)
4. Mention trends if comparison data is available
5. Respond in {language}
6. Keep it concise but informative"""
        
        return self.generate_response(format_prompt)

class ResponseFormatter:
    """Formats responses for different types of queries"""
    
    def __init__(self, llm: OllamaLLM):
        self.llm = llm
    
    def format_structured_response(self, query: str, result: Dict, language: str = "english") -> str:
        """Format structured data response"""
        if not result or 'value' not in result:
            return "I couldn't find the specific data you requested. Please try rephrasing your query or check if the state name and year are correct."
        
        # Use LLM to format the response naturally
        return self.llm.format_structured_response(query, result, language)
    
    def format_unstructured_response(self, query: str, context: str, language: str = "english") -> str:
        """Format unstructured text response using RAG"""
        if not context.strip():
            return "I don't have specific information about that topic in my knowledge base. Could you please rephrase your question or ask about groundwater policies, guidelines, or general water management topics?"
        
        # Use LLM with retrieved context
        return self.llm.generate_response(query, context)
    
    def format_greeting(self, language: str = "english") -> str:
        """Generate a greeting message"""
        if language == "hindi":
            return """नमस्ते! 👋 मैं हाइड्रोसाथी हूं, INGRES (भारत भूजल संसाधन अनुमान प्रणाली) की आभासी सहायक।

मैं आपकी निम्नलिखित में सहायता कर सकती हूं:
🔹 भूजल डेटा और आंकड़े
🔹 राज्यवार भूजल की स्थिति
🔹 भूजल नीतियां और दिशानिर्देश
🔹 ऐतिहासिक रुझान और तुलना

आप मुझसे हिंदी या अंग्रेजी में प्रश्न पूछ सकते हैं!"""
        else:
            return """Hello! 👋 I'm HydroSathi, your INGRES (India Ground Water Resource Estimation System) Virtual Assistant.

I can help you with:
🔹 Groundwater data and statistics
🔹 State-wise groundwater status
🔹 Groundwater policies and guidelines
🔹 Historical trends and comparisons

You can ask me questions in English or Hindi. What would you like to know about India's groundwater resources?"""
    
    def format_error(self, error_msg: str, language: str = "english") -> str:
        """Format error messages"""
        if language == "hindi":
            return f"क्षमा करें, एक त्रुटि हुई है: {error_msg}\nकृपया अपना प्रश्न दोबारा पूछें।"
        else:
            return f"I apologize, but I encountered an error: {error_msg}\nPlease try rephrasing your question."
