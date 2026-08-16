import subprocess
import sys
import os
import glob
import re
import time
import json
import unicodedata
from pathlib import Path
import io
from datetime import datetime

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LOG_FILE = os.path.join(PROJECT_ROOT, "process.log")

def log_now(msg):
    time_str = datetime.now().strftime("%H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{time_str}] {msg}\n")
    sys.stderr.write(f"DEBUG: {msg}\n")

def run_ffmpeg(cmd, label="FFmpeg"):
    log_now(f"Ejecutando {label}...")
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        log_now(f"ERROR en {label}: {result.stderr}")
        raise Exception(f"{label} failed: {result.stderr}")
    return result

if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
if sys.stderr.encoding != 'utf-8':
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def cleanup_temp(video_id):
    for f in glob.glob(os.path.join(PROJECT_ROOT, f"temp_{video_id}*")):
        try: os.remove(f)
        except: pass

def escape_ffmpeg_path(p):
    return Path(p).resolve().as_posix().replace(":", "\\:")

def get_best_start_time(video_id):
    ytdlp_exe = 'yt-dlp.exe' if os.name == 'nt' else 'yt-dlp'
    ytdlp_dir = 'Scripts' if os.name == 'nt' else 'bin'
    ytdlp = os.path.join(PROJECT_ROOT, '.venv', ytdlp_dir, ytdlp_exe)
    if not os.path.exists(ytdlp): ytdlp = 'yt-dlp'
    cookies_path = os.path.join(PROJECT_ROOT, 'cookies.txt')
    
    client_configs = [
        (True, ['--extractor-args', 'youtube:player-client=web_embedded,web,tv']),
        (False, ['--extractor-args', 'youtube:player-client=ios,tv']),
        (False, ['--extractor-args', 'youtube:player-client=default,-android_sdkless']),
        (True, ['--extractor-args', 'youtube:player-client=default,-android_sdkless']),
        (False, []),
        (True, [])
    ]
    
    for use_cookies, config in client_configs:
        try:
            cmd = [ytdlp, '-j']
            if use_cookies and os.path.exists(cookies_path):
                cmd += ['--cookies', cookies_path]
            cmd += config + ['--remote-components', 'ejs:github', f'https://www.youtube.com/watch?v={video_id}']
            res = subprocess.run(cmd, capture_output=True, text=True, check=True)
            data = json.loads(res.stdout); heatmap = data.get('heatmap')
            if not heatmap: return 0
            dur = data.get('duration', 0); best_t, max_v = 0, -1
            for p in heatmap:
                st, v = p.get('start_time', 0), p.get('value', 0)
                if st > (dur*0.1) and v > max_v: max_v, best_t = v, st
            return int(best_t) if best_t < dur - 50 else max(0, int(dur - 50))
        except Exception as e:
            log_now(f"Intento de heatmap con config {config} (cookies={use_cookies}) falló: {e}")
            continue
    return 0

def download_via_cobalt(video_id):
    url = f'https://www.youtube.com/watch?v={video_id}'
    log_now(f"Intentando descargar vía Cobalt API para el video {video_id}...")
    
    # Fallback list of known working API instances (not frontend domains)
    instances = [
        "https://nuko-c.meowing.de",
        "https://api.cobalt.blackcat.sweeux.org",
        "https://api.qwkuns.me",
        "https://cobalt.omega.wolfy.love",
        "https://dog.kittycat.boo",
        "https://apicobalt.mgytr.top",
        "https://rue-cobalt.xenon.zone"
    ]
    
    import urllib.request
    import urllib.error
    import json
    
    # Try to fetch the latest working API instances from cobalt.directory
    try:
        req_dir = urllib.request.Request(
            "https://cobalt.directory/api/working?type=api",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        )
        with urllib.request.urlopen(req_dir, timeout=8) as resp:
            dir_data = json.loads(resp.read().decode('utf-8'))
            yt_list = dir_data.get("data", {}).get("youtube", [])
            if yt_list:
                # Prioritize dynamically fetched instances, keeping fallbacks at the end
                instances = yt_list + [inst for inst in instances if inst not in yt_list]
                log_now(f"Obtenidas {len(yt_list)} instancias activas desde cobalt.directory.")
    except Exception as ed:
        log_now(f"No se pudo obtener la lista dinámica de cobalt.directory ({ed}), usando fallbacks.")
    
    payload = {
        "url": url,
        "videoQuality": "720"
    }
    
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    for base_url in instances:
        api_url = base_url if base_url.endswith('/') else f"{base_url}/"
        try:
            log_now(f"Probando API de Cobalt: {api_url}")
            req = urllib.request.Request(
                api_url, 
                data=json.dumps(payload).encode('utf-8'), 
                headers=headers,
                method='POST'
            )
            with urllib.request.urlopen(req, timeout=25) as response:
                res_data = json.loads(response.read().decode('utf-8'))
                status = res_data.get('status')
                stream_url = res_data.get('url')
                if stream_url:
                    log_now(f"¡URL de descarga obtenida de Cobalt ({status})! Descargando stream...")
                    output_file = os.path.join(PROJECT_ROOT, f"temp_{video_id}.mp4")
                    if os.path.exists(output_file):
                        try: os.remove(output_file)
                        except: pass
                    
                    urllib.request.urlretrieve(stream_url, output_file)
                    if os.path.exists(output_file) and os.path.getsize(output_file) > 1000000:
                        log_now(f"Descarga exitosa de Cobalt: {output_file}")
                        return output_file
                    else:
                        log_now(f"Archivo descargado vacío o corrupto desde Cobalt.")
                else:
                    log_now(f"La instancia no devolvió URL de stream: {res_data}")
        except urllib.error.HTTPError as e:
            try:
                err_body = e.read().decode('utf-8')
                log_now(f"Error HTTP {e.code} con instancia Cobalt {api_url}: {err_body}")
            except:
                log_now(f"Error HTTP {e.code} con instancia Cobalt {api_url}")
        except Exception as e:
            log_now(f"Error con instancia Cobalt {api_url}: {e}")
            continue
            
    return None

