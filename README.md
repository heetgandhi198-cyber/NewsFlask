# TaskPulse

TaskPulse is a static GitHub Pages website with private, cross-device task sync powered by Supabase. The public URL is <https://heetgandhi198-cyber.github.io/NewsFlask/> once GitHub Pages is enabled.

## Configure syncing

A Supabase project is required; the page cannot sync until it is configured.

1. Create a free project at <https://supabase.com/dashboard>.
2. Open the Supabase SQL Editor and run [`docs/supabase-schema.sql`](docs/supabase-schema.sql). Its row-level security policies ensure each signed-in user can access only their own tasks.
3. In **Project Settings → API**, copy the Project URL and the public publishable/anon key. Put them in `docs/config.js` as `url` and `anonKey`, then commit the change. These are public client values; never put a Supabase service-role/secret key in this repository.
4. In Supabase Auth, enable email/password sign-in and add the GitHub Pages URL to the allowed site and redirect URLs. Account confirmation may require users to verify their email before signing in.
5. In the GitHub repository, open **Settings → Pages**, select branch `main` and folder `/docs`, and save. The site should then publish at the URL above.

Sign in with the same account on each device. Task changes sync through Supabase and refresh on other devices within about 10 seconds. The Google News link opens Google News India in a new tab.

## Source code

- `docs/` is the public static website.
- `app.py`, `templates/`, and `render.yaml` are the separate Flask version for a server host; they are not used by GitHub Pages.

For local Flask development, install `requirements.txt` and run `python app.py`.
