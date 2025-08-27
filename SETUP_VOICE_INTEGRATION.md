# Voice-Powered Report Generator Setup Guide

A complete system that combines **real-time voice recognition** (using Whisper) with **AI-powered report generation** (using Ollama). Speak your medical reports and have them automatically transcribed, structured, and formatted!

## 🎯 What This Does

1. **Voice Input**: Speak directly into your microphone
2. **Real-time Transcription**: See your words appear as you speak
3. **AI Processing**: Automatically extract and structure information
4. **Report Generation**: Create formatted reports from voice or text input
5. **ICD Code Detection**: Automatically detect medical codes (optional)

## 📋 System Requirements

- **OS**: Windows 10/11, macOS, or Linux
- **RAM**: Minimum 8GB (16GB recommended)
- **Storage**: 10-15GB free space for models
- **Python**: Version 3.8-3.11 (3.12 may have compatibility issues)
- **Microphone**: Required for voice input

## 🚀 Quick Installation (15 minutes)

### Step 1: Clone or Create Project Folder

```bash
mkdir voice-report-generator
cd voice-report-generator
```

Save these files:
- `main_integrated.py` - Combined backend
- `index_integrated.html` - Voice-enabled frontend
- `requirements_integrated.txt` - Dependencies
- `icd_mapping.csv` - (Optional) Medical code mappings

### Step 2: Install Python Dependencies

```bash
pip install -r requirements_integrated.txt
```

If you encounter errors:
```bash
# Try installing one by one
pip install fastapi uvicorn
pip install faster-whisper
pip install webrtcvad numpy
pip install requests websockets
```

### Step 3: Install Ollama (for Report Generation)

**Windows:**
- Download from: https://ollama.ai/download/windows
- Run the installer

**Mac/Linux:**
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

### Step 4: Download AI Models

#### For Voice Recognition (Whisper):
The Whisper model will download automatically on first run. You can choose:
- `tiny.en` - Fastest, English only (39MB)
- `base.en` - Better accuracy, English (74MB) 
- `small.en` - Good accuracy (244MB)
- `medium.en` - Best accuracy (769MB)

To change model, edit `main_integrated.py`:
```python
WHISPER_MODEL = "base.en"  # Change from "tiny.en"
```

#### For Report Generation (Ollama):
```bash
# Download one of these models:
ollama pull mistral    # Recommended (4.1GB)
ollama pull llama2     # Alternative (3.8GB)
ollama pull phi        # Smallest (1.7GB)
```

### Step 5: Create ICD Mapping (Optional)

Create `icd_mapping.csv` with medical terms:
```csv
term,icd_code
chest pain,R07.9
myocardial infarction,I21.9
hypertension,I10
diabetes,E11.9
headache,R51
fever,R50.9
cough,R05
```

## 🏃 Running the System

### 1. Start Ollama Service
**Terminal 1:**
```bash
ollama serve
```

### 2. Start the Integrated Server
**Terminal 2:**
```bash
source venv/bin/activate
python main_integrated.py
```

You should see:
```
✅ Loaded Whisper model: tiny.en on cpu
✅ Ollama is running with model: mistral
✅ Loaded 2 default templates
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 3. Open the Web Interface
Open `index_integrated.html` in your browser (Chrome/Firefox/Edge)

## 🎤 How to Use Voice Input

### 1. Allow Microphone Access
When prompted by your browser, click "Allow" to grant microphone permissions.

### 2. Start Voice Recognition
1. Click the **"Start Voice"** button
2. The button will turn red and show "Recording..."
3. Start speaking clearly

### 3. Watch Real-time Transcription
- **Blue dashed box**: Shows partial transcription as you speak
- **Text area**: Finalized text appears here automatically
- **ICD codes**: Medical codes detected automatically (if configured)

### 4. Generate Report
1. Select a template
2. Voice or type your input
3. Click "Generate Report"
4. AI extracts and structures the information

## 📝 Example Voice Input

Say this into your microphone:
```
"Patient John Doe, 45 years old, presents with severe headache 
lasting three days. Blood pressure 150 over 90. History of 
hypertension and diabetes. Prescribed ibuprofen 400mg three 
times daily. Follow up in one week."
```

The system will:
1. Transcribe in real-time
2. Detect medical terms (headache, hypertension, diabetes)
3. Extract structured data when you generate report

## 🔧 Troubleshooting

### "Whisper model not loading"
```bash
# Install with CUDA support (if you have NVIDIA GPU)
pip install faster-whisper[cuda]

