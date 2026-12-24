# Runbook and audit evidence

## Data contract

processor.csv contains payment_ref, event_utc (attempt time), amount (USD), currency, status (captured, pending or declined) and channel (web, point of sale or app). ledger.csv contains entry_id (journal ID), payment_ref, posted_utc (booking time), amount, currency and status (posted). All timestamps use UTC. The reference connects the two sources. Input files are immutable synthetic exports with SHA256 digests in 02_Raw_Data/MANIFEST.txt. SQL groups identical full rows and retains a copies count for audit. The run removed 50 repeated processor rows and 26 ledger repeats from calculations. A different journal ID always survives. One reference can have multiple debits. Normalize reference and status case and trim exterior spaces. Preserve 52 missing processor channels as Unknown.

Of 23,965 deduplicated processor rows, 1,187 declined and 269 pending are excluded. Monitor pending separately. The ledger has 22,516 distinct entries. Only USD posted debits are in scope. A missing ledger key receives its own journal ID as a case key. Never link by amount alone.

## Case file

case_id is the normalized payment reference or fallback journal ID. captured_at, first_post and last_post are UTC. first_id is the minimum ledger ID, a lookup aid. postings counts distinct retained entries. expected and booked are USD, with zero filling the absent side. delta is booked less expected. priority_usd is absolute delta. lag_hours measures time to first posting. cross_month identifies a December first posting with a linked capture. outcome gives one mutually exclusive classification. The dashboard uses all 307 review rows sorted by absolute delta.

## Verification

Python checks hashes, row counts, USD, posted status, uniqueness of capture keys and journal IDs, case uniqueness and all case-level expected amounts, booked amounts, posting counts and match flags against an independent pandas calculation using integer cents. For this positive-value snapshot, expected above zero identifies a capture. Reject new zero, negative or non-USD data for review before applying these rules. Inspect extremes before changing amounts. The largest exception is $1,463.30.

## Snowflake

Use the existing BANKING_ANALYTICS_DB under SYSADMIN with BANKING_WH. Run 06_Snowflake/Preflight.sql. If both counts agree, skip loading. For an empty table only, validate its staged file then run its individual COPY in 04_SQL/03_Load_Raw_Data.sql. Stop on errors or partial counts. Never force a reload. Run 04_SQL/04_Reconcile.sql only after confirming the project view names are safe to replace. Compare all six summary rows with 03_Cleaned_Data/summary.csv. The local runner uses DuckDB. Live Snowflake returned 24,015 and 22,542 raw rows and matched all six counts and dollar differences. The live worksheet uses IF NOT EXISTS to protect existing views.

## Power BI Desktop

Run powerbi.py after relocation to bind the local CSV path. Open 07_Power_BI/Close.pbip and refresh. One case table avoids a many-to-many join. Compare the four cards with Dashboard.html before filtering. Select Multiple postings and check 58 cases and $8,059.01 gross. Match rate ignores the outcome filter and follows channel. Do not publish until visual rendering and refresh have been checked. Microsoft JSON schema checks passed for the report definitions and project pointer. Desktop import and visual verification passed. The cards displayed 98.94%, 307, $28.36K and $3.68K.


