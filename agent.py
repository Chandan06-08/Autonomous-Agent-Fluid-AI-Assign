import os
import json
import time
import google.generativeai as genai
from groq import Groq
from typing import List, Dict, Any
from dotenv import load_dotenv

load_dotenv()

# Initialize Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
else:
    print("WARNING: GEMINI_API_KEY not found. Gemini will not be used.")

# Initialize Groq
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None
if not GROQ_API_KEY:
    print("WARNING: GROQ_API_KEY not found. Groq fallback will not be available.")

import re

def _clean_json_text(text: str) -> str:
    """Strip markdown code fences and extract JSON from LLM response."""
    text = text.strip()
    # Remove common markdown fences
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()
    # If text still doesn't start with { or [, try to extract JSON block with regex
    if text and text[0] not in ('{', '['):
        match = re.search(r'(\{.*\}|\[.*\])', text, re.DOTALL)
        if match:
            text = match.group(1)
    return text.strip()

def _call_groq(prompt: str, json_response: bool) -> str:
    """Primary LLM: call Groq API using llama-3.3-70b-versatile."""
    print("Calling Groq (primary)...")
    messages = [{"role": "user", "content": prompt}]
    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        temperature=0.7,
    )
    text = response.choices[0].message.content
    if json_response:
        text = _clean_json_text(text)
    return text

def call_llm(prompt: str, json_response: bool = False) -> str:
    """Call Groq first (generous quota). Auto-fallback to Gemini, then mock."""
    if json_response:
        prompt += "\n\nIMPORTANT: Return ONLY valid JSON. Do not use markdown code blocks like ```json."

    # --- Try Groq FIRST (primary - generous free tier) ---
    if groq_client:
        try:
            return _call_groq(prompt, json_response)
        except Exception as e:
            print(f"Groq error: {e}. Falling back to Gemini...")

    # --- Try Gemini as fallback ---
    if GEMINI_API_KEY:
        try:
            print("Calling Gemini (fallback)...")
            model = genai.GenerativeModel('gemini-2.5-flash')
            response = model.generate_content(prompt)
            text = response.text
            if json_response:
                text = _clean_json_text(text)
            return text
        except Exception as e:
            print(f"Gemini error: {e}")

    # --- Final fallback: mock mode ---
    print("Both Groq and Gemini unavailable. Using mock response.")
    return _mock_llm_response(prompt, json_response)

def _mock_llm_response(prompt: str, json_response: bool) -> str:
    """Mock LLM response for testing without API keys"""
    if json_response:
        prompt_lower = prompt.lower()
        if ("json list" in prompt_lower or "step-by-step" in prompt_lower) and "sections" not in prompt_lower:
            return json.dumps([
                "Analyze the request requirements",
                "Gather necessary data",
                "Draft the document structure"
            ])
        else:
            return json.dumps({
                "title": "Mock Generated Document",
                "sections": [
                    {
                        "heading": "Introduction",
                        "paragraphs": ["This is a mock paragraph since no API key was provided."]
                    }
                ]
            })
    return "This is a mock response from the agent step execution."


class AutonomousAgent:
    def __init__(self):
        # We implement Multi-step planning as our Real Engineering Improvement
        pass
        
    def generate_plan(self, request: str) -> List[str]:
        """Step 1: Generate an execution plan based on the request."""
        prompt = f"""
        You are an autonomous AI agent. Given the user's request, create a step-by-step execution plan to fulfill it.
        The final goal is to gather enough information to generate a structured Microsoft Word document.
        
        User Request: {request}
        
        Return the plan as a JSON list of strings, where each string is a task.
        Example: ["Analyze target audience", "Research key points", "Draft outline"]
        """
        response_text = call_llm(prompt, json_response=True)
        try:
            plan = json.loads(response_text)
            if not isinstance(plan, list):
                plan = [str(plan)]
            return plan
        except json.JSONDecodeError:
            print(f"Failed to decode plan JSON: {response_text}")
            return ["Analyze request", "Draft document content"]

    def execute_step(self, step: str, previous_context: Dict[str, str], original_request: str) -> str:
        """Step 2: Execute a single step in the plan, with awareness of previous steps."""
        context_str = json.dumps(previous_context, indent=2)
        prompt = f"""
        You are an autonomous AI agent executing a step in a larger plan.
        
        Original User Request: {original_request}
        
        Previous Context (Results of previous steps):
        {context_str}
        
        Current Step to Execute: {step}
        
        Provide the output or findings for this step. If it requires external data, simulate or use your knowledge to provide the best possible realistic response. Be thorough.
        """
        return call_llm(prompt)

    def generate_document_data(self, request: str, execution_context: Dict[str, str]) -> dict:
        """Step 3: Synthesize all execution results into the final document structure."""
        context_str = json.dumps(execution_context, indent=2)
        prompt = f"""
        You are an expert document writer. Based on the original request and the gathered information, generate the content for a final professional document.
        
        Original Request: {request}
        
        Gathered Information:
        {context_str}
        
        Return the output as a valid JSON object with the following structure:
        {{
            "title": "Document Title",
            "sections": [
                {{
                    "heading": "Section Heading",
                    "paragraphs": ["Paragraph 1", "Paragraph 2"]
                }}
            ]
        }}
        """
        response_text = call_llm(prompt, json_response=True)
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            print(f"Failed to decode document JSON: {response_text}")
            return {
                "title": "Error generating document",
                "sections": [{"heading": "Error", "paragraphs": ["Failed to parse LLM response into JSON."]}]
            }

    def run(self, request: str) -> Dict[str, Any]:
        """Main orchestrator for the agent workflow."""
        print(f"Starting agent run for request: {request}")
        
        # 1. Generate Plan
        print("Generating plan...")
        plan = self.generate_plan(request)
        print(f"Plan generated: {plan}")
        
        # 2. Execute Plan Steps (Multi-step planning & execution)
        execution_context = {}
        for step in plan:
            print(f"Executing step: {step}")
            result = self.execute_step(step, execution_context, request)
            execution_context[step] = result
            
        # 3. Generate Final Document Content
        print("Generating document content...")
        document_data = self.generate_document_data(request, execution_context)
        
        return {
            "plan": plan,
            "execution_context": execution_context,
            "document_data": document_data
        }

    def run_generator(self, request: str):
        """Streams the orchestrator progress step-by-step."""
        print(f"Starting streamed agent run for request: {request}")
        
        # 1. Generate Plan
        yield {"type": "status", "message": "Analyzing request and generating execution plan..."}
        plan = self.generate_plan(request)
        yield {"type": "plan", "plan": plan}
        
        # 2. Execute Plan Steps (Multi-step planning & execution)
        execution_context = {}
        for i, step in enumerate(plan):
            yield {"type": "step_start", "step": step, "index": i}
            result = self.execute_step(step, execution_context, request)
            execution_context[step] = result
            yield {"type": "step_end", "step": step, "index": i, "result": result}
            
        # 3. Generate Final Document Content
        yield {"type": "status", "message": "Synthesizing findings into structured document..."}
        document_data = self.generate_document_data(request, execution_context)
        yield {"type": "document_data", "document_data": document_data}