# Or try CPU-only version
pip install --upgrade faster-whisper
```

### "Microphone not working"
- Check browser permissions (Settings → Privacy → Microphone)
- Try a different browser
- Test microphone in system settings

### "Transcription is slow"
Use a smaller Whisper model:
```python
WHISPER_MODEL = "tiny.en"  # Fastest
```

### "Ollama not connecting"
```bash
# Make sure Ollama is running
ollama serve

# Test Ollama
curl http://localhost:11434/api/tags
```

### "WebSocket connection failed"
- Check if backend is running on port 8000
- For HTTPS, you need `wss://` instead of `ws://`
- Check firewall settings

## ⚙️ Configuration Options

### Whisper Settings (in `main_integrated.py`)

```python
# Model size (tiny, base, small, medium, large)
WHISPER_MODEL = "base.en"  

# Device (cpu or cuda)
WHISPER_DEVICE = "cuda"  # If you have NVIDIA GPU

# Language (None for auto-detect, "en" for English)
WHISPER_LANGUAGE = "en"
```

### Voice Activity Detection (VAD)

```python
# Aggressiveness (0-3, higher = more aggressive)
VAD_MODE = 3  

# Silence duration to end segment (milliseconds)
SILENCE_END_MS = 800  

# Minimum segment length (milliseconds)
MIN_SEG_MS = 700
```

### Ollama Model

```python
# Change to your preferred model
MODEL_NAME = "mistral"  # or "llama2", "phi"
```

## 🚀 Performance Optimization

### For Faster Voice Recognition

1. **Use GPU acceleration** (NVIDIA only):
```python
WHISPER_DEVICE = "cuda"
WHISPER_COMPUTE_TYPE = "float16"
```

2. **Use smaller model**:
```python
WHISPER_MODEL = "tiny.en"  # Fastest
```

3. **Reduce partial update frequency**:
```python
PARTIAL_INTERVAL_SEC = 2.0  # Update every 2 seconds
```

### For Better Accuracy

1. **Use larger Whisper model**:
```python
WHISPER_MODEL = "medium.en"  # Most accurate
```

2. **Use better Ollama model**:
```bash
ollama pull mixtral  # Best quality (needs 48GB RAM)
```

## 📊 System Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  Microphone │────▶│   Browser    │────▶│  WebSocket  │
└─────────────┘     └──────────────┘     └─────────────┘
                           │                     │
                           ▼                     ▼
                    ┌──────────────┐     ┌─────────────┐
                    │     HTML     │     │   FastAPI   │
                    │   Interface  │     │   Backend   │
                    └──────────────┘     └─────────────┘
                                                │
                                    ┌───────────┴──────────┐
                                    ▼                      ▼
                            ┌─────────────┐       ┌─────────────┐
                            │   Whisper   │       │   Ollama    │
                            │    (STT)    │       │  (AI/LLM)   │
                            └─────────────┘       └─────────────┘
```

## 🔐 Security & Privacy

- **All processing is local** - No data sent to cloud
- **WebSocket is unencrypted** - Use only on trusted networks
- **For production**: Add HTTPS/WSS and authentication

## 📈 Advanced Features

### Custom Templates
Create specialized templates for different medical specialties:
- Emergency Medicine
- Pediatrics
- Surgery Notes
- Discharge Summaries

### ICD-10 Integration
Expand the `icd_mapping.csv` with comprehensive ICD-10 codes for automatic coding suggestions.

### Multi-language Support
```python
WHISPER_LANGUAGE = None  # Auto-detect language
# Supports: English, Spanish, French, German, Italian, Portuguese, Dutch, etc.
```

## 📝 API Endpoints

- `GET /` - System status
- `GET /health` - Health check
- `WS /ws/transcribe` - WebSocket for voice streaming
- `GET /api/templates` - List templates
- `POST /api/templates` - Create template
- `POST /api/generate-report` - Generate report with AI

## 🎉 You're Ready!

Your voice-powered report generator is now running:

1. ✅ **Voice Recognition** - Speak naturally
2. ✅ **Real-time Transcription** - See words appear
3. ✅ **AI Processing** - Automatic extraction
4. ✅ **Report Generation** - Structured output

Start speaking and watch the magic happen!

---

**Need Help?** 
- Whisper docs: https://github.com/openai/whisper
- Ollama docs: https://ollama.ai/docs
- FastAPI docs: https://fastapi.tiangolo.com