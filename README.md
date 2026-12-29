# Scaffy — Proactive Local AI Reading Companion

Scaffy includes a browser-based reading demo and a separate Windows desktop companion. The browser demo uses a FastAPI server and a local Ollama model; the desktop app uses PyQt6 and a GGUF model.

## Run the browser demo with Docker

### Requirements

- Docker Desktop (Windows/macOS) or Docker Engine with the Docker Compose plugin (Linux)
- Internet access the first time, to download the container images and the Ollama model
- Enough memory for Ollama to run `qwen2.5:0.5b`

Clone the repository and start the services:

```powershell
git clone https://github.com/armyus/scaffy.git
cd scaffy
docker compose up --build -d
```

The first startup downloads the model and can take a few minutes. When the containers are ready, open [http://localhost:8000](http://localhost:8000). Hover over a paragraph for four seconds or highlight a phrase to request an explanation.

Useful commands:

```powershell
docker compose ps
docker compose logs -f app ollama ollama-model-init
docker compose down
```

The model is stored in the `ollama_data` Docker volume and is kept when you run `docker compose down`. To download the model again from scratch and remove that volume, run `docker compose down --volumes`.

To use a different local port in PowerShell:

```powershell
$env:SCAFFY_PORT = "8080"
docker compose up --build -d
```

Then open [http://localhost:8080](http://localhost:8080). The default port binding only accepts connections from this computer. The demo has no user authentication; do not expose it directly to the public internet. For remote access, put it behind an authenticated HTTPS reverse proxy and configure the port binding/firewall for your deployment.

### What Docker runs

Compose starts the FastAPI app and a CPU-based Ollama service. It automatically downloads `qwen2.5:0.5b` on the first run. The web page and API are served from the same origin; Ollama stays on the private Compose network.

The separate PyQt desktop companion (`scaffy_pet.py`) is Windows-specific because it uses the Windows GUI, clipboard, and audio APIs. It is not run by this Docker setup; see **Run the Windows desktop app** below.

## Run the Windows desktop app

### Requirements

- Windows 10/11 and Python 3.10+
- 8 GB RAM recommended; inference runs on CPU

In PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Download `qwen2.5-0.5b-instruct-q4_k_m.gguf` (~491 MB) from [Qwen's GGUF model page](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) and place it in the project root, next to `scaffy_pet.py`. Then start the app:

```powershell
python scaffy_pet.py
```

## Tests

Run the desktop app's parser and cache tests:

```powershell
python test_scaffy_pet.py
```

## License

MIT License.
