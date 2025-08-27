import asyncio
import json
import os
import signal
import sys
import time
from collections import deque, defaultdict
from typing import List, Optional, Deque
import csv
import uuid
from datetime import datetime

import numpy as np
import uvicorn
import webrtcvad
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import requests

from faster_whisper import WhisperModel

# ===========================
# Configuration
# ===========================

# Voice Recognition Config
SAMPLE_RATE = int(os.environ.get("SAMPLE_RATE", "16000"))
CHANNELS = 1
SAMPLE_WIDTH = 2  # 16-bit PCM

# Whisper model config
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "tiny.en")
WHISPER_DEVICE = os.environ.get("WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE = os.environ.get("WHISPER_COMPUTE_TYPE", "default")
WHISPER_LANGUAGE = os.environ.get("WHISPER_LANGUAGE", None)

# VAD config
VAD_MODE = int(os.environ.get("VAD_MODE", "3"))
VAD_FRAME_MS = int(os.environ.get("VAD_FRAME_MS", "20"))
START_ON_FIRST_VOICE = True
PRE_ROLL_MS = int(os.environ.get("PRE_ROLL_MS", "200"))
SILENCE_END_MS = int(os.environ.get("SILENCE_END_MS", "800"))
MIN_SEG_MS = int(os.environ.get("MIN_SEG_MS", "700"))
MAX_SEG_SEC = float(os.environ.get("MAX_SEG_SEC", "30"))
PARTIAL_INTERVAL_SEC = float(os.environ.get("PARTIAL_INTERVAL_SEC", "1.2"))
PARTIAL_MIN_MS = int(os.environ.get("PARTIAL_MIN_MS", "900"))
PARTIAL_WINDOW_SEC = float(os.environ.get("PARTIAL_WINDOW_SEC", "12"))

# Ollama Config for Report Generation
OLLAMA_BASE_URL = "http://localhost:11434"
MODEL_NAME = "mistral"  # or mistral, phi, etc.

# CORS
ALLOWED_ORIGINS = os.environ.get(
    "CORS_ORIGINS",
    "http://localhost:3000,http://localhost:5173,http://localhost:5500,file://"
).split(",")

# ===========================
# App Setup
# ===========================

app = FastAPI(title="Voice-Powered Report Generator")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===========================
# Models and Storage
# ===========================

whisper_model: Optional[WhisperModel] = None
templates_storage = {}

# Pydantic models for Report Generator
class TemplateField(BaseModel):
    name: str
    value: str = ""

class ReportTemplate(BaseModel):
    id: Optional[str] = None
    name: str
    fields: List[TemplateField]
    created_at: Optional[datetime] = None

class GenerateReportRequest(BaseModel):
    template_id: str
    input_text: str

class ReportResponse(BaseModel):
    template_name: str
    fields: List[TemplateField]
    generated_at: datetime
    ai_model: str = MODEL_NAME

# ===========================
# ICD Mapping (Medical codes)
# ===========================

def load_icd_mapping(csv_file="icd_mapping.csv"):
    mapping = defaultdict(list)
    if os.path.exists(csv_file):
        with open(csv_file, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                term = row["term"].strip().lower()
                code = row["icd_code"].strip()
                if code not in mapping[term]:
                    mapping[term].append(code)
    return mapping

ICD_MAPPING = load_icd_mapping()

# ===========================
# Ollama Service for Report Generation
# ===========================

class OllamaService:
    def __init__(self, base_url: str = OLLAMA_BASE_URL, model: str = MODEL_NAME):
        self.base_url = base_url
        self.model = model
        self.api_generate = f"{base_url}/api/generate"
        self.api_tags = f"{base_url}/api/tags"
    
    def check_connection(self) -> dict:
        try:
            response = requests.get(self.api_tags)
            if response.status_code != 200:
                return {"status": "error", "message": "Ollama is not running"}
            
            models = response.json().get("models", [])
            model_names = [m.get("name", "").split(":")[0] for m in models]
            
            if self.model not in model_names:
                return {
                    "status": "error", 
                    "message": f"Model '{self.model}' not found",
                    "instruction": f"Run: ollama pull {self.model}"
                }
            
            return {"status": "success", "message": "Ollama is ready", "model": self.model}
            
        except requests.exceptions.ConnectionError:
            return {
                "status": "error",
                "message": "Cannot connect to Ollama",
                "instruction": "Run: ollama serve"
            }
    
    def extract_information(self, input_text: str, template_fields: List[TemplateField]) -> List[TemplateField]:
        field_names = [field.name for field in template_fields]
        
        prompt = f"""You are an information extraction assistant. Extract the requested information from the given text.

Text to analyze: "{input_text}"

Extract these fields:
{chr(10).join(f'- {field}' for field in field_names)}

Return ONLY a valid JSON object with field names as keys and extracted values.
Example: {json.dumps({field: "value" for field in field_names[:2]})}"""
        
        try:
            response = requests.post(
                self.api_generate,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.1}
                },
                timeout=30
            )
            
            if response.status_code != 200:
                raise Exception(f"Ollama API error: {response.status_code}")
            
            result = response.json()
            ai_response = result.get("response", "")
            
            # Extract JSON from response
            extracted_data = self._extract_json_from_response(ai_response)
            
            result_fields = []
            for field in template_fields:
                value = extracted_data.get(field.name, "")
                result_fields.append(TemplateField(name=field.name, value=str(value) if value else ""))
            
            return result_fields
            
        except Exception as e:
            print(f"Ollama extraction error: {e}")
            return template_fields  # Return empty fields
    
    def _extract_json_from_response(self, response: str) -> dict:
        try:
            return json.loads(response)
        except:
            import re
            json_pattern = r'\{[^{}]*\}'
            matches = re.findall(json_pattern, response, re.DOTALL)
            for match in matches:
                try:
                    data = json.loads(match)
                    if isinstance(data, dict):
                        return data
                except:
                    continue
        return {}

