import json
import urllib.request
import urllib.error
import time

OLLAMA_ENDPOINT = "http://localhost:11434/api/generate"

def test_inference(prompt_text: str):
    payload = {
        "model": "qwen2.5:0.5b",
        "prompt": prompt_text,
        "stream": False,
        "options": {
            "temperature": 0.2
        }
    }

    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        OLLAMA_ENDPOINT,
        data=data,
        headers={"Content-Type": "application/json"}
    )

    print("🧠 Scaffy's brain is processing on your CPU...")
    start_time = time.time()

    try:
        with urllib.request.urlopen(request) as response:
            raw_output = response.read().decode("utf-8")
            parsed_result = json.loads(raw_output)

        total_time = time.time() - start_time
        generated_text = parsed_result["response"]

        print(f"⏱️ Time taken: {total_time:.2f} seconds\n")
        print("--- Model Response ---")
        print(generated_text)

    except urllib.error.HTTPError as e:
        error_details = e.read().decode("utf-8")
        print(f"\n❌ Ollama Error (Code {e.code}):")
        print(error_details)
    except Exception as e:
        print(f"\n❌ Unexpected Error: {e}")


if __name__ == "__main__":
    test_prompt = "Explain what Backpropagation in neural networks is in 2 short sentences."
    test_inference(test_prompt)