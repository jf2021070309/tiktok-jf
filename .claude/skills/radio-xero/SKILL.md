---
name: radio-xero
description: Sistema automatizado de producción de video para Radio Xero. Incluye generación de copies con IA, locución profesional, renderizado de clips musicales de 50s y publicación en redes sociales. Úsalo cuando necesites crear contenido musical, gestionar el pipeline de video o automatizar la presencia de Radio Xero en TikTok/Reels.
license: MIT
metadata:
  version: 2.0.0
  author: Antigravity Agent
  category: automation
  domain: media-production
  updated: 2026-05-03
  python-tools: render_video.py, ai_copywriter.py, ai_voiceover.py, add_outro.py
  tech-stack: FFmpeg, yt-dlp, ElevenLabs, Groq (Llama 3.3), n8n
---

# Radio Xero Producer Skill

Automatización integral para la creación de clips musicales de alto impacto visual y auditivo.

## Keywords
radio xero, tiktok automation, music video production, ai voiceover, ffmpeg rendering, content pipeline, automatic publishing, musical clips, social media automation

## Quick Start

### Para Generar un Video Nuevo
1. Obtener el ID de un video de YouTube.
2. Ejecutar el pipeline de creación:
   ```bash
   python scripts/ai_copywriter.py "Nombre Canción" "Artista"
   # Esto genera el copy y prepara la locución
   python scripts/render_video.py [VIDEO_ID] "Título" "Artista" "[COPY]" "[VOICEOVER_PATH]"
   ```

### Para Publicación Automática
El sistema está integrado con **n8n**. El workflow escucha links de YouTube desde Telegram y dispara este skill automáticamente.

## Core Workflows

### 1. Generación de Copy con Gancho (Hook)
El script `ai_copywriter.py` usa Llama 3.3 (Groq) para generar un texto que incluye:
- Un "Hook" potente para los primeros 5 segundos.
- Una descripción variada con emojis.
- Un Call to Action (CTA) sustancial para el cierre.

### 2. Locución Dinámica (Voiceover)
`ai_voiceover.py` utiliza ElevenLabs para convertir el texto de la IA en audio.
- **Smart Fix:** El script detecta si el texto es genérico y busca la última versión generada por la IA en `temp_last_copy.txt` para asegurar calidad.

### 3. Renderizado de Alta Gama (Visuals)
`render_video.py` realiza un montaje complejo en FFmpeg:
- **Fondo:** Video original con desenfoque (`boxblur`) y escala vertical.
- **Centro:** Video original en formato 16:9 con marco.
- **Logo Animado:** El logo de Radio Xero late suavemente al ritmo del tiempo.
- **Ondas de Audio:** Visualizador de ondas (`showwaves`) sincronizado.
- **Barra de Progreso:** Indicador visual de la duración del clip (50s).

## Key Scripts

### ai_copywriter.py
Genera la narrativa del video.
- **Input:** Canción y Artista.
- **Output:** Texto para TikTok y archivos temporales para el pipeline.

### ai_voiceover.py
Genera el audio de introducción y cierre.
- **Input:** Texto del copy.
- **Feature:** Sincronización automática y filtrado de la primera línea para el "Hook".

### render_video.py
El motor de renderizado.
- **Input:** ID de video, metadatos y rutas de audio.
- **Output:** MP4 final de 1080x1920 optimizado para móviles.

## Reference Guides

### references/brand_guidelines.md
Define el tono de Radio Xero: Energético, joven, profesional y musical.

### references/video_specs.md
- Resolución: 1080x1920 (9:16).
- Duración: 50 segundos.
- Formato: H.264 (MP4).

## Best Practices
1. **No usar subtítulos:** El estilo actual es "limpio" para resaltar el video original.
2. **Variedad:** Siempre generar copies nuevos para evitar bloqueos por contenido duplicado.
3. **Offset Aleatorio:** El sistema descarga segmentos aleatorios alrededor del punto de mayor interés (Heatmap) para mantener la frescura.

## Quick Commands
```bash
# Renderizar video de prueba
python scripts/render_video.py qRbEBf_ShDA "Midas Touch" "Midnight Star"

# Limpiar archivos temporales
rm temp_*
```
