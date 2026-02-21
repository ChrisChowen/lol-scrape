#!/usr/bin/env python3
"""
Streamlined League of Legends u.gg Data Scraper
Collects duo and counter data for all champions, patches 15.12-15.16, rank=overall
"""

import requests
import pandas as pd
import json
import time
import logging
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright
import re

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Create directories
Path("data").mkdir(exist_ok=True)
Path("raw").mkdir(exist_ok=True)
Path("logs").mkdir(exist_ok=True)

def get_target_patches():
    """Get target patches 15.12-15.16"""
    logger.info("🔍 Getting target patches 15.12-15.16...")
    
    try:
        response = requests.get("https://static.bigbrain.gg/assets/lol/riot_patch_update/prod/versions.json")
        all_patches = response.json()
        
        target_patches = []
        for patch in all_patches:
            # Convert patch format: "15.15.1" -> 15.15
            try:
                major, minor = patch.split('.')[0], patch.split('.')[1]
                patch_number = float(f"{major}.{minor}")
                
                if 15.12 <= patch_number <= 15.16:
                    # Convert to u.gg format: "15.15.1" -> "15_15"
                    ug_format = f"{major}_{minor}"
                    target_patches.append(ug_format)
            except:
                continue
        
        # Remove duplicates and sort
        target_patches = sorted(list(set(target_patches)), reverse=True)
        logger.info(f"✅ Target patches: {target_patches}")
        return target_patches
        
    except Exception as e:
        logger.error(f"❌ Failed to get patches: {e}")
        return ["15_16", "15_15", "15_14", "15_13", "15_12"]  # Fallback

def get_all_champions():
    """Get list of all champions from the champion IDs file"""
    logger.info("🔍 Loading champion list...")
    
    champions = []
    try:
        with open("championids.md", "r") as f:
            content = f.read()
            
        # Parse the champion list: "ID Icon Key Name"
        lines = content.strip().split('\n')[1:]  # Skip header
        for line in lines:
            if line.strip():
                parts = line.split()
                if len(parts) >= 4:
                    champion_key = parts[2].lower()  # Use the Key field (like "Twitch", "AurelionSol")
                    champions.append(champion_key)
        
        logger.info(f"✅ Found {len(champions)} champions")
        return champions
        
    except Exception as e:
        logger.error(f"❌ Failed to load champions: {e}")
        # Fallback list for testing
        return ["twitch", "jinx", "caitlyn", "ezreal", "ashe"]

