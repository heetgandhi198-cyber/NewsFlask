# TaskPulse

A Flask to-do list and Google News India headlines page. Visitors can create accounts, and each account has a private task list. Usernames must be 3-32 letters, numbers, dots, dashes, or underscores; passwords must be 12-128 characters. Passwords are stored as hashes, and sign-in uses secure, HTTP-only session cookies.

## Run locally

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000>. Users and tasks are stored in `tasks.json` next to `app.py` by default; set `DATA_FILE` to change the location. The app listens on `0.0.0.0` and uses the `PORT` environment variable when set. For non-local deployments, configure a strong random `SECRET_KEY`.

## Deploy on Render

1. In Render, create a **Blueprint** and connect this GitHub repository.
2. Review and deploy the `render.yaml` configuration. It generates a secret key for signed login sessions.
3. Open the service URL shown in the Render dashboard.

The Blueprint uses Render's free web-service plan. Its filesystem is ephemeral: accounts and tasks may be lost when the service restarts or is redeployed. Use a paid Render service with a persistent disk if the data must survive restarts. There is no password-reset flow, so accounts cannot be recovered if the deployment's data is lost.

The news feed is fetched on demand and cached for five minutes. It requires outbound access to Google News RSS; the page continues to serve if the feed is unavailable.
