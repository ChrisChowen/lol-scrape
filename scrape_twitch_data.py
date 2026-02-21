#!/usr/bin/env python3
"""
Focused scraper for Twitch counter and duo data from u.gg
Scrapes specific URLs: 
- https://u.gg/lol/champions/twitch/counter?rank=overall&patch=15_15
- https://u.gg/lol/champions/twitch/duos?rank=overall&patch=15_15
"""

import logging
import json
import time
import random
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import requests
from bs4 import BeautifulSoup
import pandas as pd
from playwright.sync_api import sync_playwright
from lol_scraper import setup_logging, clean_number_string, normalize_patch, save_raw_content, save_error_content, get_random_delay

class TwitchScraper:
    """Focused scraper for Twitch champion data"""
    
    def __init__(self):
        self.logger = setup_logging()
        self.session = requests.Session()
        self.session.headers.update({
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept': 'application/json,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
    
    def scrape_counter_data(self, url: str) -> List[Dict]:
        """Scrape counter data from specific URL"""
        self.logger.info(f"Scraping counter data from: {url}")
        
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    locale='en-US'
                )
                page = context.new_page()
                
                # Navigate to the page
                page.goto(url, wait_until='networkidle')
                get_random_delay()
                
                content = page.content()
                save_raw_content(content, f"twitch_counter_15_15", "html")
                
                # Parse counter data from the page
                counters = self._parse_counter_page(page, url)
                
                browser.close()
                return counters
                
        except Exception as e:
            self.logger.error(f"Failed to scrape counter data: {e}")
            return []
    
    def scrape_duo_data(self, url: str) -> List[Dict]:
        """Scrape duo data from specific URL - try both JSON API and HTML fallback"""
        self.logger.info(f"Scraping duo data from: {url}")
        
        # First try the JSON API approach
        json_data = self._try_json_api()
        if json_data:
            return json_data
        
        # Fallback to HTML parsing
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    locale='en-US'
                )
                page = context.new_page()
                
                # Navigate to the page
                page.goto(url, wait_until='networkidle')
                get_random_delay()
                
                content = page.content()
                save_raw_content(content, f"twitch_duos_15_15", "html")
                
                # Parse duo data from the page
                duos = self._parse_duo_page(page, url)
                
                browser.close()
                return duos
                
        except Exception as e:
            self.logger.error(f"Failed to scrape duo data: {e}")
            return []
    
    def _try_json_api(self) -> List[Dict]:
        """Try to get duo data from JSON API (Twitch ID = 29)"""
        try:
            # Twitch champion ID is 29, patch 15_15, ranked_solo_5x5 queue
            api_url = "https://stats2.u.gg/lol/1.5/champion_duos/15_15/ranked_solo_5x5/29/1.5.0.json"
            
            response = self.session.get(api_url)
            get_random_delay()
            
            if response.status_code == 200:
                data = response.json()
                save_raw_content(json.dumps(data, indent=2), f"twitch_duos_api_15_15", "json")
                
                # Parse JSON data
                return self._parse_duo_json(data, api_url)
            else:
                self.logger.warning(f"API request failed with status {response.status_code}: {api_url}")
                
        except Exception as e:
            self.logger.warning(f"JSON API failed, falling back to HTML: {e}")
        
        return []
    
    def _parse_duo_json(self, data: Dict, url: str) -> List[Dict]:
        """Parse duo data from JSON API response"""
        duos = []
        champion_id_map = {
            1: "annie", 2: "olaf", 3: "galio", 4: "twisted fate", 5: "xin zhao",
            6: "urgot", 7: "leblanc", 8: "vladimir", 9: "fiddlesticks", 10: "kayle",
            11: "master yi", 12: "alistar", 13: "ryze", 14: "sion", 15: "sivir",
            16: "soraka", 17: "teemo", 18: "tristana", 19: "warwick", 20: "nunu & willump",
            21: "miss fortune", 22: "ashe", 23: "tryndamere", 24: "jax", 25: "morgana",
            26: "zilean", 27: "singed", 28: "evelynn", 29: "twitch", 30: "karthus",
            31: "cho'gath", 32: "amumu", 33: "rammus", 34: "anivia", 35: "shaco",
            36: "dr. mundo", 37: "sona", 38: "kassadin", 39: "irelia", 40: "janna",
            41: "gangplank", 42: "corki", 43: "karma", 44: "taric", 45: "veigar"
            # Add more as needed...
        }
        
        try:
            # Overall rank = 0, different roles have different IDs
            rank_data = data.get("0", {})  # rank "overall" maps to "0"
            
            # Try different role combinations
            for role_id in ["1", "2", "3", "4", "5"]:  # top, jungle, mid, adc, support
                role_data = rank_data.get(role_id, {})
                
                # Look for tier data (usually tier "3")
                for tier_key, tier_data in role_data.items():
                    if isinstance(tier_data, list) and len(tier_data) >= 2:
                        duo_entries = tier_data[0]
                        timestamp = tier_data[1]
                        
                        role_names = {"1": "top", "2": "jungle", "3": "middle", "4": "adc", "5": "support"}
                        role_name = role_names.get(role_id, f"role_{role_id}")
                        
                        for entry in duo_entries:
                            try:
                                if len(entry) >= 8:
                                    duo_champion_id = entry[0]
                                    wins = entry[1]
                                    losses = entry[2]
                                    gold15_diff = entry[3]
                                    xp15_diff = entry[4]
                                    cs15_diff = entry[5]
                                    
                                    total_games = wins + losses
                                    winrate = (wins / total_games * 100) if total_games > 0 else 0
                                    
                                    # Get champion name from ID
                                    duo_champion_name = champion_id_map.get(duo_champion_id, f"champion_{duo_champion_id}")
                                    
                                    duo_data = {
                                        'champion_id': 'twitch',
                                        'duo_champion_id': duo_champion_name,
                                        'role': role_name,
                                        'rank': 'overall',
                                        'patch': '15.15',
                                        'winrate': round(winrate, 2),
                                        'wins': wins,
                                        'losses': losses,
                                        'matches': total_games,
                                        'gold15': gold15_diff,
                                        'xp15': xp15_diff,
                                        'cs15': cs15_diff,
                                        'team_gold15': 0,
                                        'scraped_at': datetime.now().isoformat(),
                                        'source_url': url,
                                        'api_timestamp': timestamp,
                                        'tier': tier_key
                                    }
                                    
                                    duos.append(duo_data)
                                    
                            except Exception as e:
                                self.logger.warning(f"Error parsing duo entry {entry}: {e}")
                                continue
            
            self.logger.info(f"Parsed {len(duos)} duo entries from JSON API")
            return duos
            
        except Exception as e:
            self.logger.error(f"Error parsing duo JSON: {e}")
            return []
    
    def _parse_counter_page(self, page, url: str) -> List[Dict]:
        """Parse counter data from HTML page"""
        counters = []
        
        try:
            # Look for counter tables or data
            # Try multiple selectors to find counter data
            selectors_to_try = [
                'table tbody tr',
                '.champion-row',
                '[data-champion]',
                '.matchup-row',
                '.counter-champion'
            ]
            
            found_rows = []
            for selector in selectors_to_try:
                try:
                    rows = page.query_selector_all(selector)
                    if rows:
                        found_rows = rows
                        self.logger.info(f"Found {len(rows)} rows with selector: {selector}")
                        break
                except:
                    continue
            
            if not found_rows:
                self.logger.warning("Could not find counter data rows")
                return []
            
            # Try to identify the three sections: Best Picks vs, Worst Picks vs, Best Lane Counters
            current_section = None
            section_patterns = [
                ('best_picks', ['best picks vs', 'good vs']),
                ('worst_picks', ['worst picks vs', 'bad vs']),
                ('lane_counters', ['best lane counters', 'counters'])
            ]
            
            for row in found_rows:
                try:
                    row_text = row.inner_text().lower()
                    
                    # Check if this row is a section header
                    for section_id, patterns in section_patterns:
                        if any(pattern in row_text for pattern in patterns):
                            current_section = section_id
                            self.logger.info(f"Found section: {current_section}")
                            continue
                    
                    # Try to parse as champion data row
                    champion_data = self._extract_champion_counter_data(row, current_section or 'unknown')
                    if champion_data:
                        champion_data.update({
                            'champion_id': 'twitch',
                            'role': 'unknown',  # Will be updated if we can determine it
                            'rank': 'overall',
                            'patch': '15.15',
                            'scraped_at': datetime.now().isoformat(),
                            'source_url': url
                        })
                        counters.append(champion_data)
                        
                except Exception as e:
                    self.logger.warning(f"Error parsing counter row: {e}")
                    continue
            
            self.logger.info(f"Parsed {len(counters)} counter entries from HTML")
            return counters
            
        except Exception as e:
            self.logger.error(f"Error parsing counter page: {e}")
            save_error_content(page.content(), f"twitch_counter_parse_error", str(e))
            return []
    
    def _parse_duo_page(self, page, url: str) -> List[Dict]:
        """Parse duo data from HTML page"""
        duos = []
        
        try:
            # Look for duo tables or data
            selectors_to_try = [
                'table tbody tr',
                '.duo-row',
                '[data-champion]',
                '.champion-pair'
            ]
            
            found_rows = []
            for selector in selectors_to_try:
                try:
                    rows = page.query_selector_all(selector)
                    if rows:
                        found_rows = rows
                        self.logger.info(f"Found {len(rows)} rows with selector: {selector}")
                        break
                except:
                    continue
            
            if not found_rows:
                self.logger.warning("Could not find duo data rows")
                return []
            
            for row in found_rows:
                try:
                    duo_data = self._extract_champion_duo_data(row)
                    if duo_data:
                        duo_data.update({
                            'champion_id': 'twitch',
                            'role': 'unknown',  # Will be updated if we can determine it
                            'rank': 'overall',
                            'patch': '15.15',
                            'scraped_at': datetime.now().isoformat(),
                            'source_url': url
                        })
                        duos.append(duo_data)
                        
                except Exception as e:
                    self.logger.warning(f"Error parsing duo row: {e}")
                    continue
            
            self.logger.info(f"Parsed {len(duos)} duo entries from HTML")
            return duos
            
        except Exception as e:
            self.logger.error(f"Error parsing duo page: {e}")
            save_error_content(page.content(), f"twitch_duo_parse_error", str(e))
            return []
    
    def _extract_champion_counter_data(self, row, list_type: str) -> Optional[Dict]:
        """Extract champion counter data from a table row"""
        try:
            # Try different selectors for champion name
            champion_selectors = [
                '.champion-name',
                '[data-champion-name]',
                '.name',
                'td:first-child',
                '.champion'
            ]
            
            champion_element = None
            for selector in champion_selectors:
                champion_element = row.query_selector(selector)
                if champion_element:
                    break
            
            # Try different selectors for winrate
            winrate_selectors = [
                '.winrate',
                '.win-rate', 
                '[data-winrate]',
                '.percentage',
                'td:nth-child(2)',
                'td:last-child'
            ]
            
            winrate_element = None
            for selector in winrate_selectors:
                winrate_element = row.query_selector(selector)
                if winrate_element and '%' in winrate_element.inner_text():
                    break
            
            # Try to find matches count
            matches_selectors = [
                '.matches',
                '.games',
                '[data-matches]',
                '.count'
            ]
            
            matches_element = None
            for selector in matches_selectors:
                matches_element = row.query_selector(selector)
                if matches_element and matches_element.inner_text().isdigit():
                    break
            
            if champion_element and winrate_element:
                return {
                    'opponent_id': champion_element.inner_text().strip().lower(),
                    'list_type': list_type,
                    'winrate': clean_number_string(winrate_element.inner_text()),
                    'matches': int(clean_number_string(matches_element.inner_text() if matches_element else '0'))
                }
                
        except Exception as e:
            self.logger.warning(f"Error extracting counter data: {e}")
        
        return None
    
    def _extract_champion_duo_data(self, row) -> Optional[Dict]:
        """Extract champion duo data from a table row"""
        try:
            # Try different selectors for duo champion name
            champion_selectors = [
                '.duo-champion',
                '.champion-name',
                '[data-champion-name]',
                '.partner',
                'td:first-child'
            ]
            
            champion_element = None
            for selector in champion_selectors:
                champion_element = row.query_selector(selector)
                if champion_element:
                    break
            
            # Try different selectors for winrate
            winrate_selectors = [
                '.winrate',
                '.win-rate',
                '[data-winrate]',
                '.percentage'
            ]
            
            winrate_element = None
            for selector in winrate_selectors:
                winrate_element = row.query_selector(selector)
                if winrate_element and '%' in winrate_element.inner_text():
                    break
            
            # Try to find other stats
            stats_cells = row.query_selector_all('td')
            
            if champion_element and winrate_element:
                data = {
                    'duo_champion_id': champion_element.inner_text().strip().lower(),
                    'winrate': clean_number_string(winrate_element.inner_text()),
                    'gold15': 0,
                    'xp15': 0,
                    'cs15': 0,
                    'team_gold15': 0,
                    'matches': 0
                }
                
                # Try to extract other stats from remaining cells
                for i, cell in enumerate(stats_cells):
                    cell_text = cell.inner_text().strip()
                    if 'k' in cell_text.lower() or cell_text.isdigit():
                        try:
                            value = clean_number_string(cell_text)
                            if i == 2:  # Usually matches
                                data['matches'] = int(value)
                            elif i == 3:  # Gold diff
                                data['gold15'] = value
                            elif i == 4:  # XP diff
                                data['xp15'] = value
                            elif i == 5:  # CS diff
                                data['cs15'] = value
                        except:
                            continue
                
                return data
                
        except Exception as e:
            self.logger.warning(f"Error extracting duo data: {e}")
        
        return None


