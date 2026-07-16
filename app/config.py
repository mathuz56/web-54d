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
# El titulo y el flag `free` de cada una los da bfe (no se hardcodean). Orden = despliegue.
#
# OJO ESTRUCTURA: la "coleccion" 79cd9b33 "54D ON DEMAND WORKOUTS" es un PADRE cuyos items
# son estas 13 SUB-colecciones (Abs & Core, HIIT, ...), no workouts. El endpoint del padre
# devuelve items=[] (no expande hijos por la API de member), asi que listamos las sub-colecciones
# directamente; cada una SI devuelve sus workouts. Si en FitBudd agregas una categoria on-demand
# nueva bajo "54D ON DEMAND WORKOUTS", agrega aqui su id (dashboard.fitbudd.com/explore/workout/collections/<id>).
ON_DEMAND_COLLECTIONS = (
    "31294c43-71f1-4cf4-a8a2-279d823db952",  # 54D ON Abs & Core
    "a255fca3-3b69-4458-b8a7-8b0fd6f84184",  # 54D ON HIIT
    "080bcea3-2975-4cf7-8be2-c8d50845d93e",  # 54D ON Full Body
    "b03285c3-8596-4015-9d58-a6d1ce155950",  # 54D ON Lower y Upper Body
    "fc978fa4-99d4-4213-b38e-5b9c82cce2ed",  # 54D ON Gluteos
    "7b29017e-a5ae-4319-8536-1b4957843bec",  # (sub-coleccion 54D ON)
    "460a27e0-0b89-4165-832c-383487702a28",  # (sub-coleccion 54D ON)
    "b955f78e-d971-43be-871b-87e41fdc4f75",  # (sub-coleccion 54D ON)
    "3e95f3d9-e88d-443f-8126-846caff78d0d",  # (sub-coleccion 54D ON)
    "327637a8-55bc-4fa3-9c6b-27ef39196000",  # (sub-coleccion 54D ON)
    "d43aab20-4a06-435c-8271-22da8b48b8e1",  # (sub-coleccion 54D ON)
    "e70f5c5b-274b-4225-81e4-8c55a48da03f",  # (sub-coleccion 54D ON)
    "a5743c40-4072-4a58-9a53-ae5baa1527fa",  # (sub-coleccion 54D ON)
    "d080ba6e-0087-4fa0-b525-6db561c66373",  # Game Days: The Classics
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
