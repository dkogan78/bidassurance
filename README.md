# BidAssurance

A contractor-side prototype for finding local HVAC work and quoting jobs.

![Austin demo board](preview.png)

Open index.html in a browser. Filter by service and distance, open a listing and enter a price and start date. Use My bids to revise or withdraw a proposal.

Six fictional jobs use sample distances from downtown Austin. Bids are saved in browser local storage when available. There is no server, customer delivery or account system. Use sample data only.

## Public bids

Open Public bids for a separate Texas-wide snapshot. Select Past deadlines to inspect historical matches. Search covers the displayed excerpt, trade and ID. Verify details and submit on the issuer's website. These listings do not use the simulated bid form.

### Refresh on Windows

Extract the ZIP and install Python 3.10+ with the Python launcher. In PowerShell in the extracted folder, run once:

    py -3 -m pip install -r requirements.txt

Double-click refresh.cmd to fetch all enabled boards and open the updated index.html. On other systems use python3 -m pip install -r requirements.txt and python3 collect.py. Reload any open tab. A hosted copy requires redeploying the updated HTML.

### Sources and coverage

The default collector checks robots.txt and reads Texas Parks and Wildlife construction, services and goods boards. It matches HVAC terms in HTML, skips unnumbered matches, merges TPWD IDs and embeds the latest results in index.html. If a configured request fails the previous snapshot stays in place. Past notices disappear when removed by the issuer. Format changes, addenda, PDF-only work and missing dates can affect results. Check the source before bidding.

Set optional environment variables outside the repository. Restart your terminal after changing Windows user variables. Do not commit credentials.

- SAM_API_KEY enables the [SAM.gov Opportunities API](https://open.gsa.gov/api/get-opportunities-public-api/) for Texas solicitations and combined notices posted in the last 30 days. Limited to 5,000 records per refresh. Check API quotas.
- SCHOOL_RSS, MUNICIPAL_RSS and PROPERTY_RSS each accept one trusted public HTTPS RSS 2.0 bid feed with accessible robots.txt. Use relevant Texas feeds only. The portal links in the app are for manual searches. Registration-only sites are not scraped.
- Exact ZIP matches use TX or Texas followed by a ZIP in the notice, or federal place-of-performance ZIP. A mailing ZIP may differ from the work site. Missing ZIPs appear only without filtering.

### Daily local refresh and alerts

After a successful manual refresh, run `./schedule.ps1` in Windows PowerShell from the extracted folder. It registers BidAssuranceDaily for 7 AM local time under your logged-in account. Keep the folder in place. Inspect Last Run Result in Task Scheduler and remove the task there to stop it.

Email is off by default. For a single recipient configure Windows user environment variables ALERT_TO, SMTP_FROM, SMTP_HOST, SMTP_USER and SMTP_PASSWORD (use a dedicated app password, implicit TLS port 465). Local environment variables are readable by processes running as you. Set ALERT_ZIPS to comma-separated five-digit ZIPs or leave blank for all. Browser filters do not change alerts. Run refresh.cmd to send the first matching digest. Only deadlines after today in Central time qualify. Successful sends record ID and deadline in .sent.json beside the app. Removing that file resets delivery history.

Run `py -3 test_collect.py` for offline fixture checks. These do not send mail or call SAM.gov.