def scrape_duo_data(champion_slug, patch):
    """Scrape duo data for a champion (default role, overall rank)"""
    
    url = f"https://u.gg/lol/champions/{champion_slug}/duos?rank=overall&patch={patch}"
    
    logger.info(f"🔍 Scraping duos: {champion_slug} | overall | {patch}")
    
    duos_data = []
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            page = context.new_page()
            
            page.goto(url, wait_until='networkidle', timeout=30000)
            time.sleep(2)  # Reduced wait time
            
            # Extract table data
            table_data = page.evaluate("""
                () => {
                    const rows = document.querySelectorAll('[role="table"] [role="row"], table tbody tr, .rt-tbody .rt-tr');
                    const data = [];
                    
                    for (let i = 0; i < rows.length; i++) {
                        const row = rows[i];
                        const cells = row.querySelectorAll('[role="cell"], td, .rt-td');
                        const rowData = [];
                        
                        for (const cell of cells) {
                            const text = cell.innerText || cell.textContent || '';
                            if (text.trim()) {
                                rowData.push(text.trim());
                            }
                        }
                        
                        if (rowData.length >= 8) {
                            data.push(rowData);
                        }
                    }
                    
                    return data;
                }
            """)
            
            browser.close()
            
            # Process the table data
            for row_data in table_data:
                if len(row_data) >= 8:
                    try:
                        # Filter non-empty cells and parse
                        non_empty_cells = [cell for cell in row_data if cell.strip()]
                        
                        if len(non_empty_cells) >= 4:
                            rank_pos = non_empty_cells[0]
                            duo_champion = non_empty_cells[1]
                            winrate_str = non_empty_cells[2]
                            matches_str = non_empty_cells[-1]
                            
                            # Clean and convert data
                            winrate = float(winrate_str.replace('%', ''))
                            matches = int(matches_str.replace(',', ''))
                            
                            # Get stats if available
                            gold_15 = float(non_empty_cells[3].replace(',', '')) if len(non_empty_cells) > 3 else 0.0
                            xp_15 = float(non_empty_cells[4].replace(',', '')) if len(non_empty_cells) > 4 else 0.0
                            cs_15 = float(non_empty_cells[5].replace(',', '')) if len(non_empty_cells) > 5 else 0.0
                            team_gold_15 = float(non_empty_cells[6].replace(',', '')) if len(non_empty_cells) > 6 else 0.0
                            
                            duo_entry = {
                                'champion': champion_slug,
                                'duo_champion': duo_champion,
                                'rank': 'overall',
                                'patch': patch.replace('_', '.'),
                                'winrate': winrate,
                                'gold_15': gold_15,
                                'xp_15': xp_15,
                                'cs_15': cs_15,
                                'team_gold_15': team_gold_15,
                                'matches': matches,
                                'scraped_at': datetime.now().isoformat(),
                                'source_url': url
                            }
                            
                            duos_data.append(duo_entry)
                            
                    except Exception as e:
                        logger.warning(f"⚠️ Failed to parse row {row_data}: {e}")
                        continue
            
            logger.info(f"✅ Found {len(duos_data)} duo entries")
            
    except Exception as e:
        logger.error(f"❌ Failed to scrape {url}: {e}")
    
    return duos_data

