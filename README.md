# BidAssurance

A contractor workspace for exploring HVAC work, saving jobs and preparing quotes. The Austin job board uses fictional listings and browser-local bids. Public bids shows collected procurement notices. Follow the issuer's instructions to bid on real work.

![Contractor dashboard](preview.png)

## Architecture

```text
TPWD / SAM.gov / RSS
        │
        ▼
pipeline/collect.py ── validates and replaces ──► data/opportunities.json
        │                                                 │ read only
        └── optional SMTP digest                           ▼
                                           GET /api/v1/opportunities
                                                         │
                                              webapp/static/ dashboard
```

The web server uses only the Python standard library. The one-shot collector runs independently, even when the app is stopped. The checked-in snapshot lets you start offline. A failed collection or validation leaves the prior feed available. Delivery failures occur after publication. Refresh feed retrieves the latest snapshot without running the scraper.

## Run on Windows

Use Python 3.10 or newer. From the repository root, double-click start.cmd or run the following command, then open [localhost:8080](http://localhost:8080).

```powershell
py -3 webapp/server.py
```

In a separate terminal, install the pipeline dependencies and collect notices.

```powershell
py -3 -m pip install -r pipeline/requirements.txt
py -3 pipeline/collect.py
```

Use pipeline/refresh.cmd for repeat runs. On macOS or Linux substitute python3 for py -3.

## Docker Compose

```sh
docker compose up -d webapp
docker compose run --rm --build ingestion
docker compose down
```

The containers share only the data directory. The web mount is read-only. Docker defaults to TPWD only. Use the native collector for persisted email delivery history and the Windows schedule.

## Feed contract

GET /api/v1/opportunities returns JSON with version 1, checked (UTC timestamp), sources (successful board names) and rows. Each row includes id, trade, excerpt, url (HTTPS), due (YYYY-MM-DD or empty) and zips (five-digit strings). Set BID_DATA_DIR to the same absolute directory in both processes to move the feed. A missing feed returns HTTP 503. Only the dashboard assets and feed are served.

The three default boards belong to Texas Parks and Wildlife. The collector checks robots.txt and scans HTML for HVAC keywords. It can miss PDF-only details and changed layouts. Verify ZIPs, closing times and addenda with the issuer. Manual portal links are separate from collected notices.

This is a local prototype without shared accounts or real bid delivery. Keep the server on localhost. Never publish private feed content or commit secrets.

## Tests

Run from the repository root with the web app running for the browser check.

```powershell
py -3 pipeline/test_collect.py
py -3 pipeline/test_publish.py
py -3 -m pip install playwright
py -3 -m playwright install chromium
py -3 tests/browser.py
```

## Optional integrations

Set optional environment variables outside the repository. Restart your terminal after changing Windows user variables. Do not commit credentials.

- SAM_API_KEY enables the [SAM.gov Opportunities API](https://open.gsa.gov/api/get-opportunities-public-api/) for Texas solicitations and combined notices posted in the last 30 days. Limited to 5,000 records per refresh. Check API quotas.
- SCHOOL_RSS, MUNICIPAL_RSS and PROPERTY_RSS each accept one trusted public HTTPS RSS 2.0 bid feed with accessible robots.txt. Use relevant Texas feeds only. The portal links in the app are for manual searches. Registration-only sites are not scraped.
- Exact ZIP matches use TX or Texas followed by a ZIP in the notice, or federal place-of-performance ZIP. A mailing ZIP may differ from the work site. Missing ZIPs appear only without filtering.

### Daily local refresh and alerts

After a successful manual refresh, run `./pipeline/schedule.ps1` in Windows PowerShell from the repository root. It registers BidAssuranceDaily for 7 AM local time under your logged-in account. Keep the folder in place. Inspect Last Run Result in Task Scheduler and remove the task there to stop it.

Email is off by default. For a single recipient configure Windows user environment variables ALERT_TO, SMTP_FROM, SMTP_HOST, SMTP_USER and SMTP_PASSWORD (use a dedicated app password, implicit TLS port 465). Local environment variables are readable by processes running as you. Set ALERT_ZIPS to comma-separated five-digit ZIPs or leave blank for all. Browser filters do not change alerts. Run pipeline/refresh.cmd to send the first matching digest. Only deadlines after today in Central time qualify. Successful sends record ID and deadline in .sent.json in the pipeline directory. Removing that file resets delivery history.