def scrape_twitch_data():
    """Main function to scrape both Twitch counter and duo data"""
    scraper = TwitchScraper()
    
    # URLs to scrape
    counter_url = "https://u.gg/lol/champions/twitch/counter?rank=overall&patch=15_15"
    duo_url = "https://u.gg/lol/champions/twitch/duos?rank=overall&patch=15_15"
    
    all_data = {
        'counters': [],
        'duos': [],
        'metadata': {
            'champion': 'twitch',
            'rank': 'overall',
            'patch': '15_15',
            'scraped_at': datetime.now().isoformat(),
            'urls_scraped': [counter_url, duo_url]
        }
    }
    
    # Scrape counter data
    scraper.logger.info("=== Scraping Twitch Counter Data ===")
    counters = scraper.scrape_counter_data(counter_url)
    all_data['counters'] = counters
    
    # Add delay between requests
    get_random_delay()
    
    # Scrape duo data
    scraper.logger.info("=== Scraping Twitch Duo Data ===")
    duos = scraper.scrape_duo_data(duo_url)
    all_data['duos'] = duos
    
    # Update metadata
    all_data['metadata']['counters_count'] = len(counters)
    all_data['metadata']['duos_count'] = len(duos)
    
    # Save data
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Save counter data
    if counters:
        df_counters = pd.DataFrame(counters)
        df_counters.to_csv(data_dir / f"twitch_counters_{timestamp}.csv", index=False)
        df_counters.to_parquet(data_dir / f"twitch_counters_{timestamp}.parquet")
        scraper.logger.info(f"Saved {len(counters)} counter entries")
    
    # Save duo data  
    if duos:
        df_duos = pd.DataFrame(duos)
        df_duos.to_csv(data_dir / f"twitch_duos_{timestamp}.csv", index=False)
        df_duos.to_parquet(data_dir / f"twitch_duos_{timestamp}.parquet")
        scraper.logger.info(f"Saved {len(duos)} duo entries")
    
    # Save metadata
    with open(data_dir / f"twitch_metadata_{timestamp}.json", 'w') as f:
        json.dump(all_data['metadata'], f, indent=2)
    
    scraper.logger.info("=== Scraping Complete ===")
    scraper.logger.info(f"Total counter entries: {len(counters)}")
    scraper.logger.info(f"Total duo entries: {len(duos)}")
    
    return all_data


if __name__ == "__main__":
    result = scrape_twitch_data()
    print(f"Scraped Twitch data:")
    print(f"  Counters: {len(result['counters'])} entries")
    print(f"  Duos: {len(result['duos'])} entries")