def scrape_counter_data(champion_slug, patch):
    """Scrape counter data for a champion (3 tables: best picks vs, worst picks vs, best lane counters vs)"""
    
    url = f"https://u.gg/lol/champions/{champion_slug}/counter?rank=overall&patch={patch}"
    
    logger.info(f"🔍 Scraping counters: {champion_slug} | overall | {patch}")
    
    counters_data = []
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            page = context.new_page()
            
            page.goto(url, wait_until='networkidle', timeout=30000)
            time.sleep(3)
            
            # Extract data using the specific CSS classes that contain champion data
            counter_sections = page.evaluate("""
                () => {
                    const sections = [];
                    
                    // Look for champion names in the specific div class
                    const championElements = document.querySelectorAll('div.text-white.text-\\\\[14px\\\\].font-bold.truncate');
                    
                    for (let i = 0; i < championElements.length; i++) {
                        const championEl = championElements[i];
                        const championName = championEl.textContent.trim();
                        
                        if (championName && championName.length > 2) {
                            // Expand container search - look at multiple parent levels
                            const containers = [
                                championEl.closest('div[class*="flex"]'),
                                championEl.closest('div[class*="grid"]'), 
                                championEl.closest('div[class*="row"]'),
                                championEl.parentElement,
                                championEl.parentElement?.parentElement,
                                championEl.parentElement?.parentElement?.parentElement
                            ].filter(c => c);
                            
                            let bestContainer = null;
                            let bestCellCount = 0;
                            
                            // Find the container with the most useful text nodes
                            for (const container of containers) {
                                if (container) {
                                    const walker = document.createTreeWalker(
                                        container,
                                        NodeFilter.SHOW_TEXT,
                                        null,
                                        false
                                    );
                                    
                                    const cells = [];
                                    let node;
                                    while (node = walker.nextNode()) {
                                        const text = node.textContent.trim();
                                        if (text && text.length > 0 && text.length < 50) {
                                            cells.push(text);
                                        }
                                    }
                                    
                                    // Look for patterns that suggest this container has the data we want
                                    const hasPercentage = cells.some(cell => cell.includes('%'));
                                    const hasLargeNumber = cells.some(cell => /\\d{3,}/.test(cell.replace(/[,\\s]/g, '')));
                                    const hasGoldDiff = cells.some(cell => /^[+-]\\d+/.test(cell));
                                    
                                    if ((hasPercentage || hasGoldDiff) && hasLargeNumber && cells.length > bestCellCount) {
                                        bestContainer = container;
                                        bestCellCount = cells.length;
                                    }
                                }
                            }
                            
                            if (bestContainer) {
                                const walker = document.createTreeWalker(
                                    bestContainer,
                                    NodeFilter.SHOW_TEXT,
                                    null,
                                    false
                                );
                                
                                const cells = [];
                                let node;
                                while (node = walker.nextNode()) {
                                    const text = node.textContent.trim();
                                    if (text && text.length > 0 && text.length < 50) {
                                        cells.push(text);
                                    }
                                }
                                
                                sections.push({
                                    index: i,
                                    champion: championName,
                                    cells: cells
                                });
                            }
                        }
                    }
                    
                    return sections;
                }
            """)
            
            browser.close()
            
            logger.info(f"📊 Found {len(counter_sections)} champion sections with data")
            
            # Process each section to extract structured data
            processed_champions = set()  # Avoid duplicates
            
            for i, section in enumerate(counter_sections):
                champion_name = section['champion']
                cells = section['cells']
                
                # Skip if we've already processed this champion
                if champion_name in processed_champions:
                    continue
                
                processed_champions.add(champion_name)
                
                # Look for winrate (percentage) and matches (large number)
                winrate = None
                matches = None
                gold_diff = None
                
                for cell in cells:
                    # Winrate: percentage
                    if '%' in cell and re.match(r'^\d+\.?\d*%$', cell.strip()):
                        try:
                            winrate = float(cell.replace('%', ''))
                        except:
                            pass
                    
                    # Matches: large number (3+ digits), possibly with commas
                    elif re.match(r'^\d{3,}$|^\d{1,3}(,\d{3})+$', cell.replace(' ', '')):
                        try:
                            candidate_matches = int(cell.replace(',', '').replace(' ', ''))
                            # Prefer larger numbers (more likely to be match counts)
                            if matches is None or candidate_matches > matches:
                                matches = candidate_matches
                        except:
                            pass
                    
                    # Gold difference: starts with + or -, has numbers
                    elif re.match(r'^[+-]\d+', cell):
                        try:
                            gold_diff = float(cell.replace('+', '').replace(',', ''))
                        except:
                            pass
                
                # Determine table type based on position and data type
                if gold_diff is not None:
                    table_type = 'best_lane_counters_vs'  # Lane counters have gold diff
                elif winrate is not None and winrate > 50:
                    table_type = 'best_picks_vs'  # High winrate = best picks
                elif winrate is not None and winrate < 50:
                    table_type = 'worst_picks_vs'  # Low winrate = worst picks
                else:
                    # Default based on order
                    if len(counters_data) < 10:
                        table_type = 'best_picks_vs'
                    elif len(counters_data) < 20:
                        table_type = 'worst_picks_vs'
                    else:
                        table_type = 'best_lane_counters_vs'
                
                # Only save if we have meaningful data
                if champion_name and (winrate is not None or matches is not None or gold_diff is not None):
                    counter_entry = {
                        'champion': champion_slug,
                        'opponent': champion_name,
                        'rank': 'overall',
                        'patch': patch.replace('_', '.'),
                        'list_type': table_type,
                        'winrate': winrate,
                        'matches': matches,
                        'gold_diff': gold_diff,
                        'scraped_at': datetime.now().isoformat(),
                        'source_url': url
                    }
                    
                    counters_data.append(counter_entry)
            
            # Count by table type for logging
            sections = {
                'best_picks_vs': [c for c in counters_data if c['list_type'] == 'best_picks_vs'],
                'worst_picks_vs': [c for c in counters_data if c['list_type'] == 'worst_picks_vs'],
                'best_lane_counters_vs': [c for c in counters_data if c['list_type'] == 'best_lane_counters_vs']
            }
            
            logger.info(f"✅ Found {len(counters_data)} counter entries")
            logger.info(f"   Best picks: {len(sections['best_picks_vs'])}")
            logger.info(f"   Worst picks: {len(sections['worst_picks_vs'])}")
            logger.info(f"   Lane counters: {len(sections['best_lane_counters_vs'])}")
            
    except Exception as e:
        logger.error(f"❌ Failed to scrape counters {url}: {e}")
    
    return counters_data

