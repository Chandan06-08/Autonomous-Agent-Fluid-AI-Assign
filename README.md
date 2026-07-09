# Autonomous AI Agent

This project implements an autonomous AI agent capable of taking a natural language request, creating an execution plan, performing the necessary steps, and generating a formatted Microsoft Word (`.docx`) document.

## Architecture & Technologies
- **Framework**: FastAPI (for the REST API)
- **LLM**: Google Gemini (using `google-generativeai`)
- **Document Generation**: `python-docx`
- **Data Validation**: Pydantic
- **Testing**: `pytest` / FastAPI `TestClient`

## Real Engineering Improvement: Multi-step Planning & Context Tracking
**What was implemented:** The agent uses a multi-step planning approach where it first breaks down the user request into a sequence of actionable steps (TODO list). It then executes each step sequentially, passing the findings and context from previous steps into the next. Finally, it uses the accumulated context to generate the final structured document.
**Why:** Directly asking an LLM to "write a strategy document" often results in shallow, generic responses. By forcing the agent to plan (e.g., "Step 1: Define assumptions, Step 2: Outline marketing, Step 3: Write rollout"), the agent can focus on one sub-task at a time, resulting in deeper, more coherent reasoning and a much higher quality final document.
**Improvement to the Agent:** This dramatically improves the agent's capability to handle ambiguous or complex requests because it explicitly defines missing parameters in early steps and uses them consistently in later steps.

## Tradeoffs
**Single-agent vs Multi-agent architecture:** I chose a single-agent orchestrator that dynamically changes its prompt/role rather than a complex multi-agent framework (like CrewAI or LangGraph).
- *Pros:* Simplicity, speed of development, and fewer dependencies. It is easier to debug and maintains a linear state.
- *Cons:* Lacks specialized "personas" running in parallel, which might limit its ability to critique its own work (e.g., having a dedicated "Reviewer" agent). For this 60-minute constraint, simplicity and determinism were prioritized over extensibility.

## Setup & Running

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment:**
   Create a `.env` file in the root directory and add your Gemini API key:
   ```
   GEMINI_API_KEY=your_google_gemini_api_key
   ```
   *(Note: If no API key is provided, the system will fall back to a mock mode to demonstrate the workflow without failing).*

3. **Run the API Server:**
   ```bash
   uvicorn main:app --reload
   ```
   The API will be available at `http://127.0.0.1:8000/docs` (Swagger UI).

4. **Run Tests:**
   You can run the provided test script to see the agent handle both a standard and a complex request:
   ```bash
   python test_requests.py
   ```
   This will output the execution plans and generate `.docx` files in the `output/` directory.

## Debugging Insight
**Issue:** When generating the Word document, the LLM initially returned a string containing markdown formatting (like ````json ... ````) instead of raw JSON, causing `json.loads()` to crash when parsing the document structure.
**Root Cause:** LLMs naturally want to format code blocks with markdown, even when instructed to return *only* JSON.
**Resolution:** Implemented robust response cleaning in `agent.py` (`call_llm` function) that strips out ````json` and ```` tags before attempting to parse. Also added a fallback `try-except` block to return a default error document structure if parsing completely fails, preventing the entire API request from crashing.
