# Job Hunter Scrap

Python job collector using Jobicy's public RSS feed. The main app stores jobs
in the **XAMPP MariaDB/MySQL server**, not SQLite. The old `jobs.sqlite3` file
is only a backup from before the migration.

## MySQL setup

XAMPP's MariaDB server on this computer uses port **3307**. Start the MySQL
module in XAMPP before using the database-backed commands. Apache is not
needed. The database `job_hunter`, table `jobs`, and a dedicated local account
have already been created. Its connection is in the private `database.env`
file; do not share or commit that file.

Install dependencies in a fresh checkout with:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\setup_mysql.py --port 3307
```

Only run `setup_mysql.py` for a new installation. The existing setup rejects
repeat runs. If your MySQL root account has a password, set the
`MYSQL_ADMIN_PASSWORD` environment variable before setup.

## Collect, search, and export

From this folder in PowerShell:

```powershell
.\.venv\Scripts\python.exe .\job_hunter.py collect
.\.venv\Scripts\python.exe .\job_hunter.py search --keyword Python --location EMEA --limit 10
.\.venv\Scripts\python.exe .\job_hunter.py export --keyword Python --output .\python_jobs.csv
```

`collect` updates existing jobs rather than duplicating them. The database
records when each job was first and last seen. Jobs that disappear from the
feed remain in history; check a job page before applying.

## New jobs report and daily schedule

```powershell
.\.venv\Scripts\python.exe .\job_hunter.py collect --new-output .\new_jobs.csv
```

Add `--keyword Python` or `--location Worldwide` to filter the report. The
full feed still goes into MySQL. `new_jobs.csv` is replaced on each run; a
header-only file means no new matching jobs were found.

The Windows task `JobHunterScrap Daily` runs every day at **9:17 AM Pakistan
time** and also runs when this Windows user signs in, so a missed morning run
can catch up. It writes `new_jobs.csv`. The task runs in the current Windows
user session, so collection needs the computer on, a signed-in user, and
internet access. Check status with:

```powershell
schtasks /Query /TN "JobHunterScrap Daily" /V /FO LIST
```

For a manual daily run:

```powershell
powershell -ExecutionPolicy Bypass -File .\update_daily.ps1
```

## Local dashboard

To start the UI in the background and keep it available after the terminal closes:

```powershell
powershell -ExecutionPolicy Bypass -File .\start_ui.ps1
```

This also starts XAMPP MySQL if it is not running. Reload
`http://127.0.0.1:8765/` after it prints `UI ready`. Run the same command
again if you restart Windows; it will reuse an already running server.

For a foreground UI session instead:

```powershell
.\.venv\Scripts\python.exe .\dashboard.py
```

Open `http://127.0.0.1:8765/` in a browser. The UI includes:

- **Overview:** total jobs, companies, locations, categories, and collection status.
- **All jobs:** keyword, location, and category filters; sorting; pagination; job details.
- **Downloads:** CSV or JSON for the current filtered results.
- **Refresh jobs:** fetch the Jobicy feed, update MySQL, `new_jobs.csv`, and `jobs.json`.
- **Latest new jobs:** links found during the most recent collection run.
- **LinkedIn file:** upload a Jobs page saved as HTML and download its extracted links.

Press `Ctrl+C` in the foreground terminal to stop that session. It only listens on your own
computer (`127.0.0.1`). XAMPP's MySQL module must be running to browse the
database. The refresh button is protected against unintended form submissions.

## JSON snapshot without a database

```powershell
python .\scrape_to_json.py
```

This downloads the current feed into `jobs.json`. It does not use MySQL.

## Other scripts

`collect_job_links.py` downloads link and title data into CSV. `linkedin_links.py`
extracts links from a manually saved LinkedIn Jobs HTML page. LinkedIn does
not allow automated scraping under its current terms.

Run local tests with `.\.venv\Scripts\python.exe -m unittest -v`.
Source and fair-use rules: https://jobicy.com/jobs-rss-feed
