# Flight Observatory — Flight Tracker

**Development and operating guide | Stage 3.6.6 Revised | 6 December 2026**

A personal live aircraft display and historical spotting observatory, designed to run on Windows during development and eventually on a low-cost Raspberry Pi kiosk. The current Linux prototype runs in VirtualBox with Debian 13, Weston and Cog 0.18.5.

## Contents

- [1. Windows / VS Code](#1-windows--vs-code)
- [2. VirtualBox installation from scratch](#2-virtualbox-installation-from-scratch)
- [3. Daily VM operation](#3-daily-vm-operation)
- [4. System architecture and components](#4-system-architecture-and-components)
- [5. Logs, statistics and diagnostics](#5-logs-statistics-and-diagnostics)
- [6. Troubleshooting](#6-troubleshooting)
- [7. Maintenance, security and deployment status](#7-maintenance-security-and-deployment-status)

## 1. Windows / VS Code

### First-time setup

Install Python 3, Git and VS Code (Python extension recommended). Open the existing `flight-tracker` project folder in VS Code, not its parent or a nested empty repository. The root should contain `app.py`, `tracker.py`, `requirements.txt`, `static/` and `templates/`.

Open **Terminal → New Terminal** (PowerShell). From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install psutil
```

If `python` is unavailable, try `py -3 -m venv .venv`. If PowerShell blocks activation, use the virtual environment interpreter directly (`.\.venv\Scripts\python.exe`) instead of changing machine-wide policy. Select `.venv\Scripts\python.exe` via VS Code's **Python: Select Interpreter** command. The base requirements specify Flask; psutil enables performance monitoring.

### Daily startup

```powershell
.\.venv\Scripts\Activate.ps1
python app.py --location scarborough --radius 60
```

Open <http://127.0.0.1:5000> in your browser. Leave the terminal running. Stop with Ctrl+C. Refresh with Ctrl+F5 after frontend changes. Restart Python after backend or reference-data changes. Do not start multiple instances writing the same logs.

Other examples:

```powershell
python app.py --location stockholm --radius 60
python app.py --location gothenburg --radius 60
python app.py --demo --location scarborough --radius 30
python app.py --help
```

Default radius is 30 nautical miles; valid range is 1–250. The default location is Scarborough if active. `--host` defaults to `127.0.0.1`, `--port` to `5000`. Demo uses synthetic aircraft and separate observation/route/performance files; it does not request live photos. Internet access is needed for live aircraft, route lookups and remote photos.

### Display controls

Use the Flight view for individual aircraft, the list view for multiple aircraft, Statistics for historical data and Diagnostics for service/performance metrics. The Photo/Route selector switches the live visual panel; maps show estimated airport-to-airport great-circle routes, not actual flown tracks. Settings include location, radius, aircraft filters, rotation interval, selection/sorting, units and theme. Graphite, Aviation, Light and Night themes are available. Use previous/next, pause/play, clickable dots and left/right/space keyboard shortcuts in the flight view. Kiosk mode hides interface chrome; fullscreen is separate. Browser preferences are local to each browser profile. Manage locations adds named latitude/longitude presets; removing a preset archives it without deleting its logs. Switch away from the active preset before removing it.

### Optional reference data (Windows or Linux)

Built-in metadata works without downloads, but is incomplete. Save these files in `reference/` (not the root), then restart Python:

| File | Download |
|---|---|
| airports.csv | https://davidmegginson.github.io/ourairports-data/airports.csv |
| airlines.dat | https://raw.githubusercontent.com/jpatokal/openflights/master/data/airlines.dat |
| planes.dat | https://raw.githubusercontent.com/jpatokal/openflights/master/data/planes.dat |

Optional custom `aircraft.csv`, `airlines.csv`, `airport_overrides.csv` use UTF-8 and header `code,name`. Check upstream licences and attribution requirements before redistribution. Reference files are intentionally excluded from the private Git repository in the current workflow; install them separately on each machine.

## 2. VirtualBox installation from scratch

### 2.1 Host and VM configuration

Install Oracle VirtualBox for Windows. The extension pack is not required for this setup. Download Debian 13 (Trixie) amd64 netinst ISO from https://www.debian.org/distrib/ . Create a VM named `flight-tracker`, Linux/Debian 64-bit, and select the ISO. Disable unattended installation.

| Setting | Value |
|---|---|
| RAM | 2048 MB for initial installation/build if needed; 512 MB for target test |
| CPUs | 4 virtual CPUs |
| Disk | 16 GB dynamically allocated |
| EFI | Off |
| Graphics | VMSVGA, 64 MB video memory, 3D off |
| Network | NAT |
| Pointing device | Default USB Tablet is reasonable; PS/2 Mouse was also tested |

The actual successful Cog build/test was reported at 512 MB. Extra RAM is optional if compilation struggles. This is an x86-64 VM, not ARM hardware emulation.

### 2.2 Debian installer

Use graphical or text install. Select your language, UK locale/keyboard as appropriate, hostname `flight-tracker`, blank domain. Leave root password blank to enable sudo for the first user. Create user `flightadmin` with your own strong password. Choose guided partitioning using the entire **virtual disk**, all files in one partition. Confirm changes only to the VM disk. Use a Debian mirror, blank HTTP proxy unless required. At software selection, deselect desktop environments and select only **SSH server** and **standard system utilities**. Install GRUB to the virtual disk. Reboot and eject the ISO if necessary.

At the VM console, log in and run:

```bash
sudo systemctl enable --now ssh
free -m
ping -c 3 deb.debian.org
```

### 2.3 SSH port forwarding

Power off the VM (`sudo poweroff`). In VirtualBox Settings → Network → Adapter 1 → Advanced → Port Forwarding add TCP rule SSH, host IP `127.0.0.1`, host port `2222`, guest IP blank, guest port `22`. Alternatively run in **Windows PowerShell** while powered off:

```powershell
& "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" modifyvm "flight-tracker" --natpf1 "SSH,tcp,127.0.0.1,2222,,22"
```

Use one method, not both. Start VM. In Windows PowerShell:

```powershell
ssh flightadmin@127.0.0.1 -p 2222
```

Verify the host key on first connection, then enter the Debian password. Linux commands below run **inside SSH**, where the prompt looks like `flightadmin@flight-tracker:~$`, not at a Windows `PS>` prompt. Each PowerShell window needs its own SSH connection after reboot.

### 2.4 Install dependencies and clone private repository

```bash
sudo apt update
sudo apt upgrade -y
sudo apt install -y git python3 python3-venv python3-pip curl
ssh-keygen -t ed25519 -C "flight-tracker-vm"
cat ~/.ssh/id_ed25519.pub
```

Use the default key path if it does not already exist; never overwrite an existing key without checking. A dedicated read-only deploy key is suitable for this VM. Copy only the public key to GitHub repository → Settings → Deploy keys → Add deploy key. Leave write access disabled. Never share the private key. Verify GitHub's SSH host fingerprint on first connection.

```bash
git clone git@github.com:YOUR-ACCOUNT/YOUR-REPOSITORY.git ~/flight-tracker
cd ~/flight-tracker
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install psutil
python app.py --location scarborough --radius 60
```

Replace the repository URL with your actual SSH clone URL. Stop with Ctrl+C after verifying the backend starts. Optional reference downloads:

```bash
mkdir -p reference
curl -fL https://davidmegginson.github.io/ourairports-data/airports.csv -o reference/airports.csv
curl -fL https://raw.githubusercontent.com/jpatokal/openflights/master/data/airlines.dat -o reference/airlines.dat
curl -fL https://raw.githubusercontent.com/jpatokal/openflights/master/data/planes.dat -o reference/planes.dat
```

### 2.5 Install kiosk display stack

```bash
sudo apt install -y --no-install-recommends weston cog fonts-dejavu
sudo apt install -y seatd libpam-systemd
sudo systemctl enable --now seatd
sudo usermod -aG video,render,seat flightadmin
sudo reboot
```

Weston is the Wayland compositor; seatd grants access to input/display devices; Cog is the lightweight WPE WebKit browser. No desktop environment or Chromium is required. The successful VM uses Weston software rendering (`pixman`). Reboot applies group membership. If a named group is absent, inspect `getent group video render seat` and resolve before proceeding.

### 2.6 Critical fix: Cog 0.18.5

Debian's tested stock Cog 0.18.4 rendered pages and hover effects but did not activate mouse clicks. Raw libinput and Wayland press/release events were present; a standalone HTML button reproduced the fault. Building Cog 0.18.5 fixed both the test button and Flight Tracker. `fdo` is a deprecated name for `wl`, not a useful alternative. Release notes: https://wpewebkit.org/release/cog-0.18.5.html .

Check available versions first:

```bash
apt-cache policy cog
apt-cache madison cog
```

If a suitable newer tested package is available, prefer that package. To reproduce the actual working source installation, enable Debian source repositories if necessary (`deb-src` entries matching your existing Trixie repositories in `/etc/apt/sources.list` or `Types: deb deb-src` in the applicable `.sources` file). Do not mix Debian releases. The tested VM already had source repositories enabled.

```bash
sudo apt update
sudo apt build-dep -y cog
git clone --branch 0.18.5 --depth 1 https://github.com/Igalia/cog.git ~/cog-source
cd ~/cog-source
meson setup build --prefix=/opt/cog-0.18.5 --buildtype=release
ninja -C build -j4
sudo ninja -C build install
/opt/cog-0.18.5/bin/cog --version
```

If build tools are missing, install `meson ninja-build build-essential`. If compilation runs out of memory, increase VM RAM temporarily or use `ninja -C build -j2`. The `/opt` prefix preserves the Debian-packaged browser for rollback. Expected tested version: `0.18.5+git-5d7c720 (WPE WebKit 2.48.3)`. A GLib `g_object_unref` warning was observed even with the working build; it is not by itself evidence of a failed install. Do not assume this exact version is the latest or appropriate forever; maintain security updates.

## 3. Daily VM operation

Start VirtualBox VM. Open four Windows PowerShell windows and connect each using `ssh flightadmin@127.0.0.1 -p 2222`.

### Window 1 — Weston

```bash
weston --shell=kiosk-shell.so --renderer=pixman
```

Leave running. Successful startup reports DRM display and kiosk shell. If starting over SSH fails due to seat permissions, use the VM console or check seatd and group membership.

### Window 2 — Flight Tracker

```bash
cd ~/flight-tracker
source .venv/bin/activate
python app.py --location scarborough --radius 60
```

Leave running. Flask serves the local interface on port 5000.

### Window 3 — Cog browser

```bash
export XDG_RUNTIME_DIR=/run/user/$(id -u)
ls "$XDG_RUNTIME_DIR"/wayland*
export WAYLAND_DISPLAY=wayland-1
/opt/cog-0.18.5/bin/cog --platform=wl http://127.0.0.1:5000
```

Use the actual socket shown by `ls` (ignore `.lock` files); `wayland-1` was correct on the tested VM. Open VirtualBox Manager → select running VM → Show. The browser renders inside the VM window, not PowerShell. Test mouse controls, photos, route maps, statistics and settings.

### Window 4 — Monitoring

```bash
free -m
ps aux --sort=-rss | head -12
watch -n 10 free -m
```

Ctrl+C stops `watch`. For swap/CPU activity use `vmstat 5` (first line is since boot; subsequent lines are interval measurements). For backend JSON use `curl http://127.0.0.1:5000/api/performance`.

### Shutdown and restart

Stop Cog and Python with Ctrl+C in their respective windows if practical, then run `sudo poweroff` in window 4. Do not abruptly power off from VirtualBox while databases/logs are being written. All SSH sessions disconnect. Startup is currently manual; no systemd application services or automatic kiosk recovery have been implemented.

## 4. System architecture and components

```text
adsb.fi live positions ──> Python worker ──> metadata enrichment
                             │                 │
HexDB routes / ADSBDB ──> route cache          │
                             ├──> observation CSVs ──> historical statistics
                             └──> Flask local API ──> HTML/CSS/JS browser
HexDB photo metadata ──> photo cache ──> browser loads remote image
Reference files + offline world geometry ──> airport names and route maps
psutil ──> performance CSV / diagnostics
```

| Component | Purpose |
|---|---|
| `app.py` | Flask server, background aircraft worker, settings, APIs, logging and integration |
| `tracker.py` | Original tracker utilities: HTTP JSON, distance, base presets, CSV fields; also legacy CLI |
| `cache.py` | SQLite route cache, rate limiting, HexDB primary and ADSBDB fallback |
| `metadata.py` | Airline/operator, aircraft names, category, rarity and reference imports |
| `photos.py` | Persistent photo metadata cache and throttled HexDB lookups |
| `aviation_stats.py` | Reads historical CSVs, groups observations into encounters and builds spotting collection |
| `aviation_geo.py` | Airport coordinates, geographic route summaries and distance calculations |
| `location_presets.py` | Named presets, validation, archive/restore and atomic JSON writes |
| `performance_monitor.py` | psutil sampling, rolling history, CSV and statistics timing |
| `templates/index.html` | Page structure and controls |
| `static/app.js`, `style.css` | Live interface, filters, carousel, preferences, themes and kiosk styling |
| `static/statistics.js`, `route-maps.js` | Historical charts, interactive maps and live route visual |
| `static/performance.js` | Performance panel and browser heap export |
| `static/world-land.json` | Offline Natural Earth land geometry; no paid map service required |
| `reference/` | Optional local airport, airline and aircraft datasets |
| `test_*.py` | Unit tests for statistics, geography, locations and photo cache |

### Data flow and limitations

- ADS-B positions: `https://opendata.adsb.fi/api/v3/lat/{lat}/lon/{lon}/dist/{radius}`. Worker targets a 10-second poll interval, but route work/network latency can delay it. Filters ground aircraft, missing coordinates, positions older than 60 seconds and aircraft beyond radius. Browser polls local state roughly every two seconds. Distance is from selected preset, not your GPS position.
- HexDB routes: `https://hexdb.io/api/v2/routes/{callsign}`. Positive and negative results cached 24 hours; approximately one primary request per second. HTTP 403/429 triggers a persistent 24-hour primary cooldown; other HTTP errors generally 60 seconds. ADSBDB fallback (`https://api.adsbdb.com/v0/callsign/{callsign}`) runs after primary not-found, with in-memory one-hour results and separate throttling. ADSBDB routes are displayed live but deliberately not retained in observation CSVs. Missing routes are normal, especially alphanumeric callsigns; never infer a route solely from aircraft registration.
- Photos: HexDB aircraft metadata (`https://hexdb.io/api/v2/aircraft/{hex}`); browser loads returned image URLs. Metadata cache: found 30 days, missing 24 hours, temporary errors 5 minutes; new lookups spaced 10 seconds, 403/429 cooldown normally at least 30 minutes (server retry instructions may affect timing). Route view avoids new photo lookups. Photos are not archived locally by the application; credit/link retained when available. A silhouette is the fallback.
- Classification: Passenger, Cargo, Military, Business, Helicopter, General aviation, Unknown. Military/business/general aviation/helicopter routes are marked not expected. Metadata and rarity are heuristic, not authoritative. Airport/airline names improve with optional references. Maps use estimated great-circle connections; not actual aircraft paths or guaranteed scheduled routes.

### Local HTTP endpoints

| Endpoint | Function |
|---|---|
| `GET /` | Interface |
| `GET /api/state` | Live aircraft, session history, diagnostics, presets |
| `POST /api/settings` | Location and radius |
| `POST /api/locations` | Add, remove/archive or restore preset |
| `GET /api/photo/<hexcode>` | Photo metadata for current live aircraft |
| `GET /api/statistics` | Historical statistics; location, period, category, operator, type filters |
| `GET /api/performance` | Backend performance snapshot |
| `GET /api/performance/download` | Download performance CSV |

## 5. Logs, statistics and diagnostics

### 5.1 Files and retention

```text
data/
  locations.json              # custom and archived presets
  live/
    scarborough-v2.csv        # current observation format (one per location)
    scarborough.csv           # older format, if present
    routes.sqlite             # primary route cache
    photos.sqlite             # photo metadata and counters
    performance.csv           # backend performance samples
  demo/                       # separate demo observations/routes/performance
```

Files are created as needed. CSVs append across restarts; no automatic log rotation is implemented. SQLite files are caches, not the primary spotting archive. Back up observation CSVs and locations JSON; stop application before copying databases. Do not merge demo with live data. Legacy and v2 CSVs are both read by statistics; avoid duplicating the same observations across files. Windows and VM histories are separate unless deliberately transferred.

### 5.2 Observation CSV columns

| Field | Meaning |
|---|---|
| utc | UTC observation timestamp |
| location | Stable preset identifier |
| hex | Aircraft transponder hexadecimal address |
| callsign | Broadcast flight identifier, not necessarily public flight number |
| registration | Aircraft registration when supplied |
| type | ICAO aircraft type code |
| altitude_ft | Reported barometric altitude in feet |
| speed_kt | Ground speed in knots |
| distance_nm | Distance from preset in nautical miles |
| origin, destination | Resolved airport codes, when retained |
| route_status | found, pending, stale, not_found, no_callsign, not_expected or not_logged |
| airline_like | Legacy callsign-pattern heuristic, not confirmed airline classification |
| category | Aircraft/operation classification |
| operator | Resolved operator name |
| aircraft_name | Human-readable aircraft type |
| rare | Heuristic rarity flag |
| route_source | HexDB, ADSBDB, Demo or blank |
| photo_status | Cached photo status at observation time; not proof the image rendered |

Legacy CSVs lack the final six fields. Statistics can re-enrich unknown metadata using current reference tables without rewriting old logs. `not_logged` means ADSBDB route information was intentionally withheld from the persistent CSV. `pending` is not a confirmed missing route; `stale` is an expired cached route used temporarily. Empty fields indicate unavailable data. Current latitude/longitude and track are in live state but not the observation CSV schema.

Each row is a sighting at one polling cycle, not a unique flight. Repeated rows for the same aircraft are expected. A plane visible for ten minutes can produce many observations. Do not count rows as distinct flights.

### 5.3 Historical statistics

Statistics combine legacy and v2 logs for the selected location. Observations are grouped by aircraft identity and callsign; a gap greater than 30 minutes starts a new encounter. The spotting collection counts distinct aircraft identities, while encounters count separate visits. Filters include all time, today (UTC), last 7/30 days, category, operator and type. Charts cover operators, types, airports, routes, hourly UTC activity, records, rare sightings and geographic summaries. Route counts depend on retained and resolved routes; missing coordinates reduce mapped coverage. These are observations within the chosen radius, not a complete record of airport traffic or actual flight movements. Rate and coverage depend on logging uptime and data completeness.

### 5.4 Terminal and service diagnostics

| Message / metric | Interpretation |
|---|---|
| `[ADS-B] scarborough: X received, Y displayed` | Raw provider records versus records passing local filters |
| `[ADS-B] ...error...` | Feed/network/parse failure; worker delays next attempt; previous data may be stale |
| `[ADSBDB] CALL: AAA -> BBB` | Successful secondary route lookup, live only |
| Flask `GET /api/state ... 200` | Browser polling successfully; normal repeated traffic |
| HTTP 404 | Missing resource/lookup; not necessarily an application fault |
| HTTP 403/429 | Provider access/rate limit; respect cooldown, do not repeatedly restart to bypass it |
| Worker stopped | Unexpected backend exception; inspect traceback and restart after fixing |
| Disconnected / stale | Browser cannot retrieve fresh state; check backend and network |
| Route hits/misses/requests/errors | Cache usage, lookup attempts and failures; misses can repeat while throttled |
| Passenger route coverage | Percentage of eligible passenger entries in bounded session history with found routes, not all historical observations |
| Photo requests/hits/cooldown | Persistent photo lookup activity and throttling; not a count of rendered photos |

Session history is bounded to 500 identity/callsign entries and resets when location/radius changes. Route diagnostic counters are process-local; photo counters persist in SQLite. Console output is not automatically saved to a separate application log file.

### 5.5 Performance logs

`performance.csv` samples approximately every 30 seconds when psutil is installed. The API retains the most recent 120 samples in memory (about one hour), while CSV appends all samples. Peak and average are sampled values for the current process run, not lifetime maxima.

| Field | Interpretation |
|---|---|
| utc | Sample timestamp in UTC |
| pid | Python process ID; changes after restart |
| uptime_s | Seconds since monitor started |
| python_rss_mib | Python resident physical memory, not whole-system RAM |
| python_cpu_pct | Python CPU utilisation since previous sample; may exceed 100% across cores |
| system_available_mib | OS estimate of memory available without heavy reclaim/swap |
| last_statistics_ms | Most recent historical statistics request duration; blank until used |

The performance API also reports total database and observation storage sizes, current-run peak/average RSS, and errors. Browser performance export (`browser-performance.csv`) is separate and records UTC and JavaScript heap where supported. WebKit may not expose `performance.memory`; blank heap values are expected and do not indicate zero memory. JS heap is not full browser memory.

### 5.6 Interpreting Linux memory

`free -m`: focus on **available**, not just free. Linux uses spare RAM for cache. `ps` RSS is per-process resident memory including shared pages; do not add RSS figures to estimate system usage. `vmstat 5`: watch `si`/`so` (swap in/out), CPU and idle. Some allocated swap is normal; sustained swapping, falling available RAM, OOM kills or sluggish interaction are warning signs.

Initial 512 MB VM measurements (Cog 0.18.4, before mouse fix):

| Stage | Used RAM | Available RAM |
|---|---:|---:|
| Bare Debian | 116 MiB | 346 MiB |
| Debian + backend | 159 MiB | 303 MiB |
| Full Weston + Cog + backend | 265 MiB | 198 MiB |

Usable RAM was 463 MiB. Full-stack swap was 64 MiB; Python RSS 26.9 MiB; WPE web process RSS 209.3 MiB. These are snapshots, not a controlled benchmark. Cog 0.18.5 subsequently worked with mouse input at 512 MB, but a fresh full memory benchmark and long-duration test remain outstanding. Windows Python measurements previously averaged around 29.5 MiB after roughly an hour; Windows RSS and Linux RSS are not directly comparable.

Suggested acceptance test: run for several hours, exercise photos/maps/statistics, record memory and swap at intervals, aim for at least 100 MiB available under typical load, check responsiveness and log growth. This is a project target, not a guaranteed hardware requirement. Avoid simultaneous heavy host LLM processing for clean VM benchmarks; monitor host temperatures and shut down gracefully if necessary.

## 6. Troubleshooting

| Symptom | Action |
|---|---|
| `id` not recognised / `export` fails | You are in Windows PowerShell; SSH into Debian first |
| SSH connection refused | Check VM running, SSH service and NAT forwarding |
| Weston cannot access DRM/TTY | Check seatd service, video/render/seat groups, reboot; try VM console |
| Cog cannot find Wayland display / backend | Start Weston first, inspect actual socket in `/run/user/$(id -u)`, export correct `WAYLAND_DISPLAY` |
| `fdo` deprecated | Use `--platform=wl` |
| Hover and Enter work, mouse clicks fail | Verify Cog version; use working 0.18.5 binary in `/opt` |
| Old page still displayed | Stop all Cog instances, verify backend, relaunch correct URL |
| Browser connection refused | Verify Python server and port using curl |
| Photos missing | Check photo status, rate limits, provider coverage and internet |
| Airport names missing | Install reference data and restart Python |
| Performance panel blank | Install psutil inside active virtual environment and restart |
| Statistics empty | Check location, filters, live/demo mode and CSV presence |

Useful commands inside Debian:

```bash
sudo systemctl status seatd ssh
id
ls /run/user/$(id -u)/wayland*
pgrep -a cog
curl -I http://127.0.0.1:5000
/opt/cog-0.18.5/bin/cog --version
dpkg -l | grep -E 'cog|wpe|weston'
```

If an old browser persists, Ctrl+C in window 3, then `pkill -x cog`, wait briefly and check `pgrep -a cog` before relaunching. This stops Cog instances for your user, not Flask or Weston.

### Independent mouse test (if needed)

In window 4 create a temporary standalone page:

```bash
mkdir -p /tmp/cog-test
cd /tmp/cog-test
cat > index.html <<'HTML'
<!doctype html><html><body>
<button style="font-size:32px" onclick="this.textContent='CLICK WORKED'">Click me</button>
<p id="status"></p><script>
for(const t of ['pointerdown','pointerup','mousedown','mouseup','click'])
 document.addEventListener(t,()=>document.getElementById('status').textContent+=' | '+t);
</script></body></html>
HTML
python3 -m http.server 8080 --bind 127.0.0.1
```

Stop Cog in window 3, then launch `/opt/cog-0.18.5/bin/cog --platform=wl http://127.0.0.1:8080`. Click should change button text. A directory listing means `index.html` is missing or the server started in the wrong folder. `/tmp` may be cleared on reboot. For raw input use `sudo apt install -y libinput-tools` then `sudo libinput debug-events`. For Wayland delivery stop Cog and launch with `WAYLAND_DEBUG=1` before its command; inspect `wl_pointer.button` events (272 left button, 1 pressed, 0 released). Stop test server and Cog when done, restart browser on port 5000.

## 7. Maintenance, security and deployment status

### Updating code

On Windows, commit and push tested changes via GitHub Desktop. In Debian, stop Python, then:

```bash
cd ~/flight-tracker
git status
git pull --ff-only
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install psutil
python -m unittest discover -v
python app.py --location scarborough --radius 60
```

Restart Cog or refresh after frontend changes. Resolve local modifications before pulling; never discard uncommitted work blindly. Keep `.venv/`, `__pycache__/`, `data/live/`, `data/demo/`, `data/locations.json`, SQLite files, downloaded reference datasets, logs, backups and ZIPs out of Git. Keep source, tests, requirements, README and required offline map geometry tracked. `.gitignore` does not untrack already committed files. Back up logs independently of Git.

### Security and data rights

Flask's development server is suitable for this local prototype, not an internet-facing production service. Keep default loopback binding; do not expose port 5000 publicly. SSH forwarding is loopback-only. Use a strong Debian password and dedicated read-only GitHub deploy key. Keep Debian/WPE WebKit patched; manually installed Cog requires separate update tracking. Respect API limits, provider terms, image attribution and reference/map licences. Verify redistribution rights before making a public or commercial product. Do not include credentials in README or Git.

### Current status and roadmap

- Windows development and live logging: working.
- Linux backend, Weston kiosk, Cog 0.18.5 rendering and mouse interaction: demonstrated in 512 MB VirtualBox VM.
- Full UI regression, updated memory benchmark, overnight stability: pending.
- Raspberry Pi Zero 2 W (512 MB ARM): target, not yet physically validated. VM does not prove ARM performance, graphics acceleration, Wi-Fi or thermal behaviour.
- Planned: consumer display mode, automatic view rotation, idle behaviour, Pi deployment, guided setup, enclosure and automatic startup/recovery. These are future features, not current capabilities.

### Documentation scope

This guide is based on the available cumulative stage archives through 3.6.6 Revised and the recorded successful VirtualBox setup. The private GitHub repository was not inspected directly; local changes after that archive may differ. Commands reproduce the observed workflow, but this guide has not been independently executed end-to-end on a fresh VM. The repository URL and credentials are intentionally placeholders/omitted. The exact latest package availability may change.

Flight Observatory 3.6.8 - incremental historical statistics
Apply over working 3.6.7. No dependencies or UI changes.
Files: aviation_stats.py, history_index.py, test_history_index.py.

CSV files remain authoritative and are never modified by the statistics engine.
On first statistics request, a disposable <location>-history-v2.sqlite index is
created in data/live (or data/demo). Subsequent requests import only newly appended
complete CSV records and recompute only affected identity/callsign groups. Filters,
encounters, collection, rankings, records and geography retain their existing semantics.
The index excludes withheld ADSBDB route endpoints. No new network requests.

The first request can take longer than the old engine. The index for the supplied
233730 observations occupied about 87 MiB. On the test host, peak process RSS was
about 110 MiB vs 463 MiB for the old engine; cold 4.89s, warm restart 0.066s,
new observation 0.088s. Actual Pi results will differ. Encounter summaries and
unique time buckets are still held in RAM; memory is not constant for unlimited history.
Growing files are assumed append-only. Replacement, truncation, and boundary changes
are detected; if editing CSVs in place, stop the application and delete the derived
index to guarantee a full rebuild. Incomplete trailing records are deferred until
newline completion. If an index becomes damaged, stop the application and delete
only the corresponding *-history-v2.sqlite file (and its journal if present).
Never delete the CSVs. Keep index files out of Git.

Tests: python -m unittest test_aviation_stats test_aviation_geo test_location_presets test_photos test_history_index
14 tests passed on test host; complete JSON output matched the old engine on the
supplied dataset and again after adding one observation in a separate test copy.

