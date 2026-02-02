import os
import json

# Try to import Gemini and OpenAI
try:
    import google.generativeai as genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

import time
import random

class LLMService:
    def __init__(self):
        self.provider = os.getenv("LLM_PROVIDER", "gemini").lower()
        self.cache = {} 
        self.model = None
        self.client = None
        
        print(f"LLM Service: Initializing with provider '{self.provider}'")

        if self.provider == "openai":
            if HAS_OPENAI:
                api_key = os.getenv("OPENAI_API_KEY")
                if api_key:
                    self.client = OpenAI(api_key=api_key)
                    self.model_name = "gpt-4o" # or gpt-3.5-turbo
                    print(f"LLM Service: OpenAI Configured with {self.model_name}")
                else:
                    print("Error: OPENAI_API_KEY not found.")
            else:
                 print("Error: 'openai' library not installed.")
        
        elif self.provider == "gemini":
            if HAS_GENAI:
                api_key = os.getenv("GOOGLE_API_KEY")
                if api_key:
                    try:
                        genai.configure(api_key=api_key)
                        # Dynamic Model Discovery with Strict Priority
                        # Priority: 1.5 Flash (Fast/High Quota) > 1.5 Pro (Balanced) > Pro (Legacy)
                        preferred_order = [
                            'gemini-1.5-flash',
                            'gemini-1.5-pro', 
                            'gemini-pro'
                        ]
                        
                        found_model = None
                        available_models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
                        
                        for p in preferred_order:
                            # Check for exact match or substring match in available models
                            match = next((m for m in available_models if p in m), None)
                            if match:
                                found_model = match
                                break
                        
                        # Fallback to the first available gemini model if preferences fail
                        if not found_model:
                             found_model = next((m for m in available_models if 'gemini' in m), 'models/gemini-pro')
                        
                        self.model = genai.GenerativeModel(found_model)
                        print(f"LLM Service: Gemini Configured with {found_model}")
                    except Exception as e:
                        print(f"Warning: Failed to configure Gemini: {e}")
                else:
                    print("Error: GOOGLE_API_KEY not found.")
            else:
                print("Error: 'google-generativeai' library not installed.")

    def generate_content(self, prompt):
        # Check cache (Simple exact match)
        if prompt in self.cache:
            return self.cache[prompt]

        result = "LLM_ERROR"
        
        # Infinite Retry Loop with Timeout (30 Minutes)
        start_time = time.time()
        MAX_DURATION = 1800 # 30 Minutes
        attempt = 0
        
        while True:
            # Check Total Timeout
            if (time.time() - start_time) > MAX_DURATION:
                return "Error: Request Timed Out (Quota Limit persisted > 5 mins)."

            try:
                if self.provider == "openai" and self.client:
                    response = self.client.chat.completions.create(
                        model=self.model_name,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.2
                    )
                    result = response.choices[0].message.content
                
                elif self.provider == "gemini" and self.model:
                    response = self.model.generate_content(prompt)
                    result = response.text
                
                else:
                    return "LLM_NOT_CONFIGURED"

                # If successful
                self.cache[prompt] = result
                return result

            except Exception as e:
                error_str = str(e)
                # Check for Rate Limit specific errors
                is_rate_limit = "429" in error_str or "quota" in error_str.lower()
                
                if is_rate_limit:
                    attempt += 1
                    # Progressive Wait: 15s -> 20s -> 30s -> Max 60s
                    # We guarantee at least 15s wait for 429
                    wait_time = min(60, 15 + (attempt * 5) + random.uniform(0, 3))
                    
                    time_left = MAX_DURATION - (time.time() - start_time)
                    print(f"LLM 429 Rate Limit. Waiting {wait_time:.1f}s... (Time remaining: {time_left:.0f}s)")
                    
                    time.sleep(wait_time)
                else:
                    # Non-Quota Error: Retry quickly a few times, then fail
                    if attempt > 3:
                        return f"Error: {error_str}"
                    attempt += 1
                    time.sleep(2)

    def is_configured(self):
        if self.provider == "openai": return self.client is not None
        if self.provider == "gemini": return self.model is not None
        return False
