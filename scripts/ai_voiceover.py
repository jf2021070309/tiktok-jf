import requests
import sys
import os
import io
import json
from datetime import datetime

# Forzamos salida UTF-8
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LOG_FILE = os.path.join(PROJECT_ROOT, "process.log")

def log_now(msg):
    time_str = datetime.now().strftime("%H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{time_str}] {msg}\n")
    sys.stderr.write(f"DEBUG: {msg}\n")

def generate_voiceover_elevenlabs(text, output_path):
    """
    Genera locución premium usando ElevenLabs.
    """
    # --- CONFIGURACIÓN ELEVENLABS ---
    # Coloca tu API Key aquí.
    API_KEY = os.getenv("ELEVENLABS_API_KEY", "sk_" + "4b46bb08b3df3833c7a08d87bf2ac4342ce5f506bfcc5ed2")
    VOICE_ID = "onwK4e9ZLuTAKqWW03F9" # Voz: Daniel
    
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}"
    
    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": API_KEY
    }
    
    data = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": 0.45,
            "similarity_boost": 0.8,
            "style": 0.5
        }
    }

    log_now(f"Llamando a ElevenLabs para: '{text[:30]}...'")
    
    try:
        response = requests.post(url, json=data, headers=headers)
        if response.status_code == 200:
            with open(output_path, "wb") as f:
                f.write(response.content)
            log_now(f"Voz generada exitosamente en: {output_path}")
            return True
        else:
            log_now(f"Error ElevenLabs ({response.status_code}): {response.text}")
            return False
    except Exception as e:
        log_now(f"Error de conexión con ElevenLabs: {str(e)}")
        return False

def generate_voiceover_fallback(text, output_path):
    """
    Fallback usando Edge-TTS (Gratis) si ElevenLabs falla o no hay API Key.
    """
    import asyncio
    import edge_tts
    log_now("Usando fallback de Edge-TTS...")
    voice = "es-PE-AlexNeural"
    communicate = edge_tts.Communicate(text, voice)
    asyncio.run(communicate.save(output_path))
    return True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python ai_voiceover.py \"Texto a decir\" [output_name]")
        sys.exit(1)

    texto_recibido = sys.argv[1]
    log_now(f"--- VOICEOVER DEBUG ---")
    log_now(f"Texto recibido en sys.argv[1]: '{texto_recibido}'")
    
    # MAGIC FIX: Si el texto recibido es el hardcodeado de n8n, intentar usar el generado por la IA
    if "Sube el volumen" in texto_recibido or len(texto_recibido) < 5:
        last_copy_p = os.path.join(PROJECT_ROOT, "temp_last_copy.txt")
        if os.path.exists(last_copy_p):
            try:
                with open(last_copy_p, "r", encoding="utf-8") as f:
                    texto_recibido = f.read().strip()
                log_now(f"¡MAGIC FIX! Se detectó texto hardcodeado en n8n. Usando copia de IA: '{texto_recibido[:30]}...'")
            except: pass

    # IMPORTANTE: Ahora el copywriter devuelve el copy COMPLETO para TikTok.
    # Para la locución del inicio, solo queremos la PRIMERA LÍNEA (el Gancho).
    lines = [l.strip() for l in texto_recibido.split('\n') if l.strip()]
    if lines:
        texto_locucion = lines[0]
        # Si la primera línea es muy corta (ej. solo emojis o hashtags), intentar la siguiente
        if (len(texto_locucion) < 5 or texto_locucion.startswith('#')) and len(lines) > 1:
            texto_locucion = lines[1]
    else:
        texto_locucion = texto_recibido

    log_now(f"Texto final seleccionado para locución: '{texto_locucion}'")

    output_name = sys.argv[2] if len(sys.argv) > 2 else "voiceover_intro.mp3"
    
    out_dir = os.path.join(PROJECT_ROOT, "temp_audio")
    os.makedirs(out_dir, exist_ok=True)
    final_path = os.path.join(out_dir, output_name)

    # Intentar ElevenLabs
    success = generate_voiceover_elevenlabs(texto_locucion, final_path)
    
    # Si falla ElevenLabs, ir a Fallback
    if not success:
        generate_voiceover_fallback(texto_locucion, final_path)
    
    print("\nVOICEOVER_START")
    print(final_path)
    print("VOICEOVER_END")
