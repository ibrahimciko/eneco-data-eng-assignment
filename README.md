# Country Data Fetcher

Fetches country data from vendor API for all countries that have airports.

> **Note:** The API endpoint (`code001.ecsbdp.com`) is not responding (connection timeout). The code is ready but cannot be tested against the actual API.

## Setup

```bash
uv sync
cp .env.example .env
# Edit .env and add your API_TOKEN
```

## Scripts

### 1. `get_unique_countries.py`

Extracts unique ISO country codes from airport data.

```bash
uv run python get_unique_countries.py \
    --airport-data-path airports.csv \
    --output-path unique_countries.csv
```

**Output:** CSV file with one column (`country`) containing ISO codes.

---

### 2. `fetch_countries_main.py`

Fetches country data from the API. Uses async requests with rate limiting (10 req/s by default).

**From CSV input:**

```bash
uv run python fetch_countries_main.py \
    --input unique_countries.csv \
    --output-dir ./output
```

**From comma-separated codes:**

```bash
uv run python fetch_countries_main.py \
    --codes US,NL,DE,FR \
    --output-dir ./output
```

**Output:**

- `countries_fetched.csv` — successful responses
- `countries_errors.csv` — failed requests (404s, timeouts, etc.)

**Options:**
| Flag | Default | Description |
|------|---------|-------------|
| `--rate-limit` | 10 | Requests per second |
| `--timeout` | 30 | Request timeout (seconds) |
| `--base-url` | `https://code001.ecsbdp.com` | API host |
| `--token` | `API_TOKEN` env var | Bearer token |

---

### 3. `upload_revenues.py`

Uploads empty `revenues.txt` to the vendor API (POST request).

```bash
uv run python upload_revenues.py
```

**Options:**
| Flag | Default | Description |
|------|---------|-------------|
| `--base-url` | `https://code001.ecsbdp.com` | API host |
| `--client-id` | `abc123` | Client ID |
| `--token` | `API_TOKEN` env var | Bearer token |

---

## Full Pipeline

```bash
# Step 1: Extract countries from airports
uv run python get_unique_countries.py \
    --airport-data-path airports.csv \
    --output-path unique_countries.csv

# Step 2: Fetch country data from API
uv run python fetch_countries_main.py \
    --input unique_countries.csv \
    --output-dir ./output

# Step 3: Upload revenues acknowledgment
uv run python upload_revenues.py
```

## Architecture

```
airports.csv
     │
     ▼
get_unique_countries.py  →  unique_countries.csv
                                   │
                                   ▼
                         fetch_countries_main.py
                                   │
                         ┌──────────┴──────────┐
                         ▼                     ▼
              countries_fetched.csv    countries_errors.csv
                                               │
                                               ▼
                                      upload_revenues.py
                                               │
                                               ▼
                                      POST revenues.txt
```

## Notes

- All API calls run concurrently but respect the rate limit
- Countries returning 404 are logged in the errors file (these are "missing from the broker platform")

## LLM Usage

This project was developed with LLM assistance (Claude). My contributions:

- **Architecture decisions**: async with rate limiting, pipeline structure, separation of concerns
- **Data flow design**: input/output file structure, error handling strategy, separate error CSV
- **Requirements analysis**: understanding the assignment, defining what "country with airport" means

The LLM assisted with implementation details and boilerplate code.
