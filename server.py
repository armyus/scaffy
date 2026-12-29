import json
import urllib.request
import time
import re
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

OLLAMA_ENDPOINT = "http://localhost:11434/api/generate"

current_pet_state = {
    "state": "idle",
    "message": "Observing reading flow..."
}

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
    except Exception:
        match = re.search(r"\{.*\}", raw_text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise ValueError("Could not parse JSON")

@app.post("/analyze")
def analyze(data: TelemetryData):
    global current_pet_state
    print(f"\n📡 [Sensor Received] Dwell: {data.dwell_time:.1f}s | Type: {data.trigger_type}")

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
        with urllib.request.urlopen(req) as resp:
            result = json.loads(resp.read().decode("utf-8"))
        
        elapsed = time.time() - start
        print(f"⚡ [Brain Finished] in {elapsed:.2f}s")
        
        parsed = safe_extract_json(result["response"])
        
        current_pet_state = {
            "state": "alert",
            "message": f"Explained: {parsed.get('concept_name', 'Concept')}!"
        }
        return parsed
    except Exception as e:
        print(f"⚠️ Error: {e}")
        current_pet_state = {"state": "idle", "message": "Observing reading flow..."}
        return {"is_confused": False}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)