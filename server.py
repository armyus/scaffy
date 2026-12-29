import json
import logging
import os
import urllib.error
import urllib.request
import time
import re
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

app = FastAPI()

OLLAMA_ENDPOINT = os.getenv(
    "OLLAMA_ENDPOINT",
    "http://127.0.0.1:11434/api/generate"
)
OLLAMA_TIMEOUT_SECONDS = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120"))
logger = logging.getLogger(__name__)

current_pet_state = {
    "state": "idle",
    "message": "Observing reading flow..."
}

@app.get("/", include_in_schema=False)
def get_index():
    return FileResponse(Path(__file__).with_name("index.html"))

@app.get("/health", include_in_schema=False)
def get_health():
    return {"status": "ok"}

@app.get("/pet-status")
def get_pet_status():
    return current_pet_state

PROMPT_TEMPLATE = """You are Scaffy, a master technical tutor.
When a reader gets stuck on a dense concept or math notation, explain it using 3 crystal-clear parts:
1. Analogy: An intuitive, non-jargon real-world metaphor.
2. Example: A simple input -> output scenario.
3. Code: 2 to 3 lines of dead-simple Python demonstrating the core idea.

--- EXAMPLE ---
Input: "Softmax normalizes an input vector of real numbers into a probability distribution."
Output:
{{
  "is_confused": true,
  "concept_name": "Softmax Function",
  "analogy": "Imagine slicing a single pizza among friends. No matter how big or small each appetite is, all slices together must add up to exactly 100% of the pie.",
  "example": "Input scores: [2.0, 1.0, 0.1] -> Softmax turns them into probabilities: [65%, 24%, 11%].",
  "code": "probs = np.exp(scores) / np.sum(np.exp(scores))"
}}

--- CURRENT TASK ---
Input: "{document_text}"
Behavior: "{user_behavior}"
Output:
"""

class TelemetryData(BaseModel):
    text: str
    dwell_time: float
    trigger_type: str

def safe_extract_json(raw_text: str) -> dict:
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw_text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise ValueError("Could not parse JSON")

@app.post("/analyze")
def analyze(data: TelemetryData):
    global current_pet_state
    logger.info(
        "Sensor received: dwell=%.1fs trigger=%s",
        data.dwell_time,
        data.trigger_type
    )

    if len(data.text.strip()) < 15:
        return {"is_confused": False}

    current_pet_state = {
        "state": "thinking",
        "message": "Breaking down this concept..."
    }

    behavior_desc = f"User showed friction via {data.trigger_type}"
    full_prompt = PROMPT_TEMPLATE.format(
        document_text=data.text,
        user_behavior=behavior_desc
    )

    payload = {
        "model": "qwen2.5:0.5b",
        "prompt": full_prompt,
        "format": "json",
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 180
        }
    }

    req = urllib.request.Request(
        OLLAMA_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=OLLAMA_TIMEOUT_SECONDS) as resp:
            result = json.loads(resp.read().decode("utf-8"))
        if not isinstance(result, dict):
            raise ValueError("Ollama response was not a JSON object")
        
        elapsed = time.time() - start
        logger.info("Model finished in %.2fs", elapsed)

        model_response = result.get("response")
        if not isinstance(model_response, str):
            raise ValueError("Ollama response did not contain text")
        parsed = safe_extract_json(model_response)
        
        current_pet_state = {
            "state": "alert",
            "message": f"Explained: {parsed.get('concept_name', 'Concept')}!"
        }
        return parsed
    except (
        urllib.error.URLError,
        TimeoutError,
        json.JSONDecodeError,
        KeyError,
        ValueError
    ) as exc:
        logger.exception("Ollama analysis failed")
        current_pet_state = {
            "state": "error",
            "message": "AI service unavailable"
        }
        raise HTTPException(
            status_code=502,
            detail="Could not get a valid response from Ollama. Check the Ollama service and model."
        ) from exc

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)