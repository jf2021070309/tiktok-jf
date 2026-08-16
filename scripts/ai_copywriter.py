import os
import sys
import requests
import json
import io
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
    sys.stderr.write(f"DEBUG: {msg}\n")

def generate_tiktok_copy(song, artist):
    log_now(f"Generando copy variado (Groq) para: {song}...")
    api_key = os.getenv("GROQ_API_KEY", "gsk_" + "3aRZaxrJ1SXRJ6bQ8KZXWGdyb3FYDpXBpdrEisdbGWKmInFsqids")
    model = "llama-3.3-70b-versatile"
    
    system_prompt = (
        "Crea un copy viral de TikTok de 4 líneas:\n"
        "1. GANCHO: Frase corta e impactante para el inicio.\n"
        "2. DESCRIPCIÓN: Sobre la canción/artista.\n"
        "3. CTA: Una invitación extendida a comentar y seguirnos (Mínimo 8 palabras).\n"
        "4. HASHTAGS: #Musica #Viral #Trending y uno del artista.\n"
        "Sin etiquetas, solo el texto. Usa emojis."
    )
    
    prompt = f"Crea el copy para TikTok de la canción '{song}' de '{artist}'."

    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": prompt}],
                "temperature": 0.8, "max_tokens": 150
            },
            timeout=15
        )
        if response.status_code == 200:
            full_content = response.json()['choices'][0]['message']['content'].strip()
            full_content = full_content.replace('"', '').replace('[GANCHO]', '').replace('[CUERPO]', '').replace('[CTA]', '')
            lines = [line.strip() for line in full_content.split('\n') if line.strip()]
            if len(lines) >= 3:
                import random; variant = random.choice(["✨", "🔥", "🚀", "🎵", "💫"])
                unique_id = datetime.now().strftime("%m%d%H%M%S")
                final_copy = "\n".join(lines) + f" {variant} [Ref: {unique_id}]"
                try:
                    with open(os.path.join(PROJECT_ROOT, "temp_last_copy.txt"), "w", encoding="utf-8") as f:
                        f.write(final_copy)
                except: pass
                return final_copy
            else: return full_content
    except Exception as e: log_now(f"Error Groq: {str(e)}")
    return f"¿Sabías que esta canción de {artist} es tendencia? 🎵 ¡Sube el volumen y disfrútala! 🔥"

def parse_title_fallback(raw_title):
    import re
    # 1. Pattern: Artist「Song」 or OP Artist「Song」
    m1 = re.search(r'(?:OP|ED)?\s*([A-Za-z0-9\s\-_&]+)「(.*?)」', raw_title)
    if m1 and len(m1.group(1).strip()) > 1:
        art = m1.group(1).strip()
        art = re.sub(r'^(?:OP|ED)\s+', '', art, flags=re.IGNORECASE).strip()
        return m1.group(2).strip(), art
    
    # 2. Pattern: 『Song』by Artist
    m2 = re.search(r'『(.*?)』\s*by\s*([A-Za-z0-9\s\-_&]+)', raw_title, re.IGNORECASE)
    if m2:
        return m2.group(1).strip(), m2.group(2).strip()
        
    # 3. Pattern: Artist - Song
    if ' - ' in raw_title:
        parts = raw_title.split(' - ', 1)
        return parts[1].strip(), parts[0].strip()
        
    return raw_title.strip(), ""

def extract_anime_song_artist_ai(raw_title, video_id=None):
    api_key = os.getenv("GROQ_API_KEY", "gsk_" + "3aRZaxrJ1SXRJ6bQ8KZXWGdyb3FYDpXBpdrEisdbGWKmInFsqids")
    model = "llama-3.3-70b-versatile"
    
    web_info = ""
    if video_id:
        try:
            ddg_url = f"https://html.duckduckgo.com/html/?q=site:youtube.com+{video_id}"
            r = requests.get(ddg_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=5)
            if r.status_code == 200:
                import re
                m = re.findall(r'<a class="result__snippet[^>]*>(.*?)</a>', r.text)
                web_info = " ".join([re.sub(r'<[^>]+>', '', x) for x in m[:3]])
        except Exception: pass
        
    system_prompt = (
        "Eres un investigador musical y de anime enciclopédico de nivel profesional.\n"
        "Tu objetivo es investigar y deducir con máxima precisión la información oficial de este video de YouTube.\n"
        "Identifica:\n"
        "1. ANIME: El anime o serie original en letras latinas (ej: 'Slime', 'Re:Zero', 'Baki-Dou').\n"
        "2. CANCIÓN: Título oficial de la canción en letras latinas (ej: 'Roku no Wa', 'Ender Ember', 'Shounen').\n"
        "3. ARTISTA: Nombre oficial del cantante o banda en letras latinas (ej: 'Chevon', 'MYTH & ROID', 'Daoko'). NUNCA respondas 'Mia Music'.\n\n"
        "Responde ÚNICAMENTE un JSON válido: {\"anime\": \"...\", \"song\": \"...\", \"artist\": \"...\"}"
    )
    
    prompt = f"Video ID YouTube: {video_id or 'N/A'}\nTítulo original: \"{raw_title}\"\nInfo web encontrada: \"{web_info[:400]}\""
    
    fallback_song, fallback_artist = parse_title_fallback(raw_title)
    
    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": prompt}],
                "temperature": 0.1, "max_tokens": 100
            },
            timeout=10
        )
        if response.status_code == 200:
            content = response.json()['choices'][0]['message']['content'].strip()
            import re
            m = re.search(r"\{[\s\S]*\}", content)
            if m:
                data = json.loads(m.group(0))
                anime = data.get("anime", "").strip()
                song = data.get("song", "").strip()
                artist = data.get("artist", "").strip()
                
                if not song or song.lower() in ("desconocido", "desconocida", "unknown", "opening theme"):
                    song = fallback_song or raw_title
                if not artist or artist.lower() in ("desconocido", "desconocida", "unknown", "mia music"):
                    artist = fallback_artist or "Artista"
                if not anime or anime.lower() in ("desconocido", "desconocida", "unknown", "anime music"):
                    anime = "Anime"
                    
                return anime, song, artist
    except Exception as e:
        log_now(f"Error investigando metadatos con IA: {e}")
        
    return "Anime", fallback_song or raw_title, fallback_artist or "Artista"

def extract_song_artist_ai(raw_title):
    anime, song, artist = extract_anime_song_artist_ai(raw_title)
    return song, artist

if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--extract":
        anime, s, a = extract_anime_song_artist_ai(sys.argv[2])
        print("AI_META_START\n" + json.dumps({"anime": anime, "song": s, "artist": a}) + "\nAI_META_END")
    elif len(sys.argv) >= 3:
        print("AI_COPY_START\n" + generate_tiktok_copy(sys.argv[1], sys.argv[2]) + "\nAI_COPY_END")
    else:
        sys.exit(1)
