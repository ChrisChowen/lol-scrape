"""
League of Legends u.gg Data Scraper

Scrapes duo, counter, and tier list data for LoL champions from u.gg
across all roles, ranks, and patches.
"""

import logging
import re
import time
import random
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from urllib.parse import urljoin, urlparse
import json

import requests
from bs4 import BeautifulSoup
import pandas as pd
from playwright.sync_api import sync_playwright, Page, Browser
from champion_ids import CHAMPION_ID_MAP, get_champion_name, get_champion_id

# Configuration
BASE_URL = "https://u.gg"
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
]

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

RANKS = ["all", "platinum_plus", "master_plus"]
ROLES = ["top", "jungle", "middle", "adc", "support"]
TIER_LIST_ROLES = ["top-lane", "jungle", "mid-lane", "adc", "support"]

def setup_logging():
    """Setup logging configuration"""
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / f"{datetime.now().strftime('%Y-%m-%d')}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    return logging.getLogger(__name__)

def clean_number_string(value: str) -> float:
    """Clean and convert number strings like '52.5%', '12.3K', etc."""
    if not value or value.strip() == '-':
        return 0.0
    
    # Remove % symbol
    value = value.replace('%', '').strip()
    
    # Handle K (thousands) and M (millions)
    if value.endswith('K'):
        return float(value[:-1]) * 1000
    elif value.endswith('M'):
        return float(value[:-1]) * 1000000
    
    try:
        return float(value)
    except ValueError:
        return 0.0

def normalize_patch(patch: str) -> Tuple[str, str]:
    """Convert patch to both display format (15.16) and URL format (15_16)"""
    if '_' in patch:
        slug = patch
        display = patch.replace('_', '.')
    else:
        display = patch
        slug = patch.replace('.', '_')
    
    return display, slug

def get_random_delay() -> None:
    """Add random delay between requests"""
    time.sleep(random.uniform(0.5, 2.0))

def save_raw_content(content: str, filename: str, content_type: str = "html") -> None:
    """Save raw HTML/JSON content for debugging"""
    raw_dir = Path("raw")
    raw_dir.mkdir(exist_ok=True)
    
    filepath = raw_dir / f"{filename}.{content_type}"
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

