# backend/run_gui.py
import os
import sys

print("🚀 run_gui.py başladı | python:", sys.executable, flush=True)

# ✅ Proje kökünü sys.path'e ekle
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

print("📌 BASE_DIR eklendi:", BASE_DIR, flush=True)
print("📌 sys.path[0]:", sys.path[0], flush=True)

from client.main_qt import main

if __name__ == "__main__":
    main()