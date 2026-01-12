# client/api_client.py
import requests
from datetime import datetime, timezone

BASE_URL = "http://159.89.18.123:8000"   # sunucu
#BASE_URL = "http://127.0.0.1:8000"        # local


def date_to_epoch_utc(date_str: str) -> int:
    """
    'YYYY-MM-DD' -> epoch timestamp (UTC 00:00)
    """
    dt = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return int(dt.timestamp())


class ApiClient:
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.user_id = None
        print(f"✅ ApiClient Başladı -> {self.base_url}", flush=True)

    # -------------------------------------------------
    # INTERNAL HELPERS
    # -------------------------------------------------

    def _safe_json(self, r: requests.Response):
        ct = (r.headers.get("Content-Type") or "").lower()
        if "application/json" in ct:
            try:
                return r.json()
            except Exception:
                return {
                    "message": "JSON ayrıştırma hatası",
                    "raw": r.text[:300]
                }
        return {
            "message": f"Sunucu JSON dönmedi (status={r.status_code})",
            "raw": r.text[:300]
        }

    def _post(self, path: str, payload: dict):
        url = f"{self.base_url}{path}"
        print(f"\n📡 POST -> {url}", flush=True)
        print(f"   payload = {payload}", flush=True)

        try:
            r = requests.post(url, json=payload, timeout=15)
            body = self._safe_json(r)
            print(f"📥 RES ({r.status_code}) -> {body}", flush=True)
            return r.status_code, body

        except Exception as e:
            print(f"❌ POST HATA: {e}", flush=True)
            return 500, {"message": f"Bağlantı hatası: {e}"}

    def _get(self, path: str, params: dict | None = None):
        url = f"{self.base_url}{path}"
        print(f"\n📡 GET  -> {url}", flush=True)
        print(f"   params = {params}", flush=True)

        try:
            r = requests.get(url, params=params, timeout=15)
            body = self._safe_json(r)
            print(f"📥 RES ({r.status_code}) -> {body}", flush=True)
            return r.status_code, body

        except Exception as e:
            print(f"❌ GET HATA: {e}", flush=True)
            return 500, {"message": f"Bağlantı hatası: {e}"}

    def _need_uid(self):
        if not self.user_id:
            print("⚠️ user_id yok! Önce login olunmalı.", flush=True)
            return False, (401, {"message": "Önce giriş yapmalısın."})
        return True, None

    # -------------------------------------------------
    # AUTH
    # -------------------------------------------------

    def register(self, first_name, last_name, birth_date, email, username, password):
        """
        birth_date:
          - 'YYYY-MM-DD' (GUI'den gelir)
          - veya int timestamp
        """
        if isinstance(birth_date, str):
            birth_date = birth_date.strip()
            birth_date_ts = date_to_epoch_utc(birth_date)
        else:
            birth_date_ts = int(birth_date)

        print(
            f"🧾 REGISTER birth_date={birth_date} -> birth_date_ts={birth_date_ts}",
            flush=True
        )

        payload = {
            "first_name": first_name,
            "last_name": last_name,
            "birth_date_ts": birth_date_ts,
            "email": email,
            "username": username,
            "password": password,
        }
        return self._post("/register", payload)

    def login(self, username, password):
        status, body = self._post(
            "/login",
            {"username": username, "password": password}
        )

        if status == 200:
            self.user_id = body.get("user_id")
            print(f"✅ LOGIN OK | user_id={self.user_id}", flush=True)
        else:
            print("❌ LOGIN FAIL", flush=True)

        return status, body

    # -------------------------------------------------
    # TODOS
    # -------------------------------------------------

    def create_todo(self, title, description, start_date, end_date, status="pending"):
        ok, err = self._need_uid()
        if not ok:
            return err

        payload = {
            "user_id": self.user_id,
            "title": title,
            "description": description,
            "start_date": start_date,   # YYYY-MM-DD
            "end_date": end_date,       # YYYY-MM-DD
            "status": status,
        }
        return self._post("/todos/create", payload)

    def list_todos(self):
        ok, err = self._need_uid()
        if not ok:
            return err

        return self._get("/todos", {"user_id": self.user_id})

    def update_todo(self, todo_id, title, description, start_date, end_date, status):
        ok, err = self._need_uid()
        if not ok:
            return err

        payload = {
            "user_id": self.user_id,
            "title": title,
            "description": description,
            "start_date": start_date,
            "end_date": end_date,
            "status": status,
        }
        return self._post(f"/todos/{todo_id}/update", payload)

    def delete_todo(self, todo_id):
        ok, err = self._need_uid()
        if not ok:
            return err

        return self._post(
            f"/todos/{todo_id}/delete",
            {"user_id": self.user_id}
        )

    def export_todos(self):
        ok, err = self._need_uid()
        if not ok:
            return err

        return self._get("/todos/export", {"user_id": self.user_id})