# ── Base image ────────────────────────────────────────────────────────────────
FROM python:3.12-slim

# System deps:
# - gcc / libgomp: compilación de paquetes nativos (scipy, numpy)
# - libglib2.0-0 / libnss3 / libatk-bridge2.0-0 / libgtk-3-0: requeridos por kaleido (Plotly export)
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        libgomp1 \
        libglib2.0-0 \
        libnss3 \
        libatk-bridge2.0-0 \
        libgtk-3-0 \
        libxcomposite1 \
        libxdamage1 \
        libxrandr2 \
        libgbm1 \
        libasound2 \
    && rm -rf /var/lib/apt/lists/*

# ── Directorio de trabajo ──────────────────────────────────────────────────────
WORKDIR /app

# ── Dependencias Python (cacheadas si requirements.txt no cambia) ──────────────
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ── Código fuente ──────────────────────────────────────────────────────────────
COPY . .

# ── Configuración de Streamlit ─────────────────────────────────────────────────
# Evita el wizard de bienvenida y deshabilita telemetría
RUN mkdir -p /root/.streamlit && \
    printf '[general]\nemail = ""\n' > /root/.streamlit/credentials.toml && \
    printf '[server]\nheadless = true\nport = 8501\nenableCORS = false\nenableXsrfProtection = false\n\n[browser]\ngatherUsageStats = false\n' > /root/.streamlit/config.toml

# ── Puerto ─────────────────────────────────────────────────────────────────────
EXPOSE 8501

# ── Healthcheck ────────────────────────────────────────────────────────────────
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"

# ── Entrypoint ─────────────────────────────────────────────────────────────────
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0"]
