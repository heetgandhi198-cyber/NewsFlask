# TaskPulse

TaskPulse is published as a static website using GitHub Pages. The public site is at <https://heetgandhi198-cyber.github.io/NewsFlask/>.

## Private browser-based tasks

The GitHub Pages version saves tasks in the browser's local storage. Tasks are not sent to a server, and other site visitors cannot see them. They remain tied to that browser and device, do not sync, and are removed if the browser's site data is cleared. The Google News link opens Google News India in a new tab.

## Source code

- `docs/index.html` is the public, static GitHub Pages site. It needs no hosting account beyond GitHub and no build step.
- `app.py`, `templates/`, and `render.yaml` are the Flask version for a server host. That version supports separate username/password accounts, but requires a backend host and stores accounts/tasks on its filesystem. The free Render setup in `render.yaml` has ephemeral storage.

For local Flask development, install `requirements.txt` and run `python app.py`.
