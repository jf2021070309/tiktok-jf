import subprocess
import sys
import os
import io
from pathlib import Path
from datetime import datetime

# Forzar UTF-8 en Windows para evitar errores con Emojis
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
if sys.stderr.encoding != 'utf-8':
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LOG_FILE = os.path.join(PROJECT_ROOT, "process.log")

def log_now(msg):
    time_str = datetime.now().strftime("%H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{time_str}] {msg}\n")
    print(f"DEBUG: {msg}")

def escape_ffmpeg_path(p):
    return Path(p).resolve().as_posix().replace(":", "\\:")

def add_outro(input_video, voiceover_audio, output_video):
    logo = os.path.join(PROJECT_ROOT, "assets", "logo mia music.png")
    if not os.path.exists(logo): logo = os.path.join(PROJECT_ROOT, "assets", "logo_radio_xero.png")
    if not os.path.exists(logo): logo = os.path.join(PROJECT_ROOT, "assets", "logo.png")
    qr_code = os.path.join(PROJECT_ROOT, "assets", "qr.jpeg")
    
    font_p = r"C:/Windows/Fonts/segoeuib.ttf"
    font_arg = f"fontfile='{escape_ffmpeg_path(font_p)}'" if os.path.exists(font_p) else "font='Arial'"
    
    # Filtro complejo para concatenar y hacer el ducking
    filter_complex = (
        # Preparar video principal
        f"[0:v]fps=30,format=yuv420p,split[v_main][v_for_last];"
        
        # Preparar Outro: tomar último frame, congelar 5s, desenfocar y poner logo + QR
        f"[v_for_last]trim=start=49:end=50,setpts=PTS-STARTPTS,loop=loop=150:size=1:start=0,fps=30,format=yuv420p,"
        f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:20[outro_bg];"
        f"[1:v]scale=900:-1[logo_med];"
        f"[3:v]scale=650:-1[qr_resized];"
        f"[outro_bg][logo_med]overlay=(W-w)/2:180[outro_v1];"
        f"[outro_v1][qr_resized]overlay=(W-w)/2:650[outro_v2];"
        f"[outro_v2]drawtext={font_arg}:text='Escanea este QR y escucha la radio en Vivo':fontcolor=white:fontsize=42:x=(w-text_w)/2:y=1350:shadowcolor=black@0.8:shadowx=2:shadowy=2[outro_v];"
        
        # Concatenar videos
        f"[v_main][outro_v]concat=n=2:v=1:a=0[v_final];"
        
        # Audio: Normalizar y mezclar
        f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,volume='if(gt(t,49.5), 0.15, 1)':eval=frame[a_ducked];"
        f"[2:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay=50000|50000[a_voice];"
        f"[a_ducked][a_voice]amix=inputs=2:duration=longest[a_final]"
    )

    # Validar audio de locución
    has_voice = voiceover_audio not in ["null", "None", ""] and os.path.exists(voiceover_audio)
    voice_input = ['-i', voiceover_audio] if has_voice else ['-f', 'lavfi', '-t', '5', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100']

    cmd = [
        'ffmpeg', '-y',
        '-i', input_video,
        '-i', logo,
    ]
    cmd += voice_input
    cmd += [
        '-i', qr_code,
        '-filter_complex', filter_complex,
        '-map', '[v_final]',
        '-map', '[a_final]',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22',
        output_video
    ]

    log_now(f"Añadiendo Outro de 5s a {input_video}...")
    subprocess.run(cmd, check=True)

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Uso: python add_outro.py input_video.mp4 voiceover.mp3 output_video.mp4")
        sys.exit(1)
    
    add_outro(sys.argv[1], sys.argv[2], sys.argv[3])
    print(f"SUCCESS|{sys.argv[3]}")