def save_error_content(content: str, filename: str, error_msg: str) -> None:
    """Save error content for debugging"""
    errors_dir = Path("errors")
    errors_dir.mkdir(exist_ok=True)
    
    # Save the HTML content
    html_file = errors_dir / f"{filename}_error.html"
    with open(html_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    # Save error details
    error_file = errors_dir / f"{filename}_error.txt"
    with open(error_file, 'w', encoding='utf-8') as f:
        f.write(f"Error: {error_msg}\n")
        f.write(f"Timestamp: {datetime.now()}\n")
        f.write(f"HTML file: {html_file}\n")

class LoLScraper:
    """Main scraper class for League of Legends u.gg data"""
    
    def __init__(self):
        self.logger = setup_logging()
        self.session = requests.Session()
        self.session.headers.update({
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept': 'application/json,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        self.patches = []
        self.champion_ids = self._get_champion_ids()
    
    def _get_champion_ids(self) -> Dict[str, int]:
        """Get mapping of champion names to IDs"""
        return {name: id for id, name in CHAMPION_ID_MAP.items()}
    
    def _get_champion_id(self, champion_slug: str) -> Optional[int]:
        """Get champion ID from slug"""
        return self.champion_ids.get(champion_slug.lower())
        
    def get_available_patches(self, champion_slug: str) -> List[str]:
        """Discover available patches from dropdown on a champion page"""
        self.logger.info(f"Discovering available patches for {champion_slug}")
        
        url = f"{BASE_URL}/lol/champions/{champion_slug}/duos"
        
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    user_agent=random.choice(USER_AGENTS),
                    locale='en-US'
                )
                page = context.new_page()
                
                page.goto(url, wait_until='networkidle')
                get_random_delay()
                
                # Look for patch dropdown
                patches = []
                try:
                    # Look for patch versions in the __SSR_DATA__ script
                    content = page.content()
                    
                    # Extract patch versions from the versions.json data in __SSR_DATA__
                    ssr_pattern = r'"versions\.json":\{"data":\[([^\]]+)\]'
                    match = re.search(ssr_pattern, content)
                    
                    if match:
                        versions_str = match.group(1)
                        # Extract version numbers like "15.16.1", "15.15.1", etc.
                        version_pattern = r'"(\d+\.\d+\.\d+)"'
                        version_matches = re.findall(version_pattern, versions_str)
                        
                        # Convert to patch format (15.16.1 -> 15_16)
                        for version in version_matches:
                            parts = version.split('.')
                            if len(parts) >= 2:
                                patch_slug = f"{parts[0]}_{parts[1]}"
                                if patch_slug not in patches:
                                    patches.append(patch_slug)
                    
                    if not patches:
                        # Fallback: try the old selectors
                        selectors = [
                            'select[data-key="patch"] option',
                            '.patch-selector option',
                            'select option[value*="_"]'
                        ]
                        
                        for selector in selectors:
                            elements = page.query_selector_all(selector)
                            if elements:
                                for element in elements:
                                    value = element.get_attribute('value')
                                    if value and '_' in value:
                                        patches.append(value)
                                break
                    
                    if not patches:
                        # Final fallback: look for any elements containing patch-like strings
                        patch_pattern = r'\d+_\d+'
                        found_patches = re.findall(patch_pattern, content)
                        patches = list(set(found_patches))
                
                except Exception as e:
                    self.logger.warning(f"Error finding patch dropdown: {e}")
                
                browser.close()
                
                if patches:
                    # Sort patches in descending order (newest first)
                    patches.sort(reverse=True)
                    self.patches = patches
                    self.logger.info(f"Found {len(patches)} patches: {patches[:5]}...")
                    return patches
                else:
                    # Use default recent patches as fallback
                    default_patches = ["15_16", "15_15", "15_14", "15_13", "15_12"]
                    self.logger.warning(f"Could not find patches, using defaults: {default_patches}")
                    self.patches = default_patches
                    return default_patches
                
        except Exception as e:
            self.logger.error(f"Failed to get patches: {e}")
            default_patches = ["15_16", "15_15", "15_14", "15_13", "15_12"]
            self.patches = default_patches
            return default_patches
    
    def scrape_duo_data(self, champion_slug: str, role: str, rank: str, patch: str) -> List[Dict]:
        """Scrape duo data for a specific champion/role/rank/patch combination using JSON API"""
        champion_id = self._get_champion_id(champion_slug)
        if not champion_id:
            self.logger.warning(f"Champion ID not found for {champion_slug}")
            return []
        
        # Convert rank to queue type
        queue = "ranked_solo_5x5"  # Default queue type
        
        # Convert role to role ID (u.gg uses numeric role IDs)
        role_mapping = {
            'top': 1,
            'jungle': 2, 
            'middle': 3,
            'adc': 4,
            'support': 5
        }
        
        role_id = role_mapping.get(role)
        if not role_id:
            self.logger.warning(f"Role ID not found for {role}")
            return []
        
        # Convert rank to rank ID
        rank_mapping = {
            'all': 0,
            'platinum_plus': 1, 
            'master_plus': 2
        }
        
        rank_id = rank_mapping.get(rank, 1)
        
        url = f"https://stats2.u.gg/lol/1.5/champion_duos/{patch}/{queue}/{champion_id}/1.5.0.json"
        
        self.logger.info(f"Scraping duo data: {champion_slug} ({champion_id}) - {role} ({role_id}) - {rank} ({rank_id}) - {patch}")
        
        try:
            response = self.session.get(url)
            get_random_delay()
            
            if response.status_code == 200:
                data = response.json()
                save_raw_content(json.dumps(data, indent=2), f"duo_{champion_slug}_{role}_{rank}_{patch}", "json")
                
                # Parse the duo data
                duos = self._parse_duo_json(data, champion_slug, role, rank, patch, url, rank_id, role_id)
                return duos
            else:
                self.logger.warning(f"API request failed with status {response.status_code}: {url}")
                return []
                
        except Exception as e:
            self.logger.error(f"Failed to scrape duo data for {url}: {e}")
            return []
    
    def _parse_duo_json(self, data: Dict, champion_slug: str, role: str, rank: str, patch: str, url: str, rank_id: int, role_id: int) -> List[Dict]:
        """Parse duo data from JSON API response"""
        duos = []
        
        try:
            # The JSON structure appears to be: {rank_id: {role_id: {tier_id: [duo_data, timestamp]}}}
            if str(rank_id) in data and str(role_id) in data[str(rank_id)]:
                role_data = data[str(rank_id)][str(role_id)]
                
                # Look through different tiers (3 seems to be the main tier)
                for tier_key, tier_data in role_data.items():
                    if isinstance(tier_data, list) and len(tier_data) >= 2:
                        duo_entries = tier_data[0]  # First element contains the data
                        timestamp = tier_data[1]    # Second element is timestamp
                        
                        for entry in duo_entries:
                            try:
                                # Parse the entry array: [champion_id, wins, losses, gold_diff, xp_diff, cs_diff, ?, rank_or_matches, ?, ?, tier?]
                                if len(entry) >= 10:
                                    duo_champion_id = entry[0]
                                    wins = entry[1] 
                                    losses = entry[2]
                                    gold15_diff = entry[3]
                                    xp15_diff = entry[4] 
                                    cs15_diff = entry[5]
                                    # entry[6] seems to be unknown
                                    api_rank_field = entry[7]  # This might be rank/position, not matches
                                    # entry[8] and entry[9] seem to be other stats
                                    # entry[10] might be tier
                                    
                                    total_games = wins + losses
                                    winrate = (wins / total_games * 100) if total_games > 0 else 0
                                    
                                    duo_data = {
                                        'champion_id': champion_slug,
                                        'duo_champion_id': get_champion_name(duo_champion_id),
                                        'role': role,
                                        'rank': rank,
                                        'patch': normalize_patch(patch)[0],
                                        'winrate': round(winrate, 2),
                                        'wins': wins,
                                        'losses': losses,
                                        'matches': total_games,  # Use calculated total instead of API field
                                        'api_rank_field': api_rank_field,  # Keep original API field for reference
                                        'gold15': gold15_diff,
                                        'xp15': xp15_diff, 
                                        'cs15': cs15_diff,
                                        'team_gold15': 0,  # Not available in this API response
                                        'scraped_at': datetime.now().isoformat(),
                                        'source_url': url,
                                        'api_timestamp': timestamp
                                    }
                                    
                                    duos.append(duo_data)
                                    
                            except Exception as e:
                                self.logger.warning(f"Error parsing duo entry {entry}: {e}")
                                continue
            
            self.logger.info(f"Parsed {len(duos)} duo entries from JSON")
            return duos
            
        except Exception as e:
            self.logger.error(f"Error parsing duo JSON: {e}")
            save_error_content(json.dumps(data, indent=2), f"duo_parse_error_{champion_slug}_{role}_{rank}_{patch}", str(e))
            return []
    
    def scrape_counter_data(self, champion_slug: str, role: str, rank: str, patch: str) -> List[Dict]:
        """Scrape counter data for a specific champion/role/rank/patch combination"""
        normalized_role = ROLE_MAP.get(role, role)
        url = f"{BASE_URL}/lol/champions/{champion_slug}/counter?role={normalized_role}&rank={rank}&patch={patch}"
        
        self.logger.info(f"Scraping counter data: {champion_slug} - {role} - {rank} - {patch}")
        
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    user_agent=random.choice(USER_AGENTS),
                    locale='en-US'
                )
                page = context.new_page()
                
                page.goto(url, wait_until='networkidle')
                get_random_delay()
                
                content = page.content()
                save_raw_content(content, f"counter_{champion_slug}_{role}_{rank}_{patch}")
                
                # Parse the counter lists
                counters = self._parse_counter_lists(page, champion_slug, role, rank, patch, url)
                
                browser.close()
                return counters
                
        except Exception as e:
            self.logger.error(f"Failed to scrape counter data for {url}: {e}")
            return []
    
    def _parse_counter_lists(self, page: Page, champion_slug: str, role: str, rank: str, patch: str, url: str) -> List[Dict]:
        """Parse counter data lists from page (Best Picks vs, Worst Picks vs, Best Lane Counters)"""
        counters = []
        
        try:
            # Look for the three counter sections
            counter_sections = [
                ('best_picks', 'Best Picks vs'),
                ('worst_picks', 'Worst Picks vs'), 
                ('lane_counters', 'Best Lane Counters')
            ]
            
            for list_type, section_title in counter_sections:
                try:
                    # Look for section by title or data attribute
                    section_selectors = [
                        f'[data-testid*="{list_type}"]',
                        f'[data-section="{list_type}"]',
                        f'h3:has-text("{section_title}") + table',
                        f'h2:has-text("{section_title}") + table'
                    ]
                    
                    section = None
                    for selector in section_selectors:
                        try:
                            section = page.query_selector(selector)
                            if section:
                                break
                        except:
                            continue
                    
                    if not section:
                        # Try to find rows by searching for section headers
                        all_rows = page.query_selector_all('table tbody tr, .table-row')
                        section_found = False
                        
                        for row in all_rows:
                            text = row.inner_text().lower()
                            if section_title.lower() in text:
                                section_found = True
                                continue
                            elif section_found and ('best picks' in text or 'worst picks' in text or 'lane counters' in text):
                                break
                            elif section_found:
                                # Parse this row as part of current section
                                counter = self._parse_counter_row(row, champion_slug, role, rank, patch, url, list_type)
                                if counter:
                                    counters.append(counter)
                    else:
                        # Parse rows within found section
                        rows = section.query_selector_all('tbody tr, .table-row')
                        for row in rows:
                            counter = self._parse_counter_row(row, champion_slug, role, rank, patch, url, list_type)
                            if counter:
                                counters.append(counter)
                
                except Exception as e:
                    self.logger.warning(f"Error parsing {list_type} section: {e}")
                    continue
            
            self.logger.info(f"Parsed {len(counters)} counter entries")
            return counters
            
        except Exception as e:
            self.logger.error(f"Error parsing counter lists: {e}")
            save_error_content(page.content(), f"counter_parse_error_{champion_slug}_{role}_{rank}_{patch}", str(e))
            return []
    
    def _parse_counter_row(self, row, champion_slug: str, role: str, rank: str, patch: str, url: str, list_type: str) -> Optional[Dict]:
        """Parse individual counter row"""
        try:
            champion_element = row.query_selector('.champion-name, [data-testid="champion-name"]')
            winrate_element = row.query_selector('.winrate, [data-testid="winrate"]')
            matches_element = row.query_selector('.matches, [data-testid="matches"]')
            
            if champion_element and winrate_element:
                return {
                    'champion_id': champion_slug,
                    'opponent_id': champion_element.inner_text().strip().lower(),
                    'role': role,
                    'rank': rank,
                    'patch': normalize_patch(patch)[0],
                    'list_type': list_type,
                    'winrate': clean_number_string(winrate_element.inner_text()),
                    'matches': int(clean_number_string(matches_element.inner_text() if matches_element else '0')),
                    'scraped_at': datetime.now().isoformat(),
                    'source_url': url
                }
        except Exception as e:
            self.logger.warning(f"Error parsing counter row: {e}")
        return None
    
    def scrape_tier_list_data(self, role: str, rank: str, patch: str) -> List[Dict]:
        """Scrape tier list data for a specific role/rank/patch combination"""
        # Map role to tier list URL format
        role_mapping = {
            'top': 'top-lane',
            'jungle': 'jungle', 
            'middle': 'mid-lane',
            'adc': 'adc',
            'support': 'support'
        }
        
        tier_role = role_mapping.get(role, role)
        url = f"{BASE_URL}/lol/{tier_role}-tier-list?rank={rank}&patch={patch}"
        
        self.logger.info(f"Scraping tier list data: {role} - {rank} - {patch}")
        
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    user_agent=random.choice(USER_AGENTS),
                    locale='en-US'
                )
                page = context.new_page()
                
                page.goto(url, wait_until='networkidle')
                get_random_delay()
                
                content = page.content()
                save_raw_content(content, f"tierlist_{role}_{rank}_{patch}")
                
                # Parse the tier list table
                tiers = self._parse_tier_list_table(page, role, rank, patch, url)
                
                browser.close()
                return tiers
                
        except Exception as e:
            self.logger.error(f"Failed to scrape tier list data for {url}: {e}")
            return []
    
    def _parse_tier_list_table(self, page: Page, role: str, rank: str, patch: str, url: str) -> List[Dict]:
        """Parse tier list table from page"""
        tiers = []
        
        try:
            # Look for table rows containing tier list data
            rows = page.query_selector_all('table tbody tr, .tier-list-row, [data-testid*="tier"]')
            
            for row in rows:
                try:
                    champion_element = row.query_selector('.champion-name, [data-testid="champion-name"]')
                    tier_element = row.query_selector('.tier, [data-testid="tier"]')
                    winrate_element = row.query_selector('.winrate, [data-testid="winrate"]')
                    pickrate_element = row.query_selector('.pick-rate, [data-testid="pick-rate"]') 
                    banrate_element = row.query_selector('.ban-rate, [data-testid="ban-rate"]')
                    matches_element = row.query_selector('.matches, [data-testid="matches"]')
                    counters_element = row.query_selector('.counter-picks, [data-testid="counter-picks"]')
                    
                    if champion_element:
                        tier_data = {
                            'role': role,
                            'champion_id': champion_element.inner_text().strip().lower(),
                            'rank': rank,
                            'patch': normalize_patch(patch)[0],
                            'tier': tier_element.inner_text().strip() if tier_element else '',
                            'winrate': clean_number_string(winrate_element.inner_text() if winrate_element else '0'),
                            'pickrate': clean_number_string(pickrate_element.inner_text() if pickrate_element else '0'),
                            'banrate': clean_number_string(banrate_element.inner_text() if banrate_element else '0'),
                            'counter_picks_raw': counters_element.inner_text().strip() if counters_element else '',
                            'matches': int(clean_number_string(matches_element.inner_text() if matches_element else '0')),
                            'scraped_at': datetime.now().isoformat(),
                            'source_url': url
                        }
                        
                        tiers.append(tier_data)
                        
                except Exception as e:
                    self.logger.warning(f"Error parsing tier list row: {e}")
                    continue
            
            self.logger.info(f"Parsed {len(tiers)} tier list entries")
            return tiers
            
        except Exception as e:
            self.logger.error(f"Error parsing tier list table: {e}")
            save_error_content(page.content(), f"tier_parse_error_{role}_{rank}_{patch}", str(e))
            return []


