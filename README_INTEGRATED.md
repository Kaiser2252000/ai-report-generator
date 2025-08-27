# 🎤 Voice-Powered AI Report Generator

Transform speech into structured medical reports using real-time voice recognition (Whisper) and local AI (Ollama). Speak naturally and watch as your words are transcribed, analyzed, and formatted into professional reports!

## ✨ Key Features

- **🎙️ Real-time Voice Recognition** - Powered by OpenAI Whisper
- **📝 Live Transcription** - See your words appear as you speak
- **🤖 AI Report Generation** - Ollama extracts and structures information
- **🏥 Medical Code Detection** - Automatic ICD-10 code suggestions
- **📋 Custom Templates** - Create templates for any specialty
- **🔒 100% Private** - Everything runs locally on your computer
- **💰 Completely FREE** - No API keys or subscriptions needed

## 📁 Project Files

```
voice-report-generator/
├── main_integrated.py          # Combined backend server
├── index_integrated.html        # Voice-enabled web interface
├── requirements_integrated.txt  # Python dependencies
├── test_integrated.py          # System test script
├── icd_mapping.csv            # Medical code mappings (optional)
├── SETUP_VOICE_INTEGRATION.md # Detailed setup guide
└── README_INTEGRATED.md        # This file
```

## 🚀 Quick Start (15 Minutes)

### 1️⃣ Install Dependencies

```bash
# Install Python packages
pip install -r requirements_integrated.txt

# Install Ollama (for AI)
# Windows: Download from https://ollama.ai/download
# Mac/Linux:
curl -fsSL https://ollama.ai/install.sh | sh

# Download AI model
ollama pull mistral
```

### 2️⃣ Run the System

```bash
# Terminal 1: Start Ollama
ollama serve

# Terminal 2: Start the server
python main_integrated.py

# Browser: Open index_integrated.html
```

### 3️⃣ Test Everything

```bash
python test_integrated.py
```

## 🎤 How to Use

### Voice Input Method

1. **Click "Start Voice"** button (it will turn red)
2. **Speak clearly** into your microphone
3. **Watch the blue box** for live transcription
4. **Text appears** in the input field automatically
5. **Click "Stop Voice"** when done

### Generate Report

1. **Select a template** (or create your own)
2. **Voice or type** your medical notes
3. **Click "Generate Report"**
4. **AI extracts** and structures the information

## 📝 Example Session

**You say:**
> "Patient John Smith, 45 years old, presents with severe chest pain radiating to left arm. Blood pressure 160 over 95. History of diabetes and hypertension. ECG shows ST elevation. Administered aspirin 300mg, started on IV nitrates. Diagnosis: acute myocardial infarction."

**System generates:**
```
GENERATED REPORT
Template: Medical Report
=====================================
Patient name: John Smith
Age: 45 years old
Chief complaint: severe chest pain radiating to left arm
Vital signs: Blood pressure 160/95
Medical history: diabetes and hypertension
Findings: ECG shows ST elevation
Treatment: Administered aspirin 300mg, IV nitrates
Diagnosis: acute myocardial infarction

ICD Codes Detected:
- chest pain: R07.9
- hypertension: I10
- diabetes: E11.9
- myocardial infarction: I21.9
```

## 🏥 Medical Templates Included

1. **General Medical Report** - Basic patient information
2. **Voice Dictation Report** - Comprehensive medical notes
3. **Emergency Report** - ER-specific fields
4. **Discharge Summary** - Hospital discharge documentation
5. **Custom Templates** - Create your own!

## 🔧 Configuration

### Choose Whisper Model (Voice Recognition)

Edit `main_integrated.py`:
```python
# Faster (less accurate)
WHISPER_MODEL = "tiny.en"    # 39MB, fastest

# Balanced
WHISPER_MODEL = "base.en"    # 74MB, good accuracy

# Better (slower)
WHISPER_MODEL = "small.en"   # 244MB, better accuracy
WHISPER_MODEL = "medium.en"  # 769MB, best accuracy
```

### Choose Ollama Model (AI Processing)

```bash
# Faster, smaller
ollama pull phi       # 1.7GB, basic

# Balanced
ollama pull mistral   # 4.1GB, recommended
ollama pull llama2    # 3.8GB, alternative

# Best quality
ollama pull mixtral   # 26GB, needs 48GB RAM
```

## 🐛 Troubleshooting

| Problem | Solution |
|---------|----------|
| "Microphone not working" | Check browser permissions, allow microphone access |
| "Whisper not loading" | First run downloads model (~1-5 min) |
| "Ollama not connected" | Run `ollama serve` in terminal |
| "Slow transcription" | Use smaller model: `WHISPER_MODEL = "tiny.en"` |
| "Poor accuracy" | Use larger model: `WHISPER_MODEL = "base.en"` |
| "WebSocket failed" | Check if server is running on port 8000 |

## 💻 System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| RAM | 8GB | 16GB |
| Storage | 10GB | 20GB |
| CPU | 4 cores | 8+ cores |
| GPU | Not required | NVIDIA for faster processing |
| OS | Windows 10, macOS 10.15, Ubuntu 20.04 | Latest versions |

## 🚀 Performance Tips

1. **For speed**: Use `tiny.en` Whisper + `phi` Ollama
2. **For accuracy**: Use `base.en` Whisper + `mistral` Ollama  
3. **For GPU**: Set `WHISPER_DEVICE = "cuda"` if you have NVIDIA
4. **For production**: Add HTTPS and authentication

## 📊 Architecture

```
Microphone → Browser → WebSocket → FastAPI Server
                                        ↓
                            ┌──────────────────────┐
                            │                      │
                        Whisper                Ollama
                    (Voice → Text)         (Text → Report)
                            │                      │
                            └──────────────────────┘
                                        ↓
                                Structured Report
```

## 🔒 Privacy & Security

- ✅ **100% Local** - No cloud services used
- ✅ **No API Keys** - Everything runs on your computer
- ✅ **HIPAA Compatible** - Can be configured for compliance
- ✅ **Data Control** - You own all your data

## 📈 Advanced Features

- **Multi-language support** - Whisper supports 99+ languages
- **Custom vocabularies** - Add medical terms
- **Batch processing** - Process multiple recordings
- **Export formats** - PDF, Word, HL7 (with extensions)

## 🤝 Contributing

Feel free to:
- Add more medical templates
- Expand ICD code mappings
- Improve transcription accuracy
- Add new export formats

## 📜 License

Free for personal and commercial use.

## 🎉 Ready to Start!

1. **Test the system**: `python test_integrated.py`
2. **Open the interface**: `index_integrated.html`
3. **Click "Start Voice"** and begin dictating!

---

**Built with** ❤️ **for healthcare professionals who want to save time and improve documentation accuracy.**