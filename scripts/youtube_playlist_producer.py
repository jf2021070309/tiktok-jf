import os
import json
import subprocess
import textwrap
from PIL import Image

# --- CONFIGURACIÓN ---
ASSETS_DIR = "assets"
TEMP_DIR = "temp"
OUTPUT_DIR = "output_youtube"
LOGO_PATH = os.path.join(ASSETS_DIR, "logo.png")
FFMPEG = "ffmpeg"

# Crear carpetas si no existen
for d in [ASSETS_DIR, TEMP_DIR, OUTPUT_DIR]:
    os.makedirs(d, exist_ok=True)

def log(msg):
    print(f"[{msg}]")

def get_audio_duration(file_path):
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", file_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    try: return float(result.stdout.strip())
    except: return 0

def escape_ffmpeg_path(path):
    return path.replace("\\", "/").replace(":", "\\:")

def download_audio(title, artist):
    query = f"{title} {artist} official audio"
    safe_title = "".join(x for x in title if x.isalnum()).lower()[:15]
    output_p = os.path.join(TEMP_DIR, f"{safe_title}.mp3")
    
    if os.path.exists(output_p): return output_p
    
    log(f"Descargando audio: {title}...")
    cmd = [
        "yt-dlp", "-x", "--audio-format", "mp3",
        "--output", output_p.replace(".mp3", ".%(ext)s"),
        f"ytsearch1:{query}"
    ]
    subprocess.run(cmd, capture_output=True)
    return output_p

def download_artist_image(artist_name):
    artist_safe = artist_name.replace(' ', '_')
    bg_path = os.path.join(ASSETS_DIR, f"background_{artist_safe}.png")
    if os.path.exists(bg_path):
        log(f"¡Fondo detectado!: {bg_path}")
        return bg_path
    log(f"Aviso: No se encontró fondo para {artist_name}")
    return None

