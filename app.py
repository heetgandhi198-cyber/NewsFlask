import json
import os
import re
import threading
import time
import uuid
from functools import wraps
from pathlib import Path

import feedparser
import requests
from flask import Flask, jsonify, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = Path(os.environ.get("DATA_FILE", BASE_DIR / "tasks.json"))
NEWS_URL = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
NEWS_CACHE_SECONDS = 300

if os.environ.get("RENDER_EXTERNAL_URL") and not os.environ.get("SECRET_KEY"):
    raise RuntimeError("SECRET_KEY must be configured for the Render deployment")

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "local-development-key-change-before-deploy"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER_EXTERNAL_URL")),
)
tasks_lock = threading.Lock()
news_lock = threading.Lock()
news_cache = {"articles": [], "error": None, "fetched_at": 0.0}


def load_store():
    try:
        with DATA_FILE.open(encoding="utf-8") as file:
            store = json.load(file)
    except FileNotFoundError:
        return {"users": [], "tasks": []}
    except json.JSONDecodeError:
        backup_file = DATA_FILE.with_suffix(DATA_FILE.suffix + ".bak")
        os.replace(DATA_FILE, backup_file)
        return {"users": [], "tasks": []}

    if isinstance(store, list):
        return {"users": [], "tasks": []}
    if (
        not isinstance(store, dict)
        or not isinstance(store.get("users"), list)
        or not isinstance(store.get("tasks"), list)
    ):
        raise ValueError("Task data file has an invalid format")
    return store


def save_store(store):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp_file = DATA_FILE.with_suffix(DATA_FILE.suffix + ".tmp")
    with temp_file.open("w", encoding="utf-8") as file:
        json.dump(store, file, indent=2, ensure_ascii=False)
    os.replace(temp_file, DATA_FILE)


def require_login(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify(error="Sign in to access your tasks"), 401
        return view(*args, **kwargs)

    return wrapped


def fetch_headlines():
    response = requests.get(NEWS_URL, timeout=10)
    response.raise_for_status()
    feed = feedparser.parse(response.content)
    if feed.bozo and not feed.entries:
        raise ValueError("Unable to read news feed")
    return [
        {"title": entry.get("title", "Untitled"), "url": entry.get("link", "")}
        for entry in feed.entries[:10]
    ]


def get_news():
    if time.time() - news_cache["fetched_at"] >= NEWS_CACHE_SECONDS:
        with news_lock:
            if time.time() - news_cache["fetched_at"] >= NEWS_CACHE_SECONDS:
                try:
                    news_cache["articles"] = fetch_headlines()
                    news_cache["error"] = None
                except (requests.RequestException, ValueError, AttributeError) as error:
                    news_cache["error"] = str(error)
                news_cache["fetched_at"] = time.time()
    return {"articles": news_cache["articles"], "error": news_cache["error"]}


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/healthz")
def health_check():
    return jsonify(status="ok")


@app.post("/auth/register")
def register():
    data = request.get_json(silent=True)
    raw_username = data.get("username") if isinstance(data, dict) else None
    username = raw_username.strip() if isinstance(raw_username, str) else ""
    password = data.get("password") if isinstance(data, dict) else None
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", username):
        return jsonify(error="Username must be 3-32 characters: letters, numbers, dots, dashes, or underscores"), 400
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        return jsonify(error="Password must be between 12 and 128 characters"), 400

    with tasks_lock:
        store = load_store()
        if any(user["username"].casefold() == username.casefold() for user in store["users"]):
            return jsonify(error="That username is already taken"), 409
        user = {
            "id": uuid.uuid4().hex,
            "username": username,
            "password_hash": generate_password_hash(password),
        }
        store["users"].append(user)
        save_store(store)
    session.clear()
    session["user_id"] = user["id"]
    return jsonify(username=user["username"]), 201


@app.post("/auth/login")
def login():
    data = request.get_json(silent=True)
    raw_username = data.get("username") if isinstance(data, dict) else None
    username = raw_username.strip() if isinstance(raw_username, str) else ""
    password = data.get("password") if isinstance(data, dict) else None
    if not isinstance(password, str):
        password = ""
    with tasks_lock:
        store = load_store()
        user = next(
            (item for item in store["users"] if item["username"].casefold() == username.casefold()),
            None,
        )
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify(error="Invalid username or password"), 401
    session.clear()
    session["user_id"] = user["id"]
    return jsonify(username=user["username"])


@app.post("/auth/logout")
def logout():
    session.clear()
    return "", 204


@app.get("/auth/me")
def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify(error="Not signed in"), 401
    with tasks_lock:
        store = load_store()
        user = next((item for item in store["users"] if item["id"] == user_id), None)
    if not user:
        session.clear()
        return jsonify(error="Not signed in"), 401
    return jsonify(username=user["username"])


@app.get("/tasks")
@require_login
def list_tasks():
    with tasks_lock:
        tasks = [
            {key: task[key] for key in ("id", "title", "done")}
            for task in load_store()["tasks"]
            if task["user_id"] == session["user_id"]
        ]
    return jsonify(tasks)


@app.post("/tasks")
@require_login
def add_task():
    data = request.get_json(silent=True)
    title = data.get("title") if isinstance(data, dict) else None
    if not isinstance(title, str) or not title.strip():
        return jsonify(error="Task title required"), 400
    if len(title.strip()) > 500:
        return jsonify(error="Task title must be 500 characters or fewer"), 400
    with tasks_lock:
        store = load_store()
        user_tasks = [task for task in store["tasks"] if task["user_id"] == session["user_id"]]
        task = {
            "id": max((item["id"] for item in user_tasks), default=0) + 1,
            "user_id": session["user_id"],
            "title": title.strip(),
            "done": False,
        }
        store["tasks"].append(task)
        save_store(store)
    return jsonify({key: task[key] for key in ("id", "title", "done")}), 201


@app.patch("/tasks/<int:task_id>")
@require_login
def complete_task(task_id):
    with tasks_lock:
        store = load_store()
        for task in store["tasks"]:
            if task["id"] == task_id and task["user_id"] == session["user_id"]:
                task["done"] = True
                save_store(store)
                return jsonify({key: task[key] for key in ("id", "title", "done")})
    return jsonify(error="Task not found"), 404


@app.delete("/tasks/<int:task_id>")
@require_login
def delete_task(task_id):
    with tasks_lock:
        store = load_store()
        remaining = [
            task for task in store["tasks"]
            if not (task["id"] == task_id and task["user_id"] == session["user_id"])
        ]
        if len(remaining) == len(store["tasks"]):
            return jsonify(error="Task not found"), 404
        store["tasks"] = remaining
        save_store(store)
    return "", 204


@app.get("/news")
def news_feed():
    return jsonify(get_news())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
