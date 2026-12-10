# Load test

Benchmark tooling inherited from pre-work: k6 simulates "registration opening", `seed.py` resets tables to 20 courses × 50 seats, and `verify.py` counts actual registration records to detect overbooking.

| File | Purpose |
|---|---|
| `k6/register.js` | `STUDENTS` virtual students submit within 10 seconds with random `requestId`s and ~10% double-clicks; Stage 3 polls `/status` |
| `seed.py` | Resets tables for a stage (table names read from stack outputs) |
| `verify.py` | Counts Registered students, overbooked seats (Overbooking), and duplicate registrations; cross-checks against k6 |
| `store.py` | Reads/writes DynamoDB tables for seed and verify |

Requires Python 3.12, `boto3`, an authenticated AWS CLI, and [k6](https://grafana.com/docs/k6/latest/set-up/install-k6/).

```powershell
cd project/tools/loadtest
python seed.py --stack ProjectStage1
$env:TEST_KEY = <run TestKeyCommand from ProjectAuth stack outputs>
k6 run -e BASE_URL=<ApiUrl>test/stage1 -e TEST_KEY=$env:TEST_KEY -e STUDENTS=1000 k6/register.js
python verify.py --stack ProjectStage1 --k6-summary k6-summary.json
```

k6 targets the test route `/test/<stage>/register`: it accepts `studentId` in the request body without authentication, but requires the secret key (`x-test-key` header). Switch stages via `BASE_URL` (`test/stage1`, `test/stage2`, `test/stage3`).

## k6 Parameters (`-e NAME=value`)

| Variable | Default | Description |
|---|---|---|
| `BASE_URL` | `http://127.0.0.1:8000/test/stage3` | Test route for the target stage |
| `TEST_KEY` | `local` | Secret key for the test route (local server uses `local`) |
| `STUDENTS` | `1000` | Number of virtual students |
| `DURATION` | `10s` | Time window during which students submit requests |
| `DOUBLE_CLICK` | `0.1` | Fraction of students sending 2 concurrent clicks (same `requestId`) |
| `POLL_INTERVAL` / `POLL_TIMEOUT` | `1` / `60` seconds | Stage 3: `/status` polling interval and maximum wait time |
| `PRE_VUS` | `= STUDENTS` | Number of pre-allocated VUs |
| `SUMMARY_PATH` | `k6-summary.json` | Output JSON summary file |

Stage 3 requires roughly 1.8 GB of RAM for 5,000 VUs. If the report shows `dropped (insufficient VUs)` greater than 0, that run is invalid.
