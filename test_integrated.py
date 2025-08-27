#!/usr/bin/env python3
"""
Test script for Voice-Powered Report Generator
Verifies both Whisper (voice) and Ollama (report generation) are working
"""

import requests
import json
import asyncio
import websockets
import numpy as np
from datetime import datetime

# Configuration
API_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000/ws/transcribe"

def print_header(text):
    print("\n" + "=" * 60)
    print(f"🔍 {text}")
    print("=" * 60)

def print_success(text):
    print(f"✅ {text}")

def print_error(text):
    print(f"❌ {text}")

def print_warning(text):
    print(f"⚠️  {text}")

def print_info(text):
    print(f"📝 {text}")

# Test 1: Check API Server
def test_api_server():
    print_header("Testing API Server")
    
    try:
        response = requests.get(f"{API_URL}/", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print_success("API server is running")
            print_info(f"Message: {data.get('message', 'No message')}")
            
            # Check Whisper status
            whisper_status = data.get('whisper_status', 'unknown')
            if whisper_status == 'loaded':
                print_success("Whisper model is loaded")
            else:
                print_warning(f"Whisper status: {whisper_status}")
            
            # Check Ollama status
            ollama_data = data.get('ollama_status', {})
            if ollama_data.get('status') == 'success':
                print_success(f"Ollama is running with model: {ollama_data.get('model')}")
            else:
                print_warning(f"Ollama: {ollama_data.get('message', 'Not running')}")
                if 'instruction' in ollama_data:
                    print_info(ollama_data['instruction'])
            
            return True
        else:
            print_error(f"API server returned status code: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print_error("Cannot connect to API server")
        print_info("Make sure the server is running: python main_integrated.py")
        return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False

# Test 2: Check Health Endpoint
def test_health():
    print_header("Testing Health Endpoint")
    
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print_success("Health endpoint is working")
            print_info(f"Whisper model: {data.get('whisper_model', 'Unknown')}")
            print_info(f"Ollama model: {data.get('ollama_model', 'Unknown')}")
            print_info(f"Sample rate: {data.get('sample_rate', 'Unknown')} Hz")
            print_info(f"Whisper loaded: {data.get('whisper_loaded', False)}")
            return True
        else:
            print_error(f"Health endpoint returned: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Error checking health: {e}")
        return False

# Test 3: Test WebSocket Connection
async def test_websocket():
    print_header("Testing WebSocket for Voice")
    
    try:
        async with websockets.connect(WS_URL) as websocket:
            # Wait for ready message
            message = await asyncio.wait_for(websocket.recv(), timeout=5)
            data = json.loads(message)
            
            if data.get('type') == 'ready':
                print_success("WebSocket connected successfully")
                print_info(f"Sample rate: {data.get('sample_rate')} Hz")
                print_info(f"Format: {data.get('format')}")
                print_info(f"Channels: {data.get('channels')}")
                
                # Send a small test audio chunk (silence)
                test_audio = np.zeros(1600, dtype=np.int16)  # 0.1 sec of silence
                await websocket.send(test_audio.tobytes())
                print_success("Test audio sent successfully")
                
                return True
            else:
                print_error(f"Unexpected message: {data}")
                return False
                
    except asyncio.TimeoutError:
        print_error("WebSocket connection timeout")
        print_info("Make sure the server is running")
        return False
    except Exception as e:
        print_error(f"WebSocket error: {e}")
        return False

# Test 4: Test Template Management
def test_templates():
    print_header("Testing Template Management")
    
    try:
        # Get templates
        response = requests.get(f"{API_URL}/api/templates")
        if response.status_code == 200:
            templates = response.json()
            print_success(f"Found {len(templates)} templates")
            
            for template in templates[:3]:  # Show first 3
                print_info(f"Template: {template['name']}")
                fields = [f['name'] for f in template['fields']]
                print(f"   Fields: {', '.join(fields)}")
            
            if len(templates) > 0:
                return templates[0]['id']  # Return first template ID for next test
            else:
                # Create a test template
                print_info("Creating test template...")
                test_template = {
                    "name": "Test Medical Report",
                    "fields": [
                        {"name": "Patient name", "value": ""},
                        {"name": "Age", "value": ""},
                        {"name": "Symptoms", "value": ""},
                        {"name": "Diagnosis", "value": ""}
                    ]
                }
                
                response = requests.post(
                    f"{API_URL}/api/templates",
                    json=test_template
                )
                
                if response.status_code == 200:
                    template = response.json()
                    print_success(f"Created template: {template['name']}")
                    return template['id']
                else:
                    print_error("Failed to create template")
                    return None
        else:
            print_error(f"Failed to get templates: {response.status_code}")
            return None
            
    except Exception as e:
        print_error(f"Template error: {e}")
        return None

# Test 5: Test Report Generation
def test_report_generation(template_id):
    print_header("Testing Report Generation")
    
    if not template_id:
        print_warning("No template ID provided, skipping test")
        return False
    
    test_input = """
    John Doe, 45 years old, complains of severe headache and fever. 
    Blood pressure 150/90. History of hypertension. 
    Possible migraine with hypertensive crisis.
    """
    
    print_info(f"Test input: {test_input[:50]}...")
    
    try:
        response = requests.post(
            f"{API_URL}/api/generate-report",
            json={
                "template_id": template_id,
                "input_text": test_input
            },
            timeout=30
        )
        
        if response.status_code == 200:
            report = response.json()
            print_success("Report generated successfully!")
            print_info(f"Template used: {report['template_name']}")
            print_info("Extracted fields:")
            
            for field in report['fields']:
                if field['value']:
                    print(f"   ✓ {field['name']}: {field['value']}")
                else:
                    print(f"   ✗ {field['name']}: (empty)")
            
            return True
        else:
            error_detail = response.json().get('detail', 'Unknown error')
            print_error(f"Report generation failed: {error_detail}")
            
            if 'Ollama not ready' in error_detail:
                print_info("Make sure Ollama is running: ollama serve")
                print_info("And you have a model: ollama pull mistral")
            
            return False
            
    except requests.exceptions.Timeout:
        print_error("Report generation timeout (30s)")
        print_info("This might happen if Ollama is downloading a model")
        return False
    except Exception as e:
        print_error(f"Report generation error: {e}")
        return False

# Test 6: Check Whisper Model
def test_whisper_model():
    print_header("Testing Whisper Model")
    
    try:
        # Try to import faster_whisper to check if it's installed
        import faster_whisper
        print_success("faster_whisper package is installed")
        
        # Check if model files exist (they download on first run)
        import os
        home = os.path.expanduser("~")
        model_path = os.path.join(home, ".cache", "huggingface")
        
        if os.path.exists(model_path):
            print_success("Whisper model cache directory exists")
        else:
            print_warning("Whisper models will download on first use")
            print_info("This may take a few minutes depending on model size")
        
        return True
        
    except ImportError:
        print_error("faster_whisper not installed")
        print_info("Run: pip install faster-whisper")
        return False
    except Exception as e:
        print_error(f"Error checking Whisper: {e}")
        return False

# Test 7: Check Ollama
def test_ollama():
    print_header("Testing Ollama Installation")
    
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            data = response.json()
            models = data.get('models', [])
            
            if models:
                print_success(f"Ollama is running with {len(models)} models")
                for model in models:
                    name = model.get('name', 'unknown').split(':')[0]
                    size = model.get('size', 0) / (1024**3)  # Convert to GB
                    print_info(f"Model: {name} ({size:.1f} GB)")
            else:
                print_warning("Ollama is running but no models installed")
                print_info("Install a model: ollama pull mistral")
            
            return True
        else:
            print_error(f"Ollama API returned: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print_error("Cannot connect to Ollama")
        print_info("Start Ollama: ollama serve")
        return False
    except Exception as e:
        print_error(f"Error checking Ollama: {e}")
        return False

# Main test runner
async def run_all_tests():
    print("\n" + "🚀 VOICE-POWERED REPORT GENERATOR - SYSTEM TEST 🚀")
    print("=" * 60)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    tests_passed = 0
    tests_total = 7
    
    # Run tests
    if test_api_server():
        tests_passed += 1
    
    if test_health():
        tests_passed += 1
    
    if await test_websocket():
        tests_passed += 1
    
    template_id = test_templates()
    if template_id:
        tests_passed += 1
    
    if test_report_generation(template_id):
        tests_passed += 1
    
    if test_whisper_model():
        tests_passed += 1
    
    if test_ollama():
        tests_passed += 1
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    print(f"Tests passed: {tests_passed}/{tests_total}")
    
    if tests_passed == tests_total:
        print_success("All systems operational! 🎉")
        print_info("Open index_integrated.html in your browser to start")
    elif tests_passed >= 5:
        print_warning("Most systems working, check warnings above")
    else:
        print_error("Several issues detected, please check errors above")
    
    print("\n💡 Quick Fixes:")
    if tests_passed < tests_total:
        print("1. Start the server: python main_integrated.py")
        print("2. Start Ollama: ollama serve")
        print("3. Install a model: ollama pull mistral")
        print("4. Check dependencies: pip install -r requirements_integrated.txt")

if __name__ == "__main__":
    asyncio.run(run_all_tests())