# League of Legends u.gg Data Scraper

A comprehensive Python scraper for collecting League of Legends champion data from u.gg, including duo combinations, counter picks, and tier list information across all roles, ranks, and patches.

## Features

- **Duo Data**: Scrapes champion synergy data including winrates, gold@15, XP@15, CS@15, and team gold statistics
- **Counter Data**: Collects counter-pick information including best picks vs champions, worst picks, and lane counters  
- **Tier List Data**: Gathers tier list rankings with winrates, pick rates, ban rates, and counter picks
- **Multi-dimensional Coverage**: Scrapes across all roles (top, jungle, middle, adc, support), ranks (all, platinum+, master+), and available patches
- **Robust Data Storage**: Saves data in both CSV and Parquet formats with comprehensive metadata
- **Error Handling**: Includes logging, error recovery, and raw content preservation for debugging
- **Data Validation**: Built-in validation utilities to ensure data quality

## Installation

1. Clone or download the repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Install Playwright browsers:
```bash
playwright install chromium
```

## Usage

### Basic Usage

```python
from lol_scraper import collectChampionData

# Scrape all data for a champion (this will make many requests!)
result = collectChampionData("caitlyn")

print(f"Collected:")
print(f"- {len(result['duos'])} duo entries")
print(f"- {len(result['counters'])} counter entries")  
print(f"- {len(result['tiers'])} tier list entries")
```

### Testing

Run the test script to verify functionality:

```bash
python test_scraper.py
```

This will:
- Test patch discovery
- Run limited scraping tests
- Optionally run full data collection (with user confirmation)

### Data Validation

Validate scraped data quality:

```bash
python data_validator.py caitlyn
```

This will check for:
- Invalid winrate values (outside 0-100%)
- Negative match counts
- Duplicate entries
- Invalid patch formats
- Invalid role values
- Missing required columns

## Project Structure

```
LoLScrape/
├── lol_scraper.py      # Main scraper implementation
├── test_scraper.py     # Test script
├── data_validator.py   # Data validation utilities
├── requirements.txt    # Python dependencies
├── CLAUDE.md          # Project specifications
├── README.md          # This file
├── data/              # Output data files (CSV/Parquet)
├── logs/              # Scraping logs
├── raw/               # Raw HTML/JSON content for debugging
└── errors/            # Error content for troubleshooting
```

## Data Schema

### Duo Data
- `champion_id`: Champion slug (e.g., "caitlyn")
- `duo_champion_id`: Duo partner champion slug  
- `role`: Champion role (top, jungle, middle, adc, support)
- `rank`: Rank filter (all, platinum_plus, master_plus)
- `patch`: Game patch (e.g., "15.16")
- `winrate`: Win percentage (0-100)
- `gold15`, `xp15`, `cs15`, `team_gold15`: 15-minute statistics
- `matches`: Sample size
- `scraped_at`: Timestamp
- `source_url`: Original u.gg URL

### Counter Data  
- `champion_id`: Champion being analyzed
- `opponent_id`: Counter-pick champion
- `role`, `rank`, `patch`: Same as duo data
- `list_type`: Type of counter list (best_picks, worst_picks, lane_counters)
- `winrate`: Win percentage against the opponent
- `matches`: Sample size
- `scraped_at`, `source_url`: Metadata

### Tier List Data
- `role`: Role being analyzed
- `champion_id`: Champion in tier list
- `rank`, `patch`: Same as above
- `tier`: Tier ranking (S+, S, A+, etc.)
- `winrate`, `pickrate`, `banrate`: Performance statistics
- `counter_picks_raw`: Raw counter-pick text
- `matches`: Sample size
- `scraped_at`, `source_url`: Metadata

## Configuration

Key configuration options in `lol_scraper.py`:

- `ROLES`: List of roles to scrape
- `RANKS`: List of rank filters to use  
- `USER_AGENTS`: Rotation of browser user agents
- `BASE_URL`: u.gg base URL
- Random delays between requests (0.5-2.0 seconds)

## Rate Limiting & Ethics

The scraper includes several measures to be respectful to u.gg:

- Random delays between requests (0.5-2 seconds)
- User agent rotation
- Graceful error handling
- Comprehensive logging

⚠️ **Important**: A full champion scrape makes hundreds of requests. Use responsibly and consider u.gg's server load. For development/testing, use the limited test functions.

## Error Handling

The scraper includes robust error handling:

- **Logging**: All activities logged to `logs/YYYY-MM-DD.log`
- **Raw Content**: HTML/JSON saved to `raw/` directory for debugging
- **Error Content**: Failed pages saved to `errors/` directory with error details
- **Graceful Failures**: Individual request failures don't stop the entire scraping process

## Limitations & Future Improvements

Current limitations:
- CSS selectors may need updates if u.gg changes their HTML structure
- Only scrapes Ranked Solo queue data
- No incremental updates (always scrapes all patches)

Planned improvements:
- JSON API endpoint discovery for faster, more reliable scraping
- Incremental scraping (only new patches)
- Support for Flex queue and regional data
- Automated selector maintenance

## Contributing

When contributing:
1. Test changes with `test_scraper.py`
2. Validate data quality with `data_validator.py`  
3. Update selectors if u.gg HTML structure changes
4. Follow existing logging and error handling patterns

## License

This project is for educational purposes. Respect u.gg's terms of service and use responsibly.