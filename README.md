# Radio Xero - TikTok Publisher Automation (v6 FFmpeg) 📻🚀

Este proyecto automatiza la creación y publicación de clips musicales para TikTok a partir de enlaces de YouTube, utilizando **n8n** como orquestador principal y **FFmpeg** para la renderización de video 100% local y gratuita.

## 🛠️ Tecnologías y Herramientas

El flujo de trabajo integra las siguientes herramientas, eliminando la necesidad de servicios de pago para renderización:

- **n8n**: Orquestación del flujo y lógica de negocio (Workflow v6).
- **yt-dlp**: Extracción de video y audio en máxima calidad directamente desde YouTube.
- **FFmpeg**: Renderizado automático de video con estética avanzada en tiempo real.
- **Zernio API**: Publicación automatizada en la cuenta oficial de TikTok de Radio Xero.
- **tmpfiles.org**: Alojamiento temporal del video finalizado para permitir la recolección por parte de Zernio.

## 🤖 Framework Agéntico (Advanced AI Architecture)

Este proyecto ha evolucionado de un script de automatización tradicional a un **Ecosistema de Agentes Compuestos** basado en el **Model Context Protocol (MCP)**. Esta arquitectura permite una gestión inteligente, segura y escalable de todo el pipeline.

### Componentes del Framework:
- **Orquestación MCP:** Integración nativa con servidores de **Filesystem** (gestión de archivos ultra-rápida) y **Context7** (memoria a largo plazo y RAG de documentación).
- **Composite Agents (Especialización):** Uso de perfiles agénticos inyectados dinámicamente:
    - **Python Pro Agent:** Arquitectura y optimización de scripts de backend.
    - **Senior Backend Skill:** Estándares de seguridad y resiliencia en APIs.
    - **Content Creator Skill:** Frameworks de marketing viral y optimización de retención.
    - **Code Reviewer Skill:** Auditoría automática de calidad y prevención de bugs.
- **Event-Driven Hooks:** Capa de seguridad activa que incluye un **Secret Scanner** (prevención de fugas de API Keys) y formateo automático de código.
- **Git-Workflow Automation:** Gestión autónoma del repositorio con permisos explícitos para control de versiones.

## 🎨 Estética Audiovisual (Filtro FFmpeg)

El script de Python `render_video.py` se encarga de crear un video dinámico optimizado para TikTok con las siguientes características:

1. **Diseño Reproductor de Música**: Texto estilizado con la tipografía oficial (Segoe UI Bold), con información del Artista, Canción y los créditos de la radio perfectamente centrados.
2. **Visualizador de Ondas de Audio**: Extracción de ondas de sonido reaccionando a la música en tiempo real.
3. **Barra de Progreso Animada**: Una barra que avanza dinámicamente de izquierda a derecha (0 a 50 segundos).
4. **Efecto VHS / Retro**: Filtros de grano de película, desaturación y contraste estilo "Vintage".
5. **Overlay de Cámara**: Efecto "REC" parpadeante en la esquina con código de tiempo dinámico.

## 🔄 Flujo de Trabajo (Workflow)

El flujo `Radio Xero - TikTok Publisher v6 (FFmpeg)` realiza los siguientes pasos:

1.  **Activación**: Se inicia mediante un Webhook / Formulario.
2.  **Preparación**: Extracción de Metadata (Nombre del video, Autor, etc.) desde la URL.
3.  **Descarga y Renderizado**: Un nodo de ejecución de Python (`render_video_code`) dispara `render_video.py`, el cual utiliza `yt-dlp` para bajar el video, purga los archivos temporales para evitar choques con el sistema (`--no-part` y limpieza global), y lanza el comando monstruo de `FFmpeg` para generar la pieza final de 50 segundos.
4.  **Subida a la Nube**: El video final se sube mediante API REST a `tmpfiles.org`.
5.  **Publicación TikTok**: Se envía la URL de descarga directa junto con los hashtags a la API de Zernio para programar su publicación.

## ⚙️ Configuración y Requisitos Locales

Para el correcto funcionamiento, se debe tener instalado en la máquina que ejecuta n8n:

- Python 3.10+ y entorno virtual `.venv` en la carpeta raíz.
- Instalar dependencias: `pip install yt-dlp requests`.
- FFmpeg agregado en las variables de entorno (`PATH`).
- Fuente instalada en la máquina: `C:/Windows/Fonts/segoeuib.ttf`.
- Deno instalado en la máquina (`winget install DenoLand.Deno`) para evitar advertencias de JS en yt-dlp.

## 🚀 Uso

1. Ejecuta o accede al Trigger en n8n.
2. Proporciona la URL de YouTube del video que deseas convertir en clip.
3. El sistema descargará, aplicará filtros retro, sincronizará las ondas de audio, y lo publicará automáticamente.

---
*Desarrollado para Radio Xero - Automatización de Contenido Musical.*
