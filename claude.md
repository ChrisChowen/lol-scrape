## claude.md — League of Legends u.gg Data Scraper Plan

### **Purpose**

We are building a **draft helper / assistant tool** for League of Legends.
It will suggest optimal champion picks during live drafts using:

- Duo combinations (e.g., ADC + Support synergies)
- Matchup winrates & counters
- Tier list / overall winrate data

**Phase 1 goal**:
Implement `collectChampionData(champion_slug)` in Python to scrape, clean, validate, and save **all relevant u.gg data** for a given champion.

---

## **Data Sources & Requirements**

### 1. **Duo Data**

**Example page:**
`https://u.gg/lol/champions/caitlyn/duos`

**Table columns to collect:**

- Rank
- Role
- Duo Champion
- Duo Win Rate
- Gold @15
- XP @15
- CS @15
- Team Gold @15
- Matches

**Filters to iterate over:**

- **Role**: top, jungle, middle/mid, bot/adc, support (normalize synonyms)
- **Rank**: `all`, `platinum_plus`, `master_plus`
- **Patch**: all available patches from dropdown (must scrape programmatically)

**Example filtered URL:**
`https://u.gg/lol/champions/caitlyn/duos?role=adc&rank=platinum_plus&patch=15_15`

---

### 2. **Counter Data**

**Example page:**
`https://u.gg/lol/champions/caitlyn/counter`

Contains **three separate lists** (store separately):

- Best Picks vs Caitlyn
- Worst Picks vs Caitlyn
- Best Lane Counters vs Caitlyn

**Each row contains:**

- Champion Name
- Winrate %
- Matches

**Filters:** same role, rank, and patch logic as duos.

**Example filtered URL:**
`https://u.gg/lol/champions/caitlyn/counter?role=adc&rank=platinum_plus&patch=15_15`

---

### 3. **Tier List Data**

**Example base page:**
`https://u.gg/lol/tier-list`

**Fields to collect:**

- Rank
- Role
- Champion
- Tier
- Win Rate
- Pick Rate
- Ban Rate
- Counter Picks (as raw string for now)
- Matches

**Roles to iterate over:**

- top-lane
- jungle
- mid-lane
- adc
- support
- all-roles (if available)

**Example filtered URL:**
`https://u.gg/lol/adc-tier-list?rank=master_plus&patch=15_16`

---

## **Implementation Plan**

### Step 1 — **Patch Discovery**

- Visit a base page (e.g., Caitlyn duos)
- Parse patch dropdown `<select>` values
- Store as ordered list `[15_16, 15_15, …]`
- Use for all scraping loops

---

### Step 2 — **Role Normalization**

- Map synonyms to canonical form:

  ```python
  ROLE_MAP = {
      "bot": "adc",
      "adc": "adc",
      "mid": "middle",
      "middle": "middle",
      "jng": "jungle",
      "jungle": "jungle",
      "sup": "support",
      "support": "support",
      "top": "top"
  }
  ```

---

### Step 3 — **Scraping Approach**

- **Preferred:** Discover and call underlying JSON endpoints u.gg uses for rendering (faster, less fragile).
- **Fallback:** Use Playwright (headless Chromium) to render pages and extract tables.
- Rotate User-Agent, add random delay between requests.
- Force locale to `en-US`.

---

### Step 4 — **Data Cleaning**

- Remove `%` symbols, convert numbers to `float` or `int`
- Parse `12.3K` → `12300`
- Store all winrates as 0–100 floats
- Ensure `patch` stored as `15.16` and slug `15_16`
- Keep `matches` as integer for filtering later

---

### Step 5 — **Data Storage**

- **Schema:**

  - **duos**: `(champion_id, duo_champion_id, role, rank, patch, winrate, gold15, xp15, cs15, team_gold15, matches, scraped_at, source_url)`
  - **counters**: `(champion_id, opponent_id, role, rank, patch, list_type, winrate, matches, scraped_at, source_url)`
  - **tiers**: `(role, champion_id, rank, patch, tier, winrate, pickrate, banrate, counter_picks_raw, matches, scraped_at, source_url)`

- Save to CSV & Parquet
- Keep **raw HTML/JSON** in `/raw` folder for reproducibility

---

## **Testing & Validation Process**

### Unit Tests

- Test HTML/JSON parsing on frozen snapshots
- Verify column mapping is consistent even if u.gg changes CSS classes
- Check role & patch loops generate expected URLs

### Data Sanity Checks

- Winrates are within 0–100
- Matches ≥ 0
- No duplicate `(champion, role, rank, patch, list_type, duo/opponent)` combos
- Sample sizes (matches) preserved

### Manual Spot Checks

- Compare top 3 and bottom 3 rows with live u.gg site for a few champions/patches

---

## **Logging**

- Use `logging` module in INFO level for:

  - Current champion, role, rank, patch being scraped
  - Page load success / failure
  - Number of rows parsed

- Use WARNING for:

  - Empty tables
  - Unexpected HTML changes

- Save logs to `logs/YYYY-MM-DD.log`

---

## **Iteration & Recovery**

- If parsing fails for a given filter:

  - Log the failure
  - Save page HTML in `/errors` for review
  - Continue scraping other combinations

- Adjust selectors & parsing logic as needed
- Rerun only failed segments using cached patch/role lists

---

## **Function Contract**

```python
def collectChampionData(champion_slug: str) -> dict:
    """
    Scrapes duo, counter, and tier list data for a given champion
    across all roles, ranks, and patches (Ranked Solo, all regions).
    Returns structured dict and saves cleaned CSV/Parquet to disk.
    """
```

---

## **Future Enhancements**

- Add Flex queue and regional splits
- Bayesian winrate smoothing based on matches
- Incremental scraping (only new patches)
- Automated alert if selectors break
