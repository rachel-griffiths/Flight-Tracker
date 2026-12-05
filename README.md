# Flight Observatory — Stage 2
Python 3.10+, VS Code. Extract into a new folder. Stop Stage 1 before running live to avoid duplicate API traffic.

    python -m venv .venv

Activate on Windows PowerShell: `.\.venv\Scripts\Activate.ps1`; macOS/Linux: `source .venv/bin/activate`.

    python -m pip install -r requirements.txt
    python app.py --demo

Open http://127.0.0.1:5000. Ctrl+C stops the server. For live use:

    python app.py --location scarborough --radius 30

Stockholm and Gothenburg are also available. Settings are session-only. Use the browser buttons for radar, history, diagnostics, units, theme and fullscreen. Radar is approximate and not for navigation. Generic aircraft silhouette and a small airline-name dictionary are included, not actual liveries/logos. No map tiles or external browser assets.

One background worker polls adsb.fi every 10 seconds and enriches routes via HexDB. Shared SQLite route cache (positive and negative 24h TTL); stale routes marked; requests throttled to one per second, 60s error backoff and persistent 24h pause on 403/429. Diagnostics are session counters, including repeated cache checks, not unique flights. CSV logs under data/live; history in memory only, capped at 500. Demo data is separate. Stage 1 tracker.py is retained for reference, but uses its original separate cache. To reuse a Stage 1 cache, copy its routes.sqlite to data/live/routes.sqlite before starting (one location only; do not overwrite an existing cache). Aircraft metadata comes from ADS-B, so no extra metadata API calls or separate airport cache yet. No automatic provider fallback. No authentication: default localhost only; do not expose to internet. For trusted LAN testing use --host 0.0.0.0 only if you accept that anyone on that network can change settings. Flask development server is not production deployment.

Data providers: https://adsb.fi/ and https://hexdb.io/; personal use, subject to provider terms. Live routes are not independently verified. No API keys required by these endpoints as used in Stage 1.
