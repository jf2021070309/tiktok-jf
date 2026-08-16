import os
import sys
import time
import json
import requests
import subprocess
import io

if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
if sys.stderr.encoding != 'utf-8':
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

BOT_TOKEN = "8726608494:AAGxhNZA2efQonN6xbPD1ZjeX_MSoOcyG1Q"
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"
BASE_DIR = r"C:\Users\Jaimeelias\Documents\Proyectos\tiktok-jf"
OFFSET_FILE = os.path.join(BASE_DIR, "tg_runner_offset.txt")
LOG_FILE = os.path.join(BASE_DIR, "process.log")
ZERNIO_TOKEN = os.getenv("ZERNIO_TOKEN", "sk_" + "23bd43a6fae1502b769860fde0cd7a7883a064c05b34d8e7f0b0c425d119a637")
TIKTOK_ACCOUNT_ID = "69ed05e1a7c0140d9a01fae7"

def log_now(msg):
    time_str = time.strftime("%H:%M:%S")
    line = f"[{time_str}] {msg}\n"
    print(line.strip(), flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line)
    except: pass

def send_tg(chat_id, text):
    try:
        res = requests.post(f"{API_URL}/sendMessage", json={
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "Markdown"
        }, timeout=10).json()
        
        if not res.get("ok"):
            # Reintentar sin parse_mode si Telegram falla al parsear Markdown
            requests.post(f"{API_URL}/sendMessage", json={
                "chat_id": chat_id,
                "text": text
            }, timeout=10)
    except Exception as e:
        log_now(f"Error enviando mensaje TG: {e}")

def get_offset():
    if os.path.exists(OFFSET_FILE):
        try:
            with open(OFFSET_FILE, "r", encoding="utf-8") as f:
                val = f.read().strip()
                if val: return int(val)
        except: pass
    return 0

def save_offset(offset):
    try:
        with open(OFFSET_FILE, "w", encoding="utf-8") as f:
            f.write(str(offset))
    except: pass

