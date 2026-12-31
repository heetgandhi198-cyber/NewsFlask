import json
import os
import threading
import time
from pathlib import Path

import feedparser
import requests
from flask import Flask, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = Path(os.environ.get("DATA_FILE", BASE_DIR / "tasks.json"))
NEWS_URL = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
NEWS_CACHE_SECONDS = 300

app = Flask(__name__)
tasks_lock = threading.Lock()
news_lock = threading.Lock()
news_cache = {"articles": [], "error": None, "fetched_at": 0.0}


def load_tasks():
    try:
        with DATA_FILE.open(encoding="utf-8") as file:
            tasks = json.load(file)
        if not isinstance(tasks, list):
            raise ValueError("Task file does not hold a list")
    except FileNotFoundError:
        return []
    except (json.JSONDecodeError, ValueError):
        backup_file = DATA_FILE.with_suffix(DATA_FILE.suffix + ".bak")
        os.replace(DATA_FILE, backup_file)
        return []
    return tasks


def save_tasks(tasks):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp_file = DATA_FILE.with_suffix(DATA_FILE.suffix + ".tmp")
    with temp_file.open("w", encoding="utf-8") as file:
        json.dump(tasks, file, indent=2, ensure_ascii=False)
    os.replace(temp_file, DATA_FILE)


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


@app.get("/tasks")
def list_tasks():
    with tasks_lock:
        return jsonify(load_tasks())


@app.post("/tasks")
def add_task():
    data = request.get_json(silent=True)
    title = data.get("title") if isinstance(data, dict) else None
    if not isinstance(title, str) or not title.strip():
        return jsonify(error="Task title required"), 400
    with tasks_lock:
        tasks = load_tasks()
        task = {
            "id": max((item["id"] for item in tasks), default=0) + 1,
            "title": title.strip(),
            "done": False,
        }
        tasks.append(task)
        save_tasks(tasks)
    return jsonify(task), 201


@app.patch("/tasks/<int:task_id>")
def complete_task(task_id):
    with tasks_lock:
        tasks = load_tasks()
        for task in tasks:
            if task["id"] == task_id:
                task["done"] = True
                save_tasks(tasks)
                return jsonify(task)
    return jsonify(error="Task not found"), 404


@app.delete("/tasks/<int:task_id>")
def delete_task(task_id):
    with tasks_lock:
        tasks = load_tasks()
        remaining = [task for task in tasks if task["id"] != task_id]
        if len(remaining) == len(tasks):
            return jsonify(error="Task not found"), 404
        save_tasks(remaining)
    return "", 204


@app.get("/news")
def news_feed():
    return jsonify(get_news())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
