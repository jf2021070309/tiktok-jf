# Instalación de n8n en VPS Debian 13 (Trixie)

## Contexto

- **Servidor:** Debian GNU/Linux 13 (Trixie)
- **RAM:** 7.8 GB
- **Disco:** 99 GB
- **Stack existente:** nginx, PHP 8.4, MariaDB, Node.js (pm2), Docker

---

## Problema inicial

Se intentó instalar n8n via Docker (`n8nio/n8n`), pero la imagen usa **Alpine Hardened** que bloquea la instalación de paquetes (`apt-get` y `apk` no disponibles). Esto impedía instalar Python, FFmpeg y yt-dlp necesarios para el proyecto tk_radio.

---

## Estrategia final: Instalación directa con nvm

### ¿Por qué nvm y no npm global?

- Las apps existentes (`api-surgas`, `surgas-chatbot`) corren con **Node.js 20** del sistema.
- Las versiones recientes de n8n requieren **Node.js >= 20.15**.
- Usar `npm install -g n8n` con el Node del sistema causaba conflictos de compilación (`isolated-vm`, `distutils`).
- **nvm** permite tener múltiples versiones de Node.js aisladas sin afectar las apps existentes.

---

## Pasos de instalación

### 1. Instalar nvm

```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash
source ~/.bashrc
```

### 2. Instalar Node.js 20 con nvm

```bash
nvm install 20
nvm use 20
node -v  # debe mostrar v20.x.x
```

### 3. Instalar n8n

```bash
npm install -g n8n@1.94.1
```

> Se usó la versión `1.94.1` por estabilidad. Las versiones más recientes (1.97.x) tienen un bug con `@oclif/core` que impide encontrar el comando `start`.

### 4. Verificar que n8n arranca correctamente

```bash
n8n start
# Debe mostrar: "Editor is now accessible via: http://localhost:5678"
# Ctrl+C para detener
```

### 5. Registrar n8n en pm2 con la ruta completa

```bash
which n8n
# /root/.nvm/versions/node/v20.20.2/bin/n8n

pm2 start /root/.nvm/versions/node/v20.20.2/bin/n8n --name n8n -- start
pm2 save
```

> **Importante:** pm2 necesita la ruta absoluta del ejecutable de nvm, no solo `n8n`, porque pm2 usa el Node del sistema por defecto.

### 6. Verificar que está escuchando

```bash
ss -tulpn | grep 5678
# tcp LISTEN 0 511 0.0.0.0:5678
```

---

## Configuración de nginx

Archivo: `/etc/nginx/sites-available/n8n.surgascard.com`

```nginx
server {
    listen 80;
    server_name n8n.surgascard.com;

    location / {
        proxy_pass http://localhost:5678;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Activar y recargar:

```bash
ln -s /etc/nginx/sites-available/n8n.surgascard.com /etc/nginx/sites-enabled/
nginx -t
systemctl reload nginx
```

### SSL con Certbot

```bash
certbot --nginx -d n8n.surgascard.com
```

---

## Errores encontrados y soluciones

| Error | Causa | Solución |
|---|---|---|
| `apt-get: not found` en Dockerfile | Imagen Alpine Hardened sin gestor de paquetes | Abandonar Docker, instalar directo en VPS |
| `No module named 'distutils'` | Python 3.13 eliminó distutils | `apt install python3-setuptools` |
| `command start not found` | Bug de n8n 1.97.x con @oclif/core en Node 18 | Usar Node 20 + n8n 1.94.1 |
| `File ecosystem.config.js not found` | pm2 sin ruta absoluta del ejecutable | Usar `which n8n` y pasar ruta completa a pm2 |
| 502 Bad Gateway en nginx | n8n no estaba escuchando aún | Verificar con `ss -tulpn | grep 5678` |

---

## Resultado final

- n8n v1.94.1 corriendo en `https://n8n.surgascard.com`
- Gestionado por pm2 con reinicio automático
- Apps existentes (`api-surgas`, `surgas-chatbot`) sin afectarse
- Node.js 20 del sistema intacto para las demás apps
