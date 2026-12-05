Flight Observatory 3.5 — Historical statistics and collection
Install over Stage 3.4.2, preserving data/, reference/, cache.py, tracker.py and photos.py.
Stop Flask, extract this ZIP into your project directory, restart normally, and Ctrl+F5.
Statistics reads data/live/<location>.csv and <location>-v2.csv (demo uses data/demo).
No migration or dependencies. No new external requests. Existing files are read only.
Use the Statistics tab; choose location and period independently of the live view.
Refresh is manual (also runs when opening the tab or changing filters).
Encounter = same hex (registration fallback) and callsign, with <=30 minutes between observations. Exact duplicate timestamps for that identity/callsign are deduplicated across logs. UTC dates use encounter start. Counts are estimates, not guaranteed flight identities. Observed hours are occupied ten-second bins across all categories; empty skies and downtime cannot be distinguished. Rates can be inflated. Legacy metadata is enriched using local reference files. Route tables omit withheld ADSBDB routes. Photo status reports logged lookup status, not browser image delivery. Collection is one row per identity in selected filters; choose All time for lifetime history. Historical files are scanned on demand and cached until changed; very large logs may need future indexing.
Run python -m unittest test_aviation_stats for local synthetic tests.
No geographic maps, achievements or collection image retrieval in this version.
