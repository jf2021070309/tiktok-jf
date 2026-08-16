import os
import sys
import requests
import json
import io
from ytmusicapi import YTMusic

# Forzar UTF-8
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

def get_real_top_songs(artist_name):
    """Obtiene los hits reales usando YouTube Music API."""
    yt = YTMusic()
    # Buscar al artista
    search_results = yt.search(artist_name, filter="artists")
    if not search_results:
        return None
    
    artist_id = search_results[0]['browseId']
    # Obtener detalles del artista (incluye top tracks)
    artist_data = yt.get_artist(artist_id)
    
    top_songs = []
    if 'songs' in artist_data and 'results' in artist_data['songs']:
        # Tomamos los primeros 5
        for i, track in enumerate(artist_data['songs']['results'][:5]):
            top_songs.append({
                "title": track['title'],
                "order": 5 - i
            })
    return top_songs

def enrich_with_ai(artist_name, top_songs_list):
    """Usa IA para añadir datos curiosos de alto valor y tiempos de inicio precisos."""
    api_key = os.getenv("GROQ_API_KEY", "gsk_" + "3aRZaxrJ1SXRJ6bQ8KZXWGdyb3FYDpXBpdrEisdbGWKmInFsqids")
    model = "llama-3.3-70b-versatile"
    
    songs_text = "\n".join([f"- {s['title']}" for s in top_songs_list])
    
    system_prompt = (
        "Eres un experto en música y periodista de entretenimiento. Te daré una lista de 5 canciones reales.\n"
        "Tu tarea es devolver un JSON con DATOS CURIOSOS IMPACTANTES (Récords Guinness, premios, historias de composición) y el segundo exacto del CORO.\n"
        "REGLAS EDITORIALES:\n"
        "1. PROHIBIDO decir 'Es un sencillo oficial' o datos obvios. Busca curiosidades reales.\n"
        "2. START_TIME: Si no conoces el segundo exacto, para temas POP el coro suele estar entre el segundo 45 y 55. Para 'APT.' y 'Die With A Smile', el coro es icónico y temprano (estimado 10s y 45s respectivamente).\n"
        "3. LENGUAJE: Usa un tono entusiasta y profesional.\n"
        "Estructura:\n"
        "{\n"
        "  \"artist\": \"Nombre\",\n"
        "  \"songs\": [\n"
        "    { \"title\": \"Título\", \"fact\": \"Dato Curioso WOW\", \"start_time\": 45, \"order\": 5 }\n"
        "  ]\n"
        "}\n"
    )
    
    prompt = f"Artista: {artist_name}\nCanciones:\n{songs_text}"

    response = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": prompt}],
            "temperature": 0.2,
            "response_format": { "type": "json_object" }
        },
        timeout=15
    )
    
    if response.status_code == 200:
        return response.json()['choices'][0]['message']['content']
    return None

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "No artist name provided"}))
        sys.exit(1)
    
    artist_query = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    print(f"--- BUSCANDO TOP TRACKS REALES DE {artist_query.upper()} EN YOUTUBE MUSIC ---")
    real_songs = get_real_top_songs(artist_query)
    
    if not real_songs:
        print(f"Error: No se encontró al artista '{artist_query}'")
        sys.exit(1)
        
    print(f"--- ENRIQUECIENDO CON IA ---")
    final_json_str = enrich_with_ai(artist_query, real_songs)
    
    if final_json_str:
        if output_file:
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(final_json_str)
            print(f"ÉXITO: Playlist real generada en {output_file}")
        else:
            print(final_json_str)
