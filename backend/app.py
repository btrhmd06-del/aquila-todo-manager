# backend/app.py
from flask import Flask, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import traceback
import time
import re

# ✅ Import Fix (Windows + Gunicorn/Linux uyumlu)
try:
    # gunicorn: backend.app olarak yükleyince bu doğru
    from backend.db import get_connection, create_tables, DB_PATH
    print("✅ IMPORT OK -> from backend.db ...", flush=True)
except Exception as e:
    # windows'ta direkt backend/app.py çalıştırınca gerekebilir
    from db import get_connection, create_tables, DB_PATH
    print("⚠️ IMPORT FALLBACK -> from db ... | hata=", e, flush=True)

app = Flask(__name__)

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def now_ts() -> int:
    return int(time.time())

def jdata():
    return request.get_json(silent=True) or {}

@app.before_request
def log_req():
    print(f"\n➡️  {request.method} {request.path}  ip={request.remote_addr}", flush=True)

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"ok": True, "db": str(DB_PATH)}), 200

# -------------------------
# AUTH
# -------------------------

@app.route("/register", methods=["POST"])
def register():
    data = jdata()
    print("API /register data=", data, flush=True)

    fields = ["username", "password", "first_name", "last_name", "birth_date_ts", "email"]
    if not all(data.get(k) for k in fields):
        return jsonify({"message": "Eksik alan var"}), 400

    try:
        username = str(data["username"]).strip()
        password = str(data["password"])
        first_name = str(data["first_name"]).strip()
        last_name = str(data["last_name"]).strip()
        email = str(data["email"]).strip()
        birth_date_ts = int(data["birth_date_ts"])

        pw_hash = generate_password_hash(password)

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO users (username, password_hash, first_name, last_name, birth_date_ts, email, created_at_ts)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (username, pw_hash, first_name, last_name, birth_date_ts, email, now_ts())
        )
        user_id = cur.lastrowid
        conn.commit()
        conn.close()

        print(f"✅ register ok user_id={user_id}", flush=True)
        return jsonify({"message": "Kayıt başarılı", "user_id": user_id}), 201

    except Exception as e:
        print("❌ /register hata:", e, flush=True)
        traceback.print_exc()
        msg = "Bu kullanıcı zaten kayıtlı" if "UNIQUE" in str(e).upper() else str(e)
        code = 409 if "UNIQUE" in str(e).upper() else 500
        return jsonify({"message": msg}), code


@app.route("/login", methods=["POST"])
def login():
    data = jdata()
    print("API /login data=", data, flush=True)

    username = (data.get("username") or "").strip()
    password = (data.get("password") or "")

    if not username or not password:
        return jsonify({"message": "Kullanıcı adı ve şifre zorunlu"}), 400

    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()

    if user and check_password_hash(user["password_hash"], password):
        print(f"✅ login ok user_id={user['id']}", flush=True)
        return jsonify({"message": "Giriş başarılı", "user_id": user["id"]}), 200

    print("⚠️ login failed", flush=True)
    return jsonify({"message": "Hatalı kullanıcı adı veya şifre"}), 401


# -------------------------
# TODOS (hocanın istediği: POST /todos/create)
# -------------------------

@app.route("/todos/create", methods=["POST"])
def todos_create():
    data = jdata()
    print("API /todos/create data=", data, flush=True)

    fields = ["user_id", "title", "start_date", "end_date", "status"]
    if not all(data.get(k) for k in fields):
        return jsonify({"message": "Eksik alan var"}), 400

    try:
        user_id = int(data["user_id"])
        title = str(data["title"]).strip()
        description = str(data.get("description") or "")
        start_date = str(data["start_date"]).strip()
        end_date = str(data["end_date"]).strip()
        status = str(data["status"]).strip()

        if not DATE_RE.fullmatch(start_date) or not DATE_RE.fullmatch(end_date):
            return jsonify({"message": "Tarih formatı YYYY-MM-DD olmalı"}), 400

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO todos (user_id, title, description, start_date, end_date, status, created_at_ts)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, title, description, start_date, end_date, status, now_ts())
        )
        todo_id = cur.lastrowid
        conn.commit()
        conn.close()

        print(f"✅ todo created id={todo_id}", flush=True)
        return jsonify({"message": "Görev eklendi", "id": todo_id}), 201

    except Exception as e:
        print("❌ /todos/create hata:", e, flush=True)
        traceback.print_exc()
        return jsonify({"message": str(e)}), 500


