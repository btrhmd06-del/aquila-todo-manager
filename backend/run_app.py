# backend/run_app.py
import sys

print("🚀 run_app.py başladı | python:", sys.executable, flush=True)

# Aynı klasörden import
from db import create_tables
from app import app as flask_app


def run_flask():
    print("✅ create_tables() çağrılıyor...", flush=True)
    create_tables()

    host = "0.0.0.0"
    port = 8000

    print(f"🌐 Flask başlıyor -> http://{host}:{port}", flush=True)
    flask_app.run(
        host=host,
        port=port,
        debug=False,
        use_reloader=False
    )


if __name__ == "__main__":
    run_flask()