def create_segment(song, artist_name, audio_p, bg_p, index, total, all_songs, mode="YOUTUBE"):
    song_title = song['title'].upper()
    fact = song.get('fact', '')
    start_t = song.get('start_time', 10)
    
    # Configuración según el modo
    if mode == "TIKTOK":
        w, h = 720, 1280
        limit = 30
        panel_w = 660
        panel_x = 30
        font_size_title = 42
        font_size_list = 30
        footer_y = h - 220
        y_list_start = 300
    else:
        w, h = 1280, 720
        limit = 170 # 2:50 minutos para no exceder los 15 min totales
        panel_w = 550
        panel_x = 40
        font_size_title = 48
        font_size_list = 32
        footer_y = h - 150
        y_list_start = 180

    safe_title = "".join(x for x in song_title if x.isalnum()).lower()[:10]
    segment_output = os.path.join(TEMP_DIR, f"seg_{index}_{safe_title}_{mode.lower()}.mp4")

    # Fuentes
    if os.name == 'nt':
        font_impact = "C\\:/Windows/Fonts/impact.ttf"
        font_segoe_bold = "C\\:/Windows/Fonts/segoeuib.ttf"
        font_segoe = "C\\:/Windows/Fonts/segoeui.ttf"
    else:
        base_font_dir = escape_ffmpeg_path(os.path.abspath(os.path.join(ASSETS_DIR, "fonts")))
        font_impact = f"{base_font_dir}/impact.ttf"
        font_segoe_bold = f"{base_font_dir}/segoeuib.ttf"
        font_segoe = f"{base_font_dir}/segoeui.ttf"

    filter_chain = []
    
    # 1. Background
    # Buscamos fondo vertical específico si es TikTok (soporta .png y .jpg)
    bg_to_use = bg_p
    if mode == "TIKTOK" and bg_p:
        possible_verticals = [
            bg_p.replace(".png", "_vertical.png"),
            bg_p.replace(".png", "_vertical.jpg"),
            bg_p.replace(".jpg", "_vertical.jpg"),
            bg_p.replace(".jpg", "_vertical.png")
        ]
        for v_path in possible_verticals:
            if os.path.exists(v_path):
                bg_to_use = v_path
                break
    
    if bg_to_use == bg_p and mode == "TIKTOK":
        print(f"  [!] Aviso: No se halló fondo vertical. Usando recorte de: {bg_p}")
    elif mode == "TIKTOK":
        print(f"  [OK] Usando fondo vertical detectado: {bg_to_use}")

    dim_alpha = 0.3 if mode == "TIKTOK" else 0.4
    if bg_to_use:
        bg_input = escape_ffmpeg_path(bg_to_use)
        filter_chain.append(f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},drawbox=t=fill:color=black@{dim_alpha}:width=iw:height=ih[bg_dim]")
    else:
        filter_chain.append(f"color=c=0x050520:s={w}x{h}[bg_dim]")

    # 2. Panel Glassmorphism (Ajustado para TikTok)
    if mode == "TIKTOK":
        filter_chain.append(f"[bg_dim]drawbox=x={panel_x}:y=200:w={panel_w}:h=580:color=black@0.6:t=fill[bg_panel]")
    else:
        filter_chain.append(f"[bg_dim]drawbox=x={panel_x}:y=40:w={panel_w}:h=640:color=black@0.6:t=fill[bg_panel]")

    # 3. Logo
    filter_chain.append(f"[3:v]scale=180:-2[logo_scaled]")
    if mode == "TIKTOK":
        # Logo arriba a la derecha en TikTok
        filter_chain.append(f"[bg_panel][logo_scaled]overlay=x=W-w-30:y=30[v_base]")
    else:
        filter_chain.append(f"[bg_panel][logo_scaled]overlay=x=W-w-40:y=30[v_base]")

    # 4. Título
    artist_upper = artist_name.upper()
    title_y = 230 if mode == "TIKTOK" else 110
    filter_chain.append(f"[v_base]drawtext=fontfile='{font_impact}':text='LO MEJOR DE {artist_upper}':fontcolor=white:fontsize={font_size_title}:x={panel_x+40}:y={title_y}:alpha=0.9[v_t1]")

    # 5. Lista de canciones
    current_v = "[v_t1]"
    for i, s in enumerate(all_songs):
        num = f"{i+1:02d}"
        color = "0xFFD700" if i == index else "white"
        alpha = "1.0" if i == index else "0.6"
        y_pos = y_list_start + (i * 65 if mode == "TIKTOK" else i * 55)
        current_v_name = f"[v_list_{i}]"
        filter_chain.append(f"{current_v}drawtext=fontfile='{font_segoe_bold}':text='{num} {s['title'].upper()}':fontcolor={color}:fontsize={font_size_list}:x={panel_x+40}:y={y_pos}:alpha={alpha}{current_v_name}")
        current_v = current_v_name

    # 6. Footer (Sabías que...)
    filter_chain.append(f"{current_v}drawbox=y={footer_y}:w=iw:h=150:color=black@0.5:t=fill[v_footer_bg]")
    filter_chain.append(f"[v_footer_bg]drawtext=fontfile='{font_segoe_bold}':text='SABÍAS QUE...':fontcolor=0xFFD700:fontsize=22:x=80:y={footer_y+25}:alpha=1[v_footer_t1]")
    
    fact_clean = fact.replace("\n", " ").replace("\r", "")
    wrap_w = 45 if mode == "TIKTOK" else 80
    wrapped = textwrap.wrap(fact_clean, width=wrap_w)
    l1 = wrapped[0] if len(wrapped) > 0 else ""
    l2 = wrapped[1] if len(wrapped) > 1 else ""
    
    filter_chain.append(f"[v_footer_t1]drawtext=fontfile='{font_segoe}':text='{l1}':fontcolor=white:fontsize=24:x=80:y={footer_y+60}:alpha=0.9[v_footer_l2]")
    filter_chain.append(f"[v_footer_l2]drawtext=fontfile='{font_segoe}':text='{l2}':fontcolor=white:fontsize=24:x=80:y={footer_y+95}:alpha=0.9[v_final]")

    # CMD
    # Preparar comando FFmpeg
    cmd = [FFMPEG, "-y", "-loop", "1", "-t", str(limit), "-i", bg_to_use]
    cmd += ["-f", "lavfi", "-i", "color=c=black:s=1x1", "-i", audio_p, "-i", LOGO_PATH]
    cmd += ["-filter_complex", ";".join(filter_chain), "-map", "[v_final]", "-map", "2:a"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast", "-c:a", "aac", "-shortest", segment_output]
    # Ejecutar FFmpeg (Visible)
    subprocess.run(cmd)
    
    return segment_output

def produce_all(json_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    artist_name = data['artist']
    songs = data['songs']
    bg_p = download_artist_image(artist_name)
    
    # Para pruebas rápidas, solo activamos TikTok si quieres (o ambos)
    modes = ["TIKTOK"] 
    for mode in modes:
        segments = []
        metadata = []
        curr_time = 0
        
        for i, song in enumerate(songs):
            print(f"\n[Sincronizando {i+1}/{len(songs)}] {song['title']} ({mode})")
            audio_p = download_audio(song['title'], artist_name)
            
            # Ajustar duración según el modo para que los timestamps coincidan
            real_dur = get_audio_duration(audio_p)
            if mode == "TIKTOK":
                dur = 30
            else:
                dur = min(real_dur, 170) # Límite de 170s para YouTube
            
            m, s = divmod(int(curr_time), 60)
            metadata.append({"time": f"{m:02d}:{s:02d}", "title": song['title'], "fact": song['fact']})
            curr_time += dur
            
            seg = create_segment(song, artist_name, audio_p, bg_p, i, len(songs), songs, mode=mode)
            segments.append(seg)
            
        # Concat
        out_name = f"PLAYLIST_{artist_name.replace(' ', '_')}_{mode}.mp4"
        output_file = os.path.join(OUTPUT_DIR, out_name)
        list_p = os.path.join(TEMP_DIR, f"list_{mode}.txt")
        with open(list_p, "w") as f:
            for s in segments: f.write(f"file '{os.path.abspath(s).replace('\\','/')}'\n")
            
        log(f"Concatenando video final {mode}...")
        subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", list_p, "-c", "copy", output_file])
        
        if mode == "YOUTUBE":
            desc_p = output_file.replace(".mp4", "_DESCRIPCION.txt")
            with open(desc_p, "w", encoding='utf-8') as f:
                f.write(f"PLAYLIST: {artist_name}\n\nTIMESTAMPS:\n")
                for m in metadata: f.write(f"{m['time']} {m['title']}\n")
                f.write("\nCURIOSIDADES:\n")
                for m in metadata: f.write(f"📌 {m['title']}: {m['fact']}\n")
        
        log(f"¡{mode} COMPLETO!: {output_file}")

if __name__ == "__main__":
    produce_all("artista.json")