def download_youtube_video(video_id):
    cleanup_temp(video_id)
    ytdlp_exe = 'yt-dlp.exe' if os.name == 'nt' else 'yt-dlp'
    ytdlp_dir = 'Scripts' if os.name == 'nt' else 'bin'
    ytdlp = os.path.join(PROJECT_ROOT, '.venv', ytdlp_dir, ytdlp_exe)
    if not os.path.exists(ytdlp): ytdlp = 'yt-dlp'
    url = f'https://www.youtube.com/watch?v={video_id}'
    cookies_path = os.path.join(PROJECT_ROOT, 'cookies.txt')
    log_now(f"Descargando video {video_id}...")
    
    client_configs = [
        (True, ['--extractor-args', 'youtube:player-client=web_embedded,web,tv']),
        (False, ['--extractor-args', 'youtube:player-client=ios,tv']),
        (False, ['--extractor-args', 'youtube:player-client=default,-android_sdkless']),
        (True, ['--extractor-args', 'youtube:player-client=default,-android_sdkless']),
        (False, []),
        (True, [])
    ]
    
    last_err = ""
    for use_cookies, config in client_configs:
        try:
            cmd_v = [ytdlp, '-f', 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best', '-o', os.path.join(PROJECT_ROOT, f'temp_{video_id}.%(ext)s'), '--merge-output-format', 'mp4']
            if use_cookies and os.path.exists(cookies_path):
                cmd_v += ['--cookies', cookies_path]
            cmd_v += config + ['--remote-components', 'ejs:github', url]
            
            res = subprocess.run(cmd_v, capture_output=True, text=True)
            if res.returncode == 0:
                v_path = os.path.join(PROJECT_ROOT, f"temp_{video_id}.mp4")
                if os.path.exists(v_path): return v_path
                found = glob.glob(os.path.join(PROJECT_ROOT, f"temp_{video_id}.*"))
                if found: return found[0]
            else:
                last_err = res.stderr
                log_now(f"Intento de descarga con config {config} (cookies={use_cookies}) falló: {res.stderr}")
        except Exception as e:
            last_err = str(e)
            log_now(f"Excepción en intento de descarga {config} (cookies={use_cookies}): {e}")
            
    log_now(f"Error yt-dlp final: {last_err}")
    
    # Fallback to Cobalt API download
    cobalt_res = download_via_cobalt(video_id)
    if cobalt_res:
        return cobalt_res
        
    return None

def render_video(video_id, song_title, artist_name, external_copy=None, intro_path=None, *args):
    log_now(f"--- Render (Clip Musical): {song_title} ---")
    
    anime_name = ""
    try:
        try:
            from ai_copywriter import extract_anime_song_artist_ai
        except ImportError:
            from scripts.ai_copywriter import extract_anime_song_artist_ai
        ai_anime, ai_s, ai_a = extract_anime_song_artist_ai(song_title, video_id=video_id)
        if ai_anime: anime_name = ai_anime
        if ai_s: song_title = ai_s
        if ai_a and artist_name in ("Artista", "Radio Xero", "Desconocido", "", "None"):
            artist_name = ai_a
    except Exception as e:
        log_now(f"AI meta fallback: {e}")

    out_dir = os.path.join(PROJECT_ROOT, 'output_videos'); os.makedirs(out_dir, exist_ok=True)
    raw_safe = "".join([c for c in song_title if c.isalnum() or c in (' ', '-', '_')]).strip()
    clean_safe = re.sub(r'[^a-zA-Z0-9_-]', '_', raw_safe).strip('_')
    if not clean_safe and anime_name:
        clean_safe = re.sub(r'[^a-zA-Z0-9_-]', '_', anime_name).strip('_')
    safe_name = clean_safe if clean_safe else f"Track_{video_id}"
    output_path = os.path.join(out_dir, f"Video_{safe_name}.mp4")
    
    best_t = get_best_start_time(video_id)
    import random; offset = random.uniform(-2.0, 2.0); best_t = max(0, best_t + offset)
    
    input_v = download_youtube_video(video_id)
    if not input_v: raise Exception(f"Download failed for ID {video_id}")
    
    tk_copy = external_copy if (external_copy and external_copy != "None") else f"🎵 {song_title} - {artist_name} 🔥"
    logo = os.path.join(PROJECT_ROOT, 'assets', 'logo mia music.png')
    if not os.path.exists(logo): logo = os.path.join(PROJECT_ROOT, 'assets', 'logo_radio_xero.png')
    if not os.path.exists(logo): logo = os.path.join(PROJECT_ROOT, 'assets', 'logo.png')
    
    if os.name == 'nt':
        font_p = r"C:/Windows/Fonts/segoeuib.ttf"
    else:
        font_p = os.path.join(PROJECT_ROOT, 'assets', 'fonts', 'segoeuib.ttf')
        
    drawtext_f = f"fontfile='{escape_ffmpeg_path(font_p)}'" if os.path.exists(font_p) else "font='Arial'"
    
    def clean_f(t):
        if not t: return ""
        t = unicodedata.normalize('NFKD', t).encode('ASCII', 'ignore').decode('utf-8')
        t = re.sub(r'\(Official.*?\)|\[Official.*?\]|Official Video|Video Oficial|Lyric Video|Letra', '', t, flags=re.IGNORECASE)
        return t.replace('\\', '\\\\').replace(':', '\\:').replace(',', '\\,').replace("'", "").strip()

    c_anime = clean_f(anime_name) if anime_name else "Anime Music"
    c_song, c_artist = clean_f(song_title), clean_f(artist_name)
    display_artist = "Mia Music" if (not c_artist or c_artist.lower() in ("radio xero", "desconocido", "none")) else c_artist
    
    COMMENTS = ["¡Súbele el volumen!", "¡Mia Music!", "¡Pura energía!", "¡Esto es un hit!", "¡Me encanta!"]
    sel = random.sample(COMMENTS, 2)
    sp_str = (f"drawtext={drawtext_f}:text='{clean_f(sel[0])}':fontcolor=white:alpha='if(between(t\\,7\\,12)\\,1\\,0)':fontsize=40:box=1:boxcolor=black@0.5:boxborderw=15:x=60:y=950:enable='between(t\\,7\\,12)',"
              f"drawtext={drawtext_f}:text='{clean_f(sel[1])}':fontcolor=white:alpha='if(between(t\\,25\\,30)\\,1\\,0)':fontsize=40:box=1:boxcolor=black@0.5:boxborderw=15:x=60:y=950:enable='between(t\\,25\\,30)'")
    
    # Formatear Canción, Artista y Anime con tipografía estilo Reproductor de Música
    import textwrap
    disp_song = c_song[:28] + "..." if len(c_song) > 28 else c_song
    disp_art = display_artist[:28] + "..." if len(display_artist) > 28 else display_artist
    disp_anim = c_anime[:28] + "..." if len(c_anime) > 28 else c_anime

    font_bold_path = r"C:/Windows/Fonts/ariblk.ttf" if os.path.exists(r"C:/Windows/Fonts/ariblk.ttf") else font_p
    drawtext_bold = f"fontfile='{escape_ffmpeg_path(font_bold_path)}'"

    draw_ui = (
        f"drawtext={drawtext_f}:text='CANCIÓN':fontcolor=#FF007F:fontsize=22:x=(w-text_w)/2:y=1080,"
        f"drawtext={drawtext_bold}:text='{disp_song}':fontcolor=white:fontsize=54:x=(w-text_w)/2:y=1115:shadowcolor=black@0.9:shadowx=4:shadowy=4,"
        f"drawtext={drawtext_f}:text='ARTISTA':fontcolor=#00E5FF:fontsize=20:x=(w-text_w)/2:y=1195,"
        f"drawtext={drawtext_f}:text='{disp_art}':fontcolor=white:fontsize=36:x=(w-text_w)/2:y=1225:shadowcolor=black@0.9:shadowx=2:shadowy=2,"
        f"drawtext={drawtext_f}:text='ANIME':fontcolor=#B92BFF:fontsize=20:x=(w-text_w)/2:y=1285,"
        f"drawtext={drawtext_f}:text='{disp_anim}':fontcolor=white:fontsize=36:x=(w-text_w)/2:y=1315:shadowcolor=black@0.9:shadowx=2:shadowy=2,"
        f"drawtext={drawtext_f}:text='01\\:32':fontcolor=white@0.6:fontsize=24:x=160:y=1390,"
        f"drawtext={drawtext_f}:text='03\\:45':fontcolor=white@0.6:fontsize=24:x=840:y=1390,"
        f"drawtext={drawtext_f}:text='🎵   DISFRUTA LA MEJOR MÚSICA ANIME   🎵':fontcolor=#00E5FF:fontsize=24:x=(w-text_w)/2:y=1615:shadowcolor=black@0.9:shadowx=2:shadowy=2"
    )

    controls_png = os.path.join(PROJECT_ROOT, 'assets', 'player_controls.png')
    if not os.path.exists(controls_png):
        try:
            import subprocess
            subprocess.run([sys.executable, os.path.join(PROJECT_ROOT, 'scripts', 'create_controls_overlay.py')])
        except: pass

    a_filters = "[0:a]loudnorm=I=-16[a_norm];"
    mix_nodes = "[a_norm]"
    amix_inputs = 1
    
    cmd_inputs = ['ffmpeg', '-y', '-ss', str(best_t), '-i', input_v, '-i', logo, '-i', controls_png]
    
    if intro_path and os.path.exists(intro_path):
        cmd_inputs += ['-i', intro_path]
        a_filters += f"[3:a]volume=1.5[v_intro];"
        a_filters += f"[a_norm]volume=0.3:enable='between(t,0,6)'[music_intro_d];"
        mix_nodes = "[music_intro_d][v_intro]"
        amix_inputs += 1
    
    a_filters += f"{mix_nodes}amix=inputs={amix_inputs}:duration=first[aout]"

    fc = (
        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:25,eq=contrast=1.2:brightness=-0.15[bg];"
        f"[0:v]scale=1020:574:force_original_aspect_ratio=increase,crop=1020:574,eq=contrast=1.1:saturation=1.1[fg];"
        f"color=#FF2A85:s=1020x6,format=rgba[neon_t];"
        f"color=#00E5FF:s=1020x6,format=rgba[neon_b];"
        f"[bg][fg]overlay=30:440[v_fg];"
        f"[v_fg][neon_t]overlay=30:434[v_nt];"
        f"[v_nt][neon_b]overlay=30:1014[v_frame];"
        f"[1:v]scale=720:-2[logo_s];[logo_s]scale=w='720*(1+0.03*sin(2*PI*t*1.4))':h=-2:eval=frame[logo_p];"
        f"[v_frame][logo_p]overlay=(W-w)/2:210-h/2:eval=frame[v_logo];"
        f"[0:a]showwaves=s=1080x160:mode=line:colors=purple@0.35:draw=full[waves];"
        f"[v_logo][waves]overlay=0:1120[v_waves];"
        f"color=white@0.25:s=600x6:d=50,format=rgba[pb_track];"
        f"[v_waves][pb_track]overlay=(W-w)/2:1400[v_p_bg];"
        f"color=#FF2A85:s=600x6:d=50,format=rgba,split[wp][tp];[wp][tp]hstack,crop=600:6:x='600-600*(t/50)':y=0:exact=1[prog];"
        f"[v_p_bg][prog]overlay=(W-w)/2:1400[v_s_bg];"
        f"color=#FF2A85:s=18x18:d=50,format=rgba[p_dot];"
        f"[v_s_bg][p_dot]overlay='240+600*(t/50)-9':1394[v_dot];"
        f"[2:v]scale=850:-2[ctrl_s];"
        f"[v_dot][ctrl_s]overlay=(W-w)/2:1455[v_ctrl];"
        f"color=#FF2A85@0.35:s=900x2,format=rgba[bot_div];"
        f"[v_ctrl][bot_div]overlay=(W-w)/2:1580[v_div];"
        f"[v_div]{sp_str}[v_social];"
        f"[v_social]{draw_ui}[vout]"
    )

    final_cmd = cmd_inputs + ['-filter_complex', f"{fc};{a_filters}", '-map', '[vout]', '-map', '[aout]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-t', '50', output_path]
    run_ffmpeg(final_cmd, "Final Render")
    cleanup_temp(video_id)
    return output_path, tk_copy

if __name__ == "__main__":
    try:
        v_id, song, art = sys.argv[1], sys.argv[2], sys.argv[3]
        copy = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] not in ["", "None"] else None
        vi = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] not in ["", "None"] else None
        # Omitimos sys.argv[6] (outro) para evitar que se mezcle aquí.
        
        out, res_copy = render_video(v_id, song, art, copy, vi)
        if out: print(f"FINAL_URL:{out}\nFINAL_COPY:{res_copy}")
    except Exception as e:
        log_now(f"CRASH CRÍTICO: {str(e)}")
        sys.exit(1)