def collect_all_champion_data():
    """Collect duo and counter data for all champions"""
    
    logger.info("🚀 Starting complete data collection")
    
    # Get targets
    patches = get_target_patches()
    champions = get_all_champions()
    
    logger.info(f"📋 Plan: {len(champions)} champions × {len(patches)} patches = {len(champions) * len(patches)} total scrapes")
    
    all_duos = []
    all_counters = []
    
    total_operations = len(champions) * len(patches)
    current_operation = 0
    
    # Process each champion
    for champion in champions:
        logger.info(f"🎯 Processing champion: {champion}")
        
        for patch in patches:
            current_operation += 1
            logger.info(f"📊 Progress: {current_operation}/{total_operations} - {champion} | {patch}")
            
            # Scrape duos
            try:
                duos = scrape_duo_data(champion, patch)
                all_duos.extend(duos)
                time.sleep(0.5)  # Reduced delay
            except Exception as e:
                logger.error(f"❌ Failed duos for {champion}/{patch}: {e}")
            
            # Scrape counters
            try:
                counters = scrape_counter_data(champion, patch)
                all_counters.extend(counters)
                time.sleep(0.5)
            except Exception as e:
                logger.error(f"❌ Failed counters for {champion}/{patch}: {e}")
    
    # Save all data
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if all_duos:
        duos_df = pd.DataFrame(all_duos)
        duos_df.to_csv(f"data/all_champions_duos_{timestamp}.csv", index=False)
        duos_df.to_parquet(f"data/all_champions_duos_{timestamp}.parquet", index=False)
        logger.info(f"💾 Saved {len(all_duos)} total duo entries")
    
    if all_counters:
        counters_df = pd.DataFrame(all_counters)
        counters_df.to_csv(f"data/all_champions_counters_{timestamp}.csv", index=False)
        counters_df.to_parquet(f"data/all_champions_counters_{timestamp}.parquet", index=False)
        logger.info(f"💾 Saved {len(all_counters)} total counter entries")
    
    logger.info("✅ Complete data collection finished!")
    
    return {
        'champions_processed': len(champions),
        'patches_processed': len(patches),
        'total_duos': len(all_duos),
        'total_counters': len(all_counters),
        'timestamp': timestamp
    }

def test_single_champion(champion_slug="twitch"):
    """Test with a single champion first"""
    
    logger.info(f"🧪 Testing with single champion: {champion_slug}")
    
    patches = get_target_patches()
    all_duos = []
    all_counters = []
    
    for patch in patches:
        logger.info(f"📊 Testing: {champion_slug} | {patch}")
        
        # Test duos
        duos = scrape_duo_data(champion_slug, patch)
        all_duos.extend(duos)
        
        # Test counters
        counters = scrape_counter_data(champion_slug, patch)
        all_counters.extend(counters)
        
        time.sleep(1)
    
    logger.info(f"🎯 Test Results: {len(all_duos)} duos, {len(all_counters)} counters")
    
    # Save test data
    if all_duos:
        pd.DataFrame(all_duos).to_csv(f"data/test_{champion_slug}_duos.csv", index=False)
    if all_counters:
        pd.DataFrame(all_counters).to_csv(f"data/test_{champion_slug}_counters.csv", index=False)
    
    return len(all_duos), len(all_counters)

if __name__ == "__main__":
    # Test with single champion first
    duos_count, counters_count = test_single_champion("twitch")
    print(f"\n🎯 Test completed: {duos_count} duos, {counters_count} counters")
    
    # Uncomment to run full collection:
    # result = collect_all_champion_data()
    # print(f"\n🎯 Final Result: {result}")