@app.route("/todos", methods=["GET"])
def todos_list():
    user_id = request.args.get("user_id", type=int)
    print("API /todos user_id=", user_id, flush=True)

    if not user_id:
        return jsonify({"message": "user_id zorunlu"}), 400

    try:
        conn = get_connection()
        rows = conn.execute(
            """SELECT id, user_id, title, description, start_date, end_date, status, created_at_ts, updated_at_ts
               FROM todos
               WHERE user_id = ?
               ORDER BY id DESC""",
            (user_id,)
        ).fetchall()
        conn.close()

        todos = [dict(r) for r in rows]
        print(f"✅ todos count={len(todos)}", flush=True)
        return jsonify({"todos": todos}), 200

    except Exception as e:
        print("❌ /todos hata:", e, flush=True)
        traceback.print_exc()
        return jsonify({"message": str(e)}), 500


@app.route("/todos/<int:todo_id>/update", methods=["POST"])
def todos_update(todo_id: int):
    data = jdata()
    print(f"API /todos/{todo_id}/update data=", data, flush=True)

    fields = ["user_id", "title", "start_date", "end_date", "status"]
    if not all(data.get(k) for k in fields):
        return jsonify({"message": "Eksik alan var"}), 400

    try:
        user_id = int(data["user_id"])
        title = str(data["title"]).strip()
        description = str(data.get("description") or "")
        start_date = str(data["start_date"]).strip()
        end_date = str(data["end_date"]).strip()
        status = str(data["status"]).strip()

        if not DATE_RE.fullmatch(start_date) or not DATE_RE.fullmatch(end_date):
            return jsonify({"message": "Tarih formatı YYYY-MM-DD olmalı"}), 400

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """UPDATE todos
               SET title=?, description=?, start_date=?, end_date=?, status=?, updated_at_ts=?
               WHERE id=? AND user_id=?""",
            (title, description, start_date, end_date, status, now_ts(), todo_id, user_id)
        )
        conn.commit()
        changed = cur.rowcount
        conn.close()

        if changed == 0:
            return jsonify({"message": "Görev bulunamadı veya yetki yok"}), 404

        print("✅ todo updated", flush=True)
        return jsonify({"message": "Görev güncellendi"}), 200

    except Exception as e:
        print("❌ update hata:", e, flush=True)
        traceback.print_exc()
        return jsonify({"message": str(e)}), 500


@app.route("/todos/<int:todo_id>/delete", methods=["POST"])
def todos_delete(todo_id: int):
    data = jdata()
    print(f"API /todos/{todo_id}/delete data=", data, flush=True)

    user_id = data.get("user_id")
    if not user_id:
        return jsonify({"message": "user_id zorunlu"}), 400

    try:
        user_id = int(user_id)
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM todos WHERE id=? AND user_id=?", (todo_id, user_id))
        conn.commit()
        changed = cur.rowcount
        conn.close()

        if changed == 0:
            return jsonify({"message": "Görev bulunamadı veya yetki yok"}), 404

        print("✅ todo deleted", flush=True)
        return jsonify({"message": "Görev silindi"}), 200

    except Exception as e:
        print("❌ delete hata:", e, flush=True)
        traceback.print_exc()
        return jsonify({"message": str(e)}), 500


@app.route("/todos/export", methods=["GET"])
def todos_export():
    user_id = request.args.get("user_id", type=int)
    print("API /todos/export user_id=", user_id, flush=True)

    if not user_id:
        return jsonify({"message": "user_id zorunlu"}), 400

    try:
        conn = get_connection()
        rows = conn.execute(
            """SELECT id, user_id, title, description, start_date, end_date, status, created_at_ts, updated_at_ts
               FROM todos
               WHERE user_id=?
               ORDER BY id DESC""",
            (user_id,)
        ).fetchall()
        conn.close()

        todos = [dict(r) for r in rows]
        return jsonify({"todos": todos}), 200

    except Exception as e:
        print("❌ export hata:", e, flush=True)
        traceback.print_exc()
        return jsonify({"message": str(e)}), 500


if __name__ == "__main__":
    # ✅ database yoksa otomatik oluşsun
    create_tables()
    app.run(host="0.0.0.0", port=8000, debug=False, use_reloader=False)

