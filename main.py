from fastapi import FastAPI
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from models import AgentRequest, AgentResponse
from agent import AutonomousAgent
from tools import generate_word_document
import os
import json

app = FastAPI(title="Autonomous Agent API", description="API for Autonomous AI Agent")
agent = AutonomousAgent()

# Serve static files from the static directory
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def get_index():
    return FileResponse("static/index.html")

@app.get("/download/{filename}")
def download_file(filename: str):
    filepath = os.path.join("output", filename)
    if os.path.exists(filepath):
        return FileResponse(filepath, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", filename=filename)
    return {"error": "File not found"}

@app.post("/agent", response_model=AgentResponse)
def run_agent(request: AgentRequest):
    try:
        # Run the autonomous agent orchestrator
        result = agent.run(request.request)
        
        # Generate the Word document using the agent's output
        doc_path = generate_word_document(result["document_data"])
        filename = os.path.basename(doc_path)
        
        return AgentResponse(
            message="Agent completed successfully.",
            document_path=f"/download/{filename}",
            execution_plan=result["plan"],
            final_result=result["document_data"]
        )
    except Exception as e:
        return AgentResponse(
            message=f"Agent failed with error: {str(e)}"
        )

@app.post("/agent/stream")
def run_agent_stream(request: AgentRequest):
    def event_generator():
        try:
            for event in agent.run_generator(request.request):
                # If we get the final document_data, we can generate the docx file
                if event.get("type") == "document_data":
                    doc_data = event.get("document_data")
                    doc_path = generate_word_document(doc_data)
                    filename = os.path.basename(doc_path)
                    event["document_path"] = f"/download/{filename}"
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

