# Jarvis — Local-First Desktop Agent

Jarvis is a Windows desktop assistant being developed into a local-first AI agent. It uses a locally hosted Ollama model for reasoning and a controlled Python tool registry for desktop actions. Internet access is reserved for tasks that explicitly need it.

## Current implementation

- Eel-based desktop interface with voice and text input
- Offline text-to-speech through Windows SAPI / pyttsx3
- Offline speech-to-text through Faster-Whisper (after the model is downloaded)
- Local Ollama integration using the Ollama HTTP API
- Tool-calling agent with a strict allow-list
- Open supported Windows applications and standard folders
- Take screenshots and retrieve basic system information
- Search filenames in standard user folders
- Create folders inside standard user folders
- Existing YouTube playback feature (requires internet when requested)

## Planned capabilities

- More complete file and document workflows
- Browser search and website automation, invoked only when a task needs internet
- WhatsApp Desktop automation for messages and attachments
- Multi-step planning, task verification, and persistent user memory
- Permission prompts for sensitive actions

Features in this list are planned, not yet implemented. Jarvis must not claim that a planned task has been completed.

## Hardware profile and model

The initial target is a Windows laptop with an Intel Core i5 12th Gen CPU, 24 GB RAM, and Intel Iris Xe integrated graphics.

The default local model is `qwen3:4b`. It is a starting point, not a performance guarantee. Benchmark it on the target laptop before considering a larger model. The default speech model is `small.en`, configured for CPU inference with INT8.

## Requirements

- Windows 10 or Windows 11
- Python 3.11 recommended
- Ollama for Windows
- A microphone for voice input
- Internet connection for initial package/model downloads and for online tasks only

## Installation

1. Clone the repository and enter the project directory:

   ```powershell
   git clone https://github.com/SouravLenka/jarivs.git
   cd jarivs
   git checkout feature/desktop-automation-foundation
   ```

2. Create and activate a virtual environment:

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install Python dependencies:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. Install Ollama from https://ollama.com/ and download the initial model:

   ```powershell
   ollama pull qwen3:4b
   ```

5. Copy the example configuration:

   ```powershell
   Copy-Item .env.example .env
   ```

6. Download/cache the speech model once while connected to the internet:

   ```powershell
   python -c "from faster_whisper import WhisperModel; WhisperModel('small.en', device='cpu', compute_type='int8')"
   ```

   After the model is cached, speech transcription runs locally. Keep Ollama running for local AI reasoning.

7. Start Jarvis:

   ```powershell
   python run.py
   ```


> **Offline note:** The AI, speech transcription, and desktop tool backend are designed to run locally after Ollama and the Whisper model are installed. The existing Eel interface still references several third-party JavaScript/CSS CDNs, so completely offline UI startup is not guaranteed yet. Replacing those CDN references with locally bundled assets is a follow-up task.

## Configuration

Settings can be changed in `.env`:

| Variable | Default | Description |
|---|---|---|
| `OLLAMA_HOST` | `http://127.0.0.1:11434` | Local Ollama service |
| `OLLAMA_MODEL` | `qwen3:4b` | Local reasoning model |
| `OLLAMA_TIMEOUT_SECONDS` | `90` | Model request timeout |
| `AGENT_MAX_TOOL_ROUNDS` | `4` | Maximum tool-calling iterations |
| `WHISPER_MODEL` | `small.en` | Local speech recognition model |
| `WHISPER_DEVICE` | `cpu` | Speech inference device |
| `WHISPER_COMPUTE_TYPE` | `int8` | CPU quantization mode |

No cloud LLM API key is required.

## Safety model

- The LLM cannot execute arbitrary shell commands.
- Only explicitly registered tools can be called.
- File search is read-only.
- Folder creation is restricted to standard user folders.
- File sending, messaging, deletion, and other sensitive actions will require a permission/confirmation layer before they are enabled.

## Tests

Run the unit tests:

```powershell
python -m unittest discover -s tests -v
```

## Development status

Jarvis is a work in progress. The current branch is the development branch; changes are not merged into `main` automatically.