ollama_service = OllamaService()

# ===========================
# Whisper & Voice Recognition
# ===========================

@app.on_event("startup")
def load_models():
    global whisper_model
    
    # Load Whisper model
    try:
        whisper_model = WhisperModel(
            WHISPER_MODEL,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE_TYPE
        )
        print(f"✅ Loaded Whisper model: {WHISPER_MODEL} on {WHISPER_DEVICE}")
    except Exception as e:
        print(f"⚠️ Could not load Whisper model: {e}")
    
    # Check Ollama
    ollama_status = ollama_service.check_connection()
    if ollama_status["status"] == "success":
        print(f"✅ Ollama is running with model: {MODEL_NAME}")
    else:
        print(f"⚠️ {ollama_status['message']}")
        if "instruction" in ollama_status:
            print(f"   {ollama_status['instruction']}")
    
    # Create default templates
    templates_storage["default-medical"] = ReportTemplate(
        id="default-medical",
        name="General Medical Report",
        fields=[
            TemplateField(name="Patient name"),
            TemplateField(name="Age"),
            TemplateField(name="Examination"),
            TemplateField(name="Conclusion")
        ],
        created_at=datetime.now()
    )
    
    templates_storage["voice-dictation"] = ReportTemplate(
        id="voice-dictation",
        name="Voice Dictation Report",
        fields=[
            TemplateField(name="Patient name"),
            TemplateField(name="Age"),
            TemplateField(name="Chief complaint"),
            TemplateField(name="History"),
            TemplateField(name="Physical examination"),
            TemplateField(name="Diagnosis"),
            TemplateField(name="Treatment plan")
        ],
        created_at=datetime.now()
    )
    
    print(f"✅ Loaded {len(templates_storage)} default templates")

# Voice Recognition Utilities
def now_ms() -> int:
    return int(time.monotonic() * 1000)

def bytes_per_ms() -> int:
    return int(SAMPLE_RATE * SAMPLE_WIDTH / 1000)

def frame_bytes_len() -> int:
    return VAD_FRAME_MS * bytes_per_ms()

def pcm16_bytes_to_f32_mono(pcm: bytes) -> np.ndarray:
    if not pcm:
        return np.zeros((0,), dtype=np.float32)
    audio_i16 = np.frombuffer(pcm, dtype=np.int16)
    audio_f32 = (audio_i16.astype(np.float32) / 32768.0).clip(-1.0, 1.0)
    return audio_f32

