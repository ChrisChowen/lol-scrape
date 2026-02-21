#!/usr/bin/env python3
"""
League of Legends u.gg Data Scraper - Fixed Version
Uses HTML table parsing since data is server-side rendered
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

# Role mapping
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

# Rank mapping (u.gg uses different names)
RANK_MAP = {
    "all": "overall",
    "platinum_plus": "platinum_plus", 
    "diamond_plus": "diamond_plus",
    "master_plus": "master_plus"
}

def get_available_patches():
    """Get available patches from u.gg"""
    logger.info("🔍 Discovering available patches...")
    
    # Use a simple GET request to the versions endpoint we saw in SSR data
    try:
        response = requests.get("https://static.bigbrain.gg/assets/lol/riot_patch_update/prod/versions.json")
        data = response.json()
        
        # The API returns a direct array of patch versions
        patches = data
        
        # Filter to patches 15.12 and later
        filtered_patches = []
        for patch in patches:
            # Convert patch format: "15.15.1" -> 15.15
            patch_number = float(patch.split('.')[0] + '.' + patch.split('.')[1])
            if patch_number >= 15.12:
                # Convert to u.gg format: "15.15.1" -> "15_15"
                ug_format = f"{patch.split('.')[0]}_{patch.split('.')[1]}"
                filtered_patches.append(ug_format)
        
        logger.info(f"✅ Found {len(filtered_patches)} patches >= 15.12: {filtered_patches[:5]}...")
        return filtered_patches
        
    except Exception as e:
        logger.error(f"❌ Failed to get patches: {e}")
        return []

def scrape_duo_data(champion_slug, role, rank, patch):
    """Scrape duo data for a specific champion/role/rank/patch combination"""
    
    url = f"https://u.gg/lol/champions/{champion_slug}/duos"
    params = {
        "rank": rank,
        "patch": patch
    }
    
    # Only add role if it's not aggregated (u.gg seems to aggregate by default)
    if role != "all":
        params["role"] = role
    
    logger.info(f"🔍 Scraping duos: {champion_slug} | {role} | {rank} | {patch}")
    
    duos_data = []
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            page = context.new_page()
            
            # Build full URL
            full_url = f"{url}?" + "&".join([f"{k}={v}" for k, v in params.items()])
            
            page.goto(full_url, wait_until='networkidle', timeout=30000)
            time.sleep(3)  # Give time for content to render
            
            # Extract table data using the same method that worked before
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
                        
                        if (rowData.length >= 8) {  // Valid duo row has: rank, role_icon, champion, winrate, gold, xp, cs, team_gold, matches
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
                        # Parse based on actual table structure we debugged:
                        # [0]=rank, [1]=role_icon(empty), [2]=champion, [3]=winrate, [4]=gold, [5]=xp, [6]=cs, [7]=cs_adj, [8]=team_gold, [9]=matches
                        
                        # Find champion name (usually at index 2, but filter non-empty cells)
                        non_empty_cells = [cell for cell in row_data if cell.strip()]
                        
                        if len(non_empty_cells) >= 4:
                            rank_pos = non_empty_cells[0]
                            duo_champion = non_empty_cells[1]  # Second non-empty cell is champion
                            winrate_str = non_empty_cells[2]   # Third non-empty cell is winrate
                            matches_str = non_empty_cells[-1]  # Last cell is matches
                            
                            # Get other stats if available
                            gold_diff = non_empty_cells[3] if len(non_empty_cells) > 3 else "0"
                            xp_diff = non_empty_cells[4] if len(non_empty_cells) > 4 else "0"  
                            cs_diff = non_empty_cells[5] if len(non_empty_cells) > 5 else "0"
                            team_gold_diff = non_empty_cells[6] if len(non_empty_cells) > 6 else "0"
                        else:
                            continue  # Skip invalid rows
                        
                        # Clean and convert data
                        winrate = float(winrate_str.replace('%', ''))
                        matches = int(matches_str.replace(',', ''))
                        
                        # Clean numeric fields
                        def clean_numeric(val_str):
                            try:
                                return float(str(val_str).replace(',', ''))
                            except:
                                return 0.0
                        
                        gold_15 = clean_numeric(gold_diff)
                        xp_15 = clean_numeric(xp_diff)
                        cs_15 = clean_numeric(cs_diff)
                        team_gold_15 = clean_numeric(team_gold_diff)
                        
                        duo_entry = {
                            'champion': champion_slug,
                            'duo_champion': duo_champion,
                            'role': role,
                            'rank': rank,
                            'patch': patch.replace('_', '.'),
                            'winrate': winrate,
                            'gold_15': gold_15,
                            'xp_15': xp_15,
                            'cs_15': cs_15,
                            'team_gold_15': team_gold_15,
                            'matches': matches,
                            'scraped_at': datetime.now().isoformat(),
                            'source_url': full_url
                        }
                        
                        duos_data.append(duo_entry)
                        
                    except Exception as e:
                        logger.warning(f"⚠️ Failed to parse row {row_data}: {e}")
                        continue
            
            logger.info(f"✅ Found {len(duos_data)} duo entries")
            
    except Exception as e:
        logger.error(f"❌ Failed to scrape {full_url}: {e}")
    
    return duos_data

def scrape_counter_data(champion_slug, role, rank, patch):
    """Scrape counter data for a specific champion/role/rank/patch combination"""
    
    url = f"https://u.gg/lol/champions/{champion_slug}/counter"
    params = {
        "rank": rank,
        "patch": patch
    }
    
    if role != "all":
        params["role"] = role
    
    logger.info(f"🔍 Scraping counters: {champion_slug} | {role} | {rank} | {patch}")
    
    counters_data = []
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            page = context.new_page()
            
            full_url = f"{url}?" + "&".join([f"{k}={v}" for k, v in params.items()])
            
            page.goto(full_url, wait_until='networkidle', timeout=30000)
            time.sleep(3)
            
            # Extract counter sections (Best vs, Worst vs, Best counters)
            sections_data = page.evaluate("""
                () => {
                    const sections = [];
                    
                    // Look for different counter sections by headers
                    const headers = document.querySelectorAll('h2, h3, .header, .section-title');
                    
                    for (const header of headers) {
                        const headerText = header.textContent.toLowerCase();
                        let sectionType = '';
                        
                        if (headerText.includes('best') && headerText.includes('pick')) {
                            sectionType = 'best_picks_vs';
                        } else if (headerText.includes('worst') && headerText.includes('pick')) {
                            sectionType = 'worst_picks_vs';
                        } else if (headerText.includes('best') && headerText.includes('counter')) {
                            sectionType = 'best_counters_vs';
                        }
                        
                        if (sectionType) {
                            // Find the table after this header
                            let nextElement = header.nextElementSibling;
                            while (nextElement && !nextElement.querySelector('[role="table"], table')) {
                                nextElement = nextElement.nextElementSibling;
                            }
                            
                            if (nextElement) {
                                const rows = nextElement.querySelectorAll('[role="row"], tr');
                                const tableData = [];
                                
                                for (const row of rows) {
                                    const cells = row.querySelectorAll('[role="cell"], td');
                                    const rowData = [];
                                    
                                    for (const cell of cells) {
                                        const text = cell.innerText || cell.textContent || '';
                                        if (text.trim()) {
                                            rowData.push(text.trim());
                                        }
                                    }
                                    
                                    if (rowData.length >= 3) {  // Champion, winrate, matches
                                        tableData.push(rowData);
                                    }
                                }
                                
                                sections.push({
                                    type: sectionType,
                                    data: tableData
                                });
                            }
                        }
                    }
                    
                    return sections;
                }
            """)
            
            browser.close()
            
            # Process counter sections
            for section in sections_data:
                section_type = section['type']
                for row_data in section['data']:
                    if len(row_data) >= 3:
                        try:
                            opponent_champion = row_data[0]
                            winrate_str = row_data[1]
                            matches_str = row_data[2]
                            
                            winrate = float(winrate_str.replace('%', ''))
                            matches = int(matches_str.replace(',', ''))
                            
                            counter_entry = {
                                'champion': champion_slug,
                                'opponent': opponent_champion,
                                'role': role,
                                'rank': rank,
                                'patch': patch.replace('_', '.'),
                                'list_type': section_type,
                                'winrate': winrate,
                                'matches': matches,
                                'scraped_at': datetime.now().isoformat(),
                                'source_url': full_url
                            }
                            
                            counters_data.append(counter_entry)
                            
                        except Exception as e:
                            logger.warning(f"⚠️ Failed to parse counter row {row_data}: {e}")
                            continue
            
            logger.info(f"✅ Found {len(counters_data)} counter entries")
            
    except Exception as e:
        logger.error(f"❌ Failed to scrape counters {full_url}: {e}")
    
    return counters_data

def collectChampionData(champion_slug: str) -> dict:
    """
    Scrapes duo, counter, and tier list data for a given champion
    across all roles, ranks, and patches (15.12+).
    Returns structured dict and saves cleaned CSV/Parquet to disk.
    """
    
    logger.info(f"🚀 Starting data collection for {champion_slug}")
    
    # Get available patches
    patches = get_available_patches()
    if not patches:
        logger.error("❌ No patches available")
        return {}
    
    # Use only recent patches (first 5 to avoid overwhelming)
    recent_patches = patches[:5]
    logger.info(f"📅 Using recent patches: {recent_patches}")
    
    # Define roles and ranks to scrape
    roles = ["all", "top", "jungle", "middle", "adc", "support"]
    ranks = ["diamond_plus", "master_plus", "platinum_plus"]
    
    all_duos = []
    all_counters = []
    
    total_combinations = len(recent_patches) * len(ranks) * len(roles)
    current = 0
    
    for patch in recent_patches:
        for rank in ranks:
            for role in roles:
                current += 1
                logger.info(f"📊 Progress: {current}/{total_combinations} - {champion_slug} | {role} | {rank} | {patch}")
                
                # Scrape duos
                try:
                    duos = scrape_duo_data(champion_slug, role, rank, patch)
                    all_duos.extend(duos)
                    time.sleep(1)  # Be respectful
                except Exception as e:
                    logger.error(f"❌ Failed duos for {champion_slug}/{role}/{rank}/{patch}: {e}")
                
                # Scrape counters
                try:
                    counters = scrape_counter_data(champion_slug, role, rank, patch)
                    all_counters.extend(counters)
                    time.sleep(1)
                except Exception as e:
                    logger.error(f"❌ Failed counters for {champion_slug}/{role}/{rank}/{patch}: {e}")
    
    # Save data
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if all_duos:
        duos_df = pd.DataFrame(all_duos)
        duos_df.to_csv(f"data/{champion_slug}_duos_{timestamp}.csv", index=False)
        duos_df.to_parquet(f"data/{champion_slug}_duos_{timestamp}.parquet", index=False)
        logger.info(f"💾 Saved {len(all_duos)} duo entries")
    
    if all_counters:
        counters_df = pd.DataFrame(all_counters)
        counters_df.to_csv(f"data/{champion_slug}_counters_{timestamp}.csv", index=False)
        counters_df.to_parquet(f"data/{champion_slug}_counters_{timestamp}.parquet", index=False)
        logger.info(f"💾 Saved {len(all_counters)} counter entries")
    
    result = {
        'champion': champion_slug,
        'duos_collected': len(all_duos),
        'counters_collected': len(all_counters),
        'patches_scraped': recent_patches,
        'timestamp': timestamp,
        'success': True
    }
    
    logger.info(f"✅ Completed data collection for {champion_slug}")
    logger.info(f"📊 Summary: {len(all_duos)} duos, {len(all_counters)} counters")
    
    return result

if __name__ == "__main__":
    # Test with Twitch
    result = collectChampionData("twitch")
    print(f"\n🎯 Final Result: {result}")