def process_video_pipeline(full_url, chat_id, user_name, custom_title=None):
    log_now(f"🚀 Procesando link: {full_url} para {user_name}")
    send_tg(chat_id, "✅ *¡Link recibido!*\n\n🎬 Procesando video con IA y FFmpeg (Logo Mia Music)...\n⏳ ~2 minutos. Te aviso apenas se publique en TikTok. 🚀")
    
    import re
    match = re.search(r"(?:youtu\.be\/|v\/|u\/\w\/|embed\/|watch\?v=|&v=|\/shorts\/)([^#&?]{11})", full_url)
    if not match:
        send_tg(chat_id, "❌ No se pudo extraer el ID del video de YouTube.")
        return
    video_id = match.group(1)
    
    title = "Canción"
    if custom_title and len(custom_title) > 5:
        title = custom_title
    else:
        try:
            r_meta = requests.get(f"https://www.youtube.com/oembed?url={full_url}&format=json", timeout=10).json()
            title = r_meta.get("title", title)
        except: pass
    
    artist = "Mia Music"
    song = title
    anime = ""
    try:
        from scripts.ai_copywriter import extract_anime_song_artist_ai
        ai_anime, ai_s, ai_a = extract_anime_song_artist_ai(title)
        if ai_anime: anime = ai_anime
        if ai_s: song = ai_s
        if ai_a: artist = ai_a
    except Exception as e:
        if " - " in title:
            parts = title.split(" - ", 1)
            artist, song = parts[0].strip(), parts[1].strip()
        
    log_now(f"🌸 Anime: {anime} | 🎵 Canción: {song} | 🎤 Artista: {artist}")
    
    # 1. AI Copywriter (Groq)
    script_copy = os.path.join(BASE_DIR, "scripts", "ai_copywriter.py")
    r_copy = subprocess.run([sys.executable, script_copy, song, artist, ""], capture_output=True, text=True, encoding="utf-8", errors="replace")
    out_copy = r_copy.stdout or ""
    
    tiktok_copy = f"🎵 {song} - {artist}"
    match_c = re.search(r"AI_COPY_START\s+([\s\S]+?)\s+AI_COPY_END", out_copy)
    if match_c and match_c.group(1):
        tiktok_copy = match_c.group(1).strip()
        
    log_now(f"📝 Copy Groq generado: {tiktok_copy[:60]}...")
    
    # 2. AI Voiceover
    script_voice = os.path.join(BASE_DIR, "scripts", "ai_voiceover.py")
    texto_intro = tiktok_copy.split("\n")[0] if tiktok_copy else "Sube el volumen y disfruta"
    out_intro = f"loc_intro_{int(time.time())}.mp3"
    r_voice = subprocess.run([sys.executable, script_voice, texto_intro, out_intro], capture_output=True, text=True, encoding="utf-8", errors="replace")
    out_voice = r_voice.stdout or ""
    
    match_v = re.search(r"VOICEOVER_START\s+([\s\S]+?)\s+VOICEOVER_END", out_voice)
    voiceover_path = match_v.group(1).strip() if match_v else None
    
    # 3. Render Video (FFmpeg + logo mia music.png)
    script_render = os.path.join(BASE_DIR, "scripts", "render_video.py")
    r_render = subprocess.run([sys.executable, script_render, video_id, song, artist, tiktok_copy, voiceover_path or "", ""], capture_output=True, text=True, encoding="utf-8", errors="replace")
    out_render = r_render.stdout or ""
    
    match_r = re.search(r"FINAL_URL:(.+)", out_render)
    if not match_r:
        log_now(f"❌ Error en render FFmpeg: {out_render[:200]}")
        send_tg(chat_id, "❌ Ocurrió un error al renderizar el video con FFmpeg.")
        return
        
    local_video_path = match_r.group(1).strip()
    log_now(f"🎬 Video renderizado local: {local_video_path}")
    
    # 4. Servidor Local + Túnel Cloudflare para streaming MP4 real (Content-Type: video/mp4)
    public_url = None
    filename = os.path.basename(local_video_path)
    
    # 1. Intentar subir a Catbox (CDN permanente/rápido con cabecera pura Content-Type: video/mp4)
    try:
        with open(local_video_path, "rb") as f:
            r = requests.post("https://catbox.moe/user/api.php", data={"reqtype": "fileupload"}, files={"fileToUpload": f}, timeout=120)
            if r.status_code == 200 and r.text.startswith("http"):
                public_url = r.text.strip()
    except Exception as e:
        log_now(f"Error subiendo a Catbox: {e}")
        
    # 2. Fallback a tmpfiles.org
    if not public_url:
        try:
            with open(local_video_path, "rb") as f:
                up_res = requests.post("https://tmpfiles.org/api/v1/upload", files={"file": f}, timeout=120).json()
                if up_res.get("data", {}).get("url"):
                    public_url = up_res["data"]["url"].replace("tmpfiles.org/", "tmpfiles.org/dl/")
        except Exception as e:
            log_now(f"Error subiendo a tmpfiles: {e}")
        
    # 2. Fallback a Túnel Cloudflare si tmpfiles falla
    if not public_url:
        try:
            requests.get("http://localhost:8090/", timeout=2)
        except:
            out_dir = os.path.join(BASE_DIR, "output_videos")
            subprocess.Popen(["python", "-m", "http.server", "8090", "--directory", out_dir], shell=True)
            time.sleep(1)
            
        cf_log = os.path.join(BASE_DIR, "cf_tunnel.log")
        tunnel_url = None
        if os.path.exists(cf_log):
            try:
                with open(cf_log, "r", encoding="utf-8", errors="ignore") as f:
                    m = re.findall(r"https:\/\/[a-zA-Z0-9-]+\.trycloudflare\.com", f.read())
                    if m: tunnel_url = m[-1]
            except: pass
            
        if not tunnel_url:
            subprocess.Popen("npx -y cloudflared tunnel --url http://localhost:8090 > cf_tunnel.log 2>&1", shell=True)
            start = time.time()
            while time.time() - start < 12:
                time.sleep(1)
                if os.path.exists(cf_log):
                    try:
                        with open(cf_log, "r", encoding="utf-8", errors="ignore") as f:
                            m = re.findall(r"https:\/\/[a-zA-Z0-9-]+\.trycloudflare\.com", f.read())
                            if m:
                                tunnel_url = m[-1]
                                break
                    except: pass
                    
        if tunnel_url:
            public_url = f"{tunnel_url}/{filename}"
        
    if not public_url:
        send_tg(chat_id, "❌ Error al generar URL pública para el video.")
        return
        
    log_now(f"🌐 URL pública del video: {public_url}")
    
    # 5. Publicación en Zernio (TikTok)
    zernio_payload = {
        "publishNow": True,
        "content": tiktok_copy,
        "platforms": [
            {"platform": "tiktok", "accountId": TIKTOK_ACCOUNT_ID}
        ],
        "mediaItems": [
            {"url": public_url, "type": "video"}
        ]
    }
    
    headers = {
        "Authorization": f"Bearer {ZERNIO_TOKEN}",
        "Content-Type": "application/json"
    }
    
    z_res = requests.post("https://zernio.com/api/v1/posts", json=zernio_payload, headers=headers, timeout=30)
    log_now(f"🚀 Zernio Response: {z_res.status_code} | {z_res.text}")
    
    send_tg(chat_id, f"✅ *¡Video listo y publicado en TikTok!* 🎶\n\n🌸 *Anime:* {anime or 'Anime'}\n🎵 *Canción:* {song}\n🎤 *Artista:* {artist}\n\n📝 *Copy:* {tiktok_copy[:100]}...\n\n🔗 *Enlace del Video:* {public_url}\n\n🚀 Publicado en tu TikTok (Mia Music)")

