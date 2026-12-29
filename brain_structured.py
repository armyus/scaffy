import json
import urllib.request
import time

OLLAMA_ENDPOINT = "http://localhost:11434/api/generate"

PROMPT_TEMPLATE = """You are Scaffy, a helpful reading assistant.
Decide if the reader is confused based on their behavior and the text difficulty. If confused, explain the concept simply like you are talking to a smart 12-year-old.

--- EXAMPLE ---
Text: "Backpropagation calculates the gradient of the loss function with respect to each weight by the chain rule."
Behavior: "Paused for 40 seconds on 'chain rule'"
Output:
{{
  "is_confused": true,
  "pet_state": "alert",
  "friction_reason": "Dense mathematical term 'chain rule'",
  "scaffold_type": "analogy",
  "scaffold_content": "Think of it like tracing backwards through a row of falling dominoes to see which one was pushed at the wrong angle."
}}

--- YOUR TASK ---
Text: "{document_text}"
Behavior: "{user_behavior}"
Output:
"""

def analyze_reading_friction(document_text: str, user_behavior: str):
    full_prompt = PROMPT_TEMPLATE.format(
        document_text=document_text,
        user_behavior=user_behavior
    )

    payload = {
        "model": "qwen2.5:0.5b",
        "prompt": full_prompt,
        "format": "json",
        "stream": False,
        "options": {
            "temperature": 0.3,
            "num_predict": 120  # Keep it short, fast, and focused
        }
    }

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_ENDPOINT, 
        data=data, 
        headers={"Content-Type": "application/json"}
    )

    start_time = time.time()
    with urllib.request.urlopen(req) as resp:
        response_json = json.loads(resp.read().decode("utf-8"))

    elapsed = time.time() - start_time
    structured_data = json.loads(response_json["response"])

    return structured_data, elapsed


if __name__ == "__main__":
    # Test case: Softmax function
    dense_text = "The softmax function normalizes an input vector of real numbers into a probability distribution proportional to the exponentials of the input numbers."
    behavior = "stuck on this sentence for 30 seconds without scrolling"

    print("🔍 Analyzing reader telemetry...")
    result, duration = analyze_reading_friction(dense_text, behavior)

    print(f"⏱️ Analyzed in: {duration:.2f} seconds\n")
    print(json.dumps(result, indent=2))