def collectChampionData(champion_slug: str) -> Dict:
    """
    Scrapes duo, counter, and tier list data for a given champion
    across all roles, ranks, and patches (Ranked Solo, all regions).
    Returns structured dict and saves cleaned CSV/Parquet to disk.
    """
    scraper = LoLScraper()
    scraper.logger.info(f"Starting data collection for champion: {champion_slug}")
    
    # Get available patches
    patches = scraper.get_available_patches(champion_slug)
    
    all_data = {
        'duos': [],
        'counters': [], 
        'tiers': [],
        'metadata': {
            'champion': champion_slug,
            'scraped_at': datetime.now().isoformat(),
            'patches_scraped': patches,
            'total_requests': 0
        }
    }
    
    # Scrape data for all combinations
    total_combinations = len(ROLES) * len(RANKS) * len(patches)
    scraper.logger.info(f"Starting scraping for {total_combinations} combinations per data type")
    
    # Scrape duo data
    scraper.logger.info("=== Scraping Duo Data ===")
    for role in ROLES:
        for rank in RANKS:
            for patch in patches:
                duos = scraper.scrape_duo_data(champion_slug, role, rank, patch)
                all_data['duos'].extend(duos)
                all_data['metadata']['total_requests'] += 1
                get_random_delay()
    
    # Scrape counter data  
    scraper.logger.info("=== Scraping Counter Data ===")
    for role in ROLES:
        for rank in RANKS:
            for patch in patches:
                counters = scraper.scrape_counter_data(champion_slug, role, rank, patch)
                all_data['counters'].extend(counters)
                all_data['metadata']['total_requests'] += 1
                get_random_delay()
    
    # Scrape tier list data (doesn't depend on specific champion)
    scraper.logger.info("=== Scraping Tier List Data ===")
    for role in ROLES:
        for rank in RANKS:
            for patch in patches:
                tiers = scraper.scrape_tier_list_data(role, rank, patch)
                all_data['tiers'].extend(tiers)
                all_data['metadata']['total_requests'] += 1
                get_random_delay()
    
    # Update metadata with final counts
    all_data['metadata']['duos_count'] = len(all_data['duos'])
    all_data['metadata']['counters_count'] = len(all_data['counters']) 
    all_data['metadata']['tiers_count'] = len(all_data['tiers'])
    
    # Save data
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Save to CSV and Parquet
    if all_data['duos']:
        df_duos = pd.DataFrame(all_data['duos'])
        df_duos.to_csv(data_dir / f"{champion_slug}_duos_{timestamp}.csv", index=False)
        df_duos.to_parquet(data_dir / f"{champion_slug}_duos_{timestamp}.parquet")
    
    if all_data['counters']:
        df_counters = pd.DataFrame(all_data['counters'])
        df_counters.to_csv(data_dir / f"{champion_slug}_counters_{timestamp}.csv", index=False)
        df_counters.to_parquet(data_dir / f"{champion_slug}_counters_{timestamp}.parquet")
    
    if all_data['tiers']:
        df_tiers = pd.DataFrame(all_data['tiers'])
        df_tiers.to_csv(data_dir / f"{champion_slug}_tiers_{timestamp}.csv", index=False)
        df_tiers.to_parquet(data_dir / f"{champion_slug}_tiers_{timestamp}.parquet")
    
    # Save metadata
    with open(data_dir / f"{champion_slug}_metadata_{timestamp}.json", 'w') as f:
        json.dump(all_data['metadata'], f, indent=2)
    
    scraper.logger.info(f"=== Completed data collection for {champion_slug} ===")
    scraper.logger.info(f"Total requests made: {all_data['metadata']['total_requests']}")
    scraper.logger.info(f"Collected {len(all_data['duos'])} duo entries")
    scraper.logger.info(f"Collected {len(all_data['counters'])} counter entries") 
    scraper.logger.info(f"Collected {len(all_data['tiers'])} tier list entries")
    
    return all_data


if __name__ == "__main__":
    # Example usage
    result = collectChampionData("caitlyn")
    print(f"Scraped data for Caitlyn: {len(result['duos'])} duo entries")