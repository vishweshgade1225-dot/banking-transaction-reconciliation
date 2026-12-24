# Banking transaction reconciliation

**Snowflake SQL · Python · DuckDB · pandas · Power BI**

Can Finance close November when the ledger shows $3,682.53 more than the payment processor? This project reconciles **46,557 synthetic source rows** for a fictional bank. It traces the balance difference to individual payments and gives Operations a prioritized list of cases to investigate.

[Download the project](https://github.com/vishweshgade1225-dot/banking-transaction-reconciliation/archive/refs/heads/main.zip) · [Reconciliation SQL](04_SQL/04_Reconcile.sql) · [Python checks](05_Python/reconcile.py) · [Power BI project](07_Power_BI) · [Exception queue](03_Cleaned_Data/exceptions.csv)

![Reconciliation dashboard showing the match rate, exception count and dollar differences by cause](10_Dashboard_Screenshots/overview.png)

## What Finance should know

**22,270 of 22,509 captured payments matched exactly once for the correct amount (98.94%).** The remaining 239 captures need review. Another 68 ledger cases have no linked capture. Some may refer to the same underlying payments, so the 307 cases should stay open until Operations can trace the missing links.

| Exception | Cases | Posted minus expected | First action |
|---|---:|---:|---|
| No linked posting | 119 | −$12,332.75 | Trace settlement confirmations |
| Multiple postings | 58 | +$8,059.01 | Verify distinct journal IDs |
| Ledger only | 35 | +$4,602.58 | Check processor extract coverage |
| Missing reference | 33 | +$3,327.19 | Recover the payment reference |
| Amount mismatch | 62 | +$26.50 | Compare amounts with posting instructions |
| **Total** | **307** | **+$3,682.53** | |

The ledger recorded $2,630,054.25 against $2,626,371.72 captured. Offsetting differences make the net figure look small. Absolute differences sum to **$28,357.03**, a measure of review volume. Neither figure establishes a financial loss.

## Investigating a possible double posting

Payment **PAY790674** had one $1,463.30 capture and two ledger entries totaling $2,926.60. A direct join would repeat the captured amount twice and could hide the discrepancy. The SQL groups ledger entries by reference first, keeps their count, and compares the total with the single capture. Operations should inspect both journal entries before recommending a reversal.

![Operations queue filtered to the 58 multiple-posting cases, sorted by absolute difference](10_Dashboard_Screenshots/investigation.png)

Both screenshots show the standalone HTML dashboard. Open **Dashboard.html** from the extracted ZIP to filter by outcome or channel, search references, and export selected cases. The top cards describe the full cohort while the queue totals follow the filters.

## How the reconciliation works

1. **Load** 24,015 processor rows and 22,542 ledger rows as text. Keep the source files unchanged and verify their hashes.
2. **Clean** reference and status fields. Collapse 50 identical processor repeats and 26 ledger repeats while retaining distinct journal IDs. Exclude 1,187 declined and 269 pending attempts from the capture denominator.
3. **Match** using a full outer join. Give each ledger entry without a reference a separate case ID. A match requires a single posted debit with the same normalized key and amount.
4. **Verify** SQL results against independent pandas calculations in integer cents. Snowflake and the local run agreed on counts and dollar differences for all six outcomes, including matches.

**Cutoff matters.** This analysis follows November 2026 purchases through December 2 UTC. Sixty-seven exact matches posted in December. A November-only ledger extract would have missed them.

## Reproduce locally

Use Python 3.12 from the repository root. The included synthetic files support a full local run without a Snowflake account.

```bash
python -m pip install -r requirements.txt
python 05_Python/reconcile.py
python 05_Python/dashboard.py
```

The first script checks input integrity, rebuilds the [case table](03_Cleaned_Data/cases.csv) and [summary](03_Cleaned_Data/summary.csv), and prints PASS when the independent checks agree. The second rebuilds the dashboard.

**Power BI Desktop** — In a fresh local copy, run `python 05_Python/powerbi.py` to generate the model with your local CSV path. Open [Close.pbip](07_Power_BI/Close.pbip) and refresh. The report imports a CSV snapshot. The generator rewrites the report definitions, so preserve any custom edits first.

**Snowflake** — Use an isolated training database. Run [setup](04_SQL/01_Setup.sql) and [table creation](04_SQL/02_Create_Raw_Tables.sql), then follow the upload pause in [the load script](04_SQL/03_Load_Raw_Data.sql). Check counts before running [the reconciliation](04_SQL/04_Reconcile.sql), which replaces the three project views.

[Data dictionary and audit controls](09_Documentation/Controls.md) · [Executive briefing](09_Documentation/Briefing.html)

*Portfolio simulation developed with AI assistance. All payment records are synthetic. No customer data or production systems are represented.*
