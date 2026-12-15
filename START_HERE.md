# Operations and reproduction

Run from repository root after the README setup. Keep working copies and backups outside public web roots. The published build is a single file, generated from the allowlist in tools/build.py. Never publish the working directory.

## Daily data

1. Run `python tools/public_data.py` to regenerate the CVM and BCB snapshot. To reuse downloaded CVM files, put YYYY.zip files in a private folder and add `--archives /path/to/folder`. SGS still requires connectivity. The job checks identities, receipt dates, account scope, scale, duplicate rows, regressing versions and silent changes. Failure leaves the previous file. An amended reporting taxonomy requires review.
2. Run `python tools/build.py`. To update an existing static deployment, publish only dist/index.html. The live feed reads [the approved snapshot](https://raw.githubusercontent.com/DeveloperKauan/Calc-Rec/main/data/public.json) over HTTPS. Inspect the [weekday job](https://github.com/DeveloperKauan/Calc-Rec/actions/workflows/daily.yml) for last success. Do not force a conflicted push.
3. For personal research with authorized access, start `python tools/serve_market.py --open`. The four demo symbols use a requested five-year window. If the provider restricts history, set the authorized BRAPI_TOKEN in the service environment or shorten B3_HISTORY_RANGE. Never embed it in browser configuration. Fewer than 500 common returns block Atlas. Collection runs only while the service is running. For one-shot collection with the server stopped use `python tools/market_job.py`. Never run both writers concurrently.
4. Docker alternative on a trusted machine: copy .env.example to .env, restrict permissions, run `docker compose up --build -d` after building HTML. Monitor `http://127.0.0.1:8000/api/data-readiness`. Process health alone says nothing about quote age.
5. Stop the writer before backing up the private data directory including SQLite sidecars, private-state and nefin-raw. Use encrypted storage, a separate restricted account and a restore destination with no web access. Run `python tools/restore_drill.py data/market-cache.sqlite3` to copy the journal via SQLite backup, check integrity and compare two fresh collector instances. This drill covers the market journal. Keep separate thesis JSON exports. Restore a stopped deployment into a fresh directory, verify hashes and the prospective ledger before restarting.

## Quant reproduction

```sh
python tools/market_job.py
python -m pip install exchange_calendars==4.13.4
python tools/calendar_check.py data/market-cache.json
node tools/observed.js
python tools/nefin_market.py --verify-download
python tools/prospective.py verify --input data/prospective-registration.json
python tools/audit_prospective.py --receipt data/prospective-registration.json --archive data/nefin-raw
```

For the dated close check use `python tools/check_close.py 2026-12-14` or pass the B3 ZIP as a second argument. The comparison needs the date in brapi's three-month window. A later adjustment may legitimately differ. Use [the daily source](https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_D14122026.ZIP) and [the recorded hashes](reports/reconciliation.json). Return hashes identify a particular extraction. Rolling vendor windows do not guarantee historical reproducibility. NEFIN verification locks the original bytes and intentionally rejects later versions. Archive new source bytes separately via the service. Use `python tools/prospective.py status` before any scheduled tick. Never backfill.

## Financial QA

Install node-llama-cpp 3.22.4 in an isolated working copy with `npm install --no-save --package-lock=false node-llama-cpp@3.22.4`. Obtain [Qwen2.5 0.5B Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) file qwen2.5-0.5b-instruct-q4_k_m.gguf and compare its SHA-256 to reports/model.json. Run `node tools/evaluate.mjs /private/model.gguf tests/filings.json` on the release snapshot. The script overwrites the local report. For independent evaluation, freeze the code first, commission independently labeled questions in the same array format, keep the answers outside the prompts, verify every operand against the original filing and preserve all refusals. CPU inference has no API fee. Hardware cost is unmeasured.

## Execution and product

Download the [LOBSTER AMZN sample](https://php.lobsterdata.com/info/sample/LOBSTER_SampleFile_AMZN_2012-06-21_1.zip) for permitted research and run `python tools/lob.py /private/amzn.zip`. Verify the ZIP hash against reports/book.json. Use `python tools/community.py power` for the planning simulation. The [experiment protocol](docs/STUDIES.md) describes the separate authorization gate.
