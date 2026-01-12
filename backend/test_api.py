# test_api.py
import requests
import time

BASE_URL = "http://127.0.0.1:8000"   # ✅ backend 8000

def post(path: str, payload: dict):
    url = f"{BASE_URL}{path}"
    print(f"\n📡 POST {url}")
    print(f"   payload={payload}")
    r = requests.post(url, json=payload, timeout=15)
    print(f"📥 RES {r.status_code} -> {r.text}")
    return r

def get(path: str, params: dict):
    url = f"{BASE_URL}{path}"
    print(f"\n📡 GET  {url}")
    print(f"   params={params}")
    r = requests.get(url, params=params, timeout=15)
    print(f"📥 RES {r.status_code} -> {r.text}")
    return r

def main():
    # 0) Health
    try:
        r = get("/health", {})
    except Exception as e:
        print("❌ /health erişilemedi:", e)
        return

    # 1) Register (yeni backend alanları)
    username = f"hamdi_{int(time.time())}"
    password = "123456"

    reg = {
        "first_name": "Hamdi",
        "last_name": "Saygili",
        "birth_date_ts": int(time.time()) - 900_000_000,  # rastgele eski
        "email": "test@example.com",
        "username": username,
        "password": password,
    }
    r = post("/register", reg)

    # register 409 dönerse (zaten kayıtlı), devam edebiliriz
    if r.status_code not in (201, 409):
        print("❌ Register başarısız, devam etmiyorum.")
        return

    # 2) Login
    r = post("/login", {"username": username, "password": password})
    if r.status_code != 200:
        print("❌ Login başarısız, devam etmiyorum.")
        return

    uid = r.json().get("user_id")
    print("✅ user_id =", uid)

    # 3) Create Todo (hocanın endpointi: /todos/create)
    todo = {
        "user_id": uid,
        "title": "Python ToDo Projesi",
        "description": "Flask + SQLite + PyQt",
        "start_date": "2026-01-09",
        "end_date": "2026-01-15",
        "status": "pending"
    }
    r = post("/todos/create", todo)
    if r.status_code != 201:
        print("❌ Todo create başarısız, devam etmiyorum.")
        return

    # 4) List Todos
    r = get("/todos", {"user_id": uid})
    if r.status_code != 200:
        print("❌ Todo list başarısız.")
        return

    # 5) Export
    r = get("/todos/export", {"user_id": uid})
    if r.status_code != 200:
        print("❌ Export başarısız.")
        return

    print("\n✅✅ TESTLER TAMAM ✅✅")

if __name__ == "__main__":
    main()