def seconds_from_bytes(nbytes: int) -> float:
    return nbytes / (SAMPLE_RATE * SAMPLE_WIDTH)

def map_icd_codes(text: str):
    text_lower = text.lower()
    matches = []
    for term, codes in ICD_MAPPING.items():
        if term in text_lower:
            matches.append({"term": term, "icd_codes": codes})
    return matches

async def run_transcribe(audio_f32: np.ndarray) -> str:
    if not whisper_model:
        return ""
    
    loop = asyncio.get_running_loop()
    
    def _do():
        segments, _info = whisper_model.transcribe(
            audio_f32,
            task="transcribe",
            language=WHISPER_LANGUAGE,
            beam_size=5,
            vad_filter=False,
        )
        text_parts = []
        for seg in segments:
            text_parts.append(seg.text)
        return "".join(text_parts).strip()
    
    return await loop.run_in_executor(None, _do)

# Voice Recognition Session
class SessionState:
    def __init__(self, ws: WebSocket):
        self.ws = ws
        self.recv_buf = bytearray()
        self.vad = webrtcvad.Vad(VAD_MODE)
        self.in_speech = False
        self.last_voiced_ms: Optional[int] = None
        self.pre_frames: Deque[bytes] = deque(maxlen=max(1, PRE_ROLL_MS // VAD_FRAME_MS))
        self.seg_buf = bytearray()
        self.seg_start_ms: Optional[int] = None
        self._partial_task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()
        self._last_partial_sent: str = ""
        self._running = True

    async def start_partial_worker(self):
        self._partial_task = asyncio.create_task(self._partial_loop())

    async def stop_partial_worker(self):
        self._running = False
        if self._partial_task:
            try:
                await asyncio.wait_for(self._partial_task, timeout=1.0)
            except asyncio.TimeoutError:
                self._partial_task.cancel()

    async def _partial_loop(self):
        while self._running:
            await asyncio.sleep(PARTIAL_INTERVAL_SEC)
            try:
                async with self._lock:
                    if not self.in_speech:
                        continue
                    seg_len_ms = len(self.seg_buf) // bytes_per_ms()
                    if seg_len_ms < PARTIAL_MIN_MS:
                        continue
                    max_bytes = int(PARTIAL_WINDOW_SEC * SAMPLE_RATE * SAMPLE_WIDTH)
                    audio_bytes = bytes(self.seg_buf[-max_bytes:])
                audio_f32 = pcm16_bytes_to_f32_mono(audio_bytes)
                if audio_f32.size == 0:
                    continue
                text = await run_transcribe(audio_f32)
                text = text.strip()
                if text and text != self._last_partial_sent:
                    await self.safe_send_json({"partial": text})
                    self._last_partial_sent = text
            except Exception:
                continue

    async def safe_send_json(self, obj: dict):
        try:
            await self.ws.send_text(json.dumps(obj))
        except Exception:
            pass

    async def finalize_segment(self, reason: str = "silence"):
        async with self._lock:
            if len(self.seg_buf) // bytes_per_ms() < MIN_SEG_MS:
                self.seg_buf.clear()
                self.in_speech = False
                self._last_partial_sent = ""
                self.seg_start_ms = None
                return
            audio_bytes = bytes(self.seg_buf)
            self.seg_buf.clear()
            self.in_speech = False
            self._last_partial_sent = ""
            self.seg_start_ms = None

        audio_f32 = pcm16_bytes_to_f32_mono(audio_bytes)
        if audio_f32.size == 0:
            return
        text = (await run_transcribe(audio_f32)).strip()
        if text:
            icd_matches = map_icd_codes(text)
            await self.safe_send_json({
                "text": text,
                "icd_mapping": icd_matches
            })

    async def process_incoming_bytes(self, chunk: bytes):
        if not chunk:
            return
        self.recv_buf.extend(chunk)

        fb = frame_bytes_len()
        while len(self.recv_buf) >= fb:
            frame = bytes(self.recv_buf[:fb])
            del self.recv_buf[:fb]

            is_voiced = False
            try:
                is_voiced = self.vad.is_speech(frame, SAMPLE_RATE)
            except Exception:
                is_voiced = False

            now = now_ms()

            if not self.in_speech:
                self.pre_frames.append(frame)
                if START_ON_FIRST_VOICE and is_voiced:
                    self.in_speech = True
                    self.seg_start_ms = now
                    self.seg_buf.extend(b"".join(self.pre_frames))
                    self.seg_buf.extend(frame)
                    self.last_voiced_ms = now
                    self.pre_frames.clear()
            else:
                self.seg_buf.extend(frame)
                if is_voiced:
                    self.last_voiced_ms = now

                if seconds_from_bytes(len(self.seg_buf)) >= MAX_SEG_SEC:
                    await self.finalize_segment(reason="max_length")
                    continue

                if self.last_voiced_ms is not None:
                    silence_ms = now - self.last_voiced_ms
                    if silence_ms >= SILENCE_END_MS:
                        await self.finalize_segment(reason="silence")

# ===========================
# API Endpoints
# ===========================

@app.get("/")
async def root():
    return {
        "message": "Voice-Powered Report Generator",
        "whisper_status": "loaded" if whisper_model else "not loaded",
        "ollama_status": ollama_service.check_connection(),
        "endpoints": {
            "voice": "/ws/transcribe",
            "templates": "/api/templates",
            "generate": "/api/generate-report"
        }
    }

@app.get("/health")
def health():
    return {
        "status": "ok",
        "whisper_model": WHISPER_MODEL,
        "ollama_model": MODEL_NAME,
        "whisper_loaded": whisper_model is not None,
        "sample_rate": SAMPLE_RATE
    }

# WebSocket for Voice Transcription
@app.websocket("/ws/transcribe")
async def ws_transcribe(ws: WebSocket):
    await ws.accept()
    await ws.send_text(json.dumps({
        "type": "ready",
        "sample_rate": SAMPLE_RATE,
        "format": "s16le",
        "channels": CHANNELS
    }))

    session = SessionState(ws)
    await session.start_partial_worker()

    try:
        while True:
            msg = await ws.receive()
            if "bytes" in msg and msg["bytes"] is not None:
                await session.process_incoming_bytes(msg["bytes"])
            else:
                if msg["type"] == "websocket.disconnect":
                    break
    except WebSocketDisconnect:
        pass
    finally:
        await session.stop_partial_worker()
        if session.in_speech and len(session.seg_buf) > 0:
            await session.finalize_segment(reason="close")

# Template Management Endpoints
@app.post("/api/templates")
async def create_template(template: ReportTemplate):
    template.id = str(uuid.uuid4())
    template.created_at = datetime.now()
    templates_storage[template.id] = template
    return template

@app.get("/api/templates")
async def get_templates():
    return list(templates_storage.values())

@app.get("/api/templates/{template_id}")
async def get_template(template_id: str):
    if template_id not in templates_storage:
        raise HTTPException(status_code=404, detail="Template not found")
    return templates_storage[template_id]

@app.delete("/api/templates/{template_id}")
async def delete_template(template_id: str):
    if template_id not in templates_storage:
        raise HTTPException(status_code=404, detail="Template not found")
    del templates_storage[template_id]
    return {"message": "Template deleted successfully"}

# Report Generation Endpoint
@app.post("/api/generate-report")
async def generate_report(request: GenerateReportRequest):
    ollama_status = ollama_service.check_connection()
    if ollama_status["status"] != "success":
        raise HTTPException(
            status_code=503,
            detail=f"Ollama not ready: {ollama_status['message']}"
        )
    
    if request.template_id not in templates_storage:
        raise HTTPException(status_code=404, detail="Template not found")
    
    template = templates_storage[request.template_id]
    
    try:
        parsed_fields = ollama_service.extract_information(
            request.input_text,
            template.fields
        )
        
        return ReportResponse(
            template_name=template.name,
            fields=parsed_fields,
            generated_at=datetime.now(),
            ai_model=MODEL_NAME
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Report generation failed: {str(e)}"
        )

# ===========================
# Main Entry Point
# ===========================

def _grace(*_):
    sys.exit(0)

if __name__ == "__main__":
    signal.signal(signal.SIGINT, _grace)
    uvicorn.run("main_integrated:app", host="0.0.0.0", port=8000, reload=True)