PID_FILE = os.path.join(BASE_DIR, "tg_runner.pid")

def check_singleton():
    current_pid = os.getpid()
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r") as f:
                old_pid = int(f.read().strip())
            if old_pid != current_pid:
                r = subprocess.run(f'tasklist /FI "PID eq {old_pid}"', capture_output=True, text=True, shell=True)
                if str(old_pid) in r.stdout:
                    log_now(f"⚠️ Instancia anterior PID {old_pid} activa. Abortando nueva instancia PID {current_pid}.")
                    sys.exit(0)
        except Exception: pass
    try:
        with open(PID_FILE, "w") as f:
            f.write(str(current_pid))
    except Exception: pass

def run_bot():
    check_singleton()
    log_now("🤖 Servidor de Telegram @PubliJF_bot escuchando en segundo plano (Nativo)...")
    try: requests.post(f"{API_URL}/deleteWebhook", timeout=5)
    except: pass
    
    offset = get_offset()
    
    while True:
        try:
            r = requests.get(f"{API_URL}/getUpdates", params={"offset": offset, "timeout": 10}, timeout=15).json()
            if r.get("ok") and r.get("result"):
                for upd in r["result"]:
                    offset = upd["update_id"] + 1
                    save_offset(offset)
                    
                    msg = upd.get("message") or {}
                    raw_text = (msg.get("text") or "").strip()
                    chat_id = msg.get("chat", {}).get("id")
                    user_name = msg.get("from", {}).get("first_name", "Usuario")
                    
                    if not chat_id or not raw_text:
                        continue
                        
                    if raw_text in ("/start", "/help", "start"):
                        send_tg(chat_id, "🎸 *¡Bienvenido!*\n\nEnvíame un link de YouTube (y opcionalmente el nombre del tema) para generar y publicar tu video en TikTok automáticamente. 🚀\n\nEjemplo:\nhttps://youtu.be/zvIS6EIkXx8 Slime Season 4 - TACTIC by Daoko")
                        continue
                        
                    if "youtu" in raw_text.lower():
                        try:
                            import re
                            link_m = re.search(r"https?:\/\/[^\s]+", raw_text)
                            full_url = link_m.group(0) if link_m else raw_text
                            custom_t = raw_text.replace(full_url, "").strip()
                            process_video_pipeline(full_url, chat_id, user_name, custom_title=custom_t)
                        except Exception as ex_pipe:
                            log_now(f"Error en pipeline: {ex_pipe}")
                    else:
                        send_tg(chat_id, "💡 *Tip:* Puedes enviarme un enlace de YouTube solo, o junto con el nombre del tema asi:\n\n`https://youtu.be/... That Time I Got Reincarnated as a Slime Season 4 Part 2 - Opening FULL \"TACTIC\" by Daoko`")
                        
                        
        except Exception as e:
            log_now(f"Error en bucle principal: {e}")
            time.sleep(3)
        time.sleep(1)

if __name__ == "__main__":
    run_bot()
