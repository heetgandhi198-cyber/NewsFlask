# TaskPulse

A Flask to-do list and Google News India headlines page. The task list is shared by all visitors, and anyone who can reach the site can add, complete, or delete tasks.

## Run locally

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000>. Tasks are stored in `tasks.json` next to `app.py` by default; set `DATA_FILE` to change the location. The app listens on `0.0.0.0` and uses the `PORT` environment variable when set.

## Deploy on Render

1. In Render, create a **Blueprint** and connect this GitHub repository.
2. Review and deploy the `render.yaml` configuration.
3. Open the service URL shown in the Render dashboard.

The Blueprint uses Render's free web-service plan. Its filesystem is ephemeral: tasks may be lost when the service restarts or is redeployed. Use a paid Render service with a persistent disk if task storage must survive restarts. The public task list has no sign-in or access control.

The news feed is fetched on demand and cached for five minutes. It requires outbound access to Google News RSS; the page continues to serve if the feed is unavailable.
