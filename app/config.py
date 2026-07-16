import os

CID = "54donline"
# Firebase web API key de la app de miembros — PUBLICA (client key, no es secreto).
FB_KEY = "AIzaSyDIThzet3rQvCiqRk_0cvFz4vek59Pz2i4"
FB_PROJECT = "fitbudd-prod-v1"
BFF = "https://bff.fitbudd.com"
BFE = "https://bfe.fitbudd.com"  # "Backend For Explore" — feed on-demand (colecciones explore)
FS = f"https://firestore.googleapis.com/v1/projects/{FB_PROJECT}/databases/(default)/documents"
UA = "Mozilla/5.0 (54D-WebPortal)"

# Colecciones on-demand (explore/workout) que se muestran en el portal. bfe GATEA por
# suscripcion: un no-suscriptor recibe items=[] en las de paga (free=false) -> mostramos CTA.
# Las gratis (free=true) se ven aunque no tengas suscripcion. Orden = orden de despliegue.
ON_DEMAND_COLLECTIONS = (
    "79cd9b33-f6b7-45e2-83f4-0cf08adbf78f",  # 54D ON DEMAND WORKOUTS (paga)
    "d080ba6e-0087-4fa0-b525-6db561c66373",  # Game Days: The Classics
    "9559a085-f913-461f-90c0-535709ae3128",  # Empieza tu transformacion - 7 dias gratis (free)
)
# Destino del CTA "Suscribete a 54D ON" (puente de checkout del manager, sub mensual con trial).
SUBSCRIBE_URL = os.environ.get("SUBSCRIBE_URL", "https://manager.54d.com/r/checkout?prod=54don-mensual")

# Allowlist dura de hosts de video (anti-SSRF). Solo estos, solo https.
ALLOWED_VIDEO_HOSTS = ("cdn-vod3.fitbudd.com",)
ALLOWED_VIDEO_SUFFIXES = (".b-cdn.net",)

# Secreto de firma de la cookie de sesion (env en prod; default solo dev).
SESSION_SECRET = os.environ.get("SESSION_SECRET", "dev-only-insecure-change-me")
SESSION_COOKIE = "p54_session"
SESSION_TTL_SECONDS = int(os.environ.get("SESSION_TTL_SECONDS", str(7 * 24 * 3600)))
SESSION_IDLE_SECONDS = int(os.environ.get("SESSION_IDLE_SECONDS", str(12 * 3600)))

# Rate limit
RL_LIMIT = int(os.environ.get("RL_LIMIT", "15"))
RL_WINDOW = int(os.environ.get("RL_WINDOW", "60"))

IS_PROD = os.environ.get("ENV", "dev") == "prod"
