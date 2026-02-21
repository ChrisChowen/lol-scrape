#!/usr/bin/env python3
"""
Simple counter scraper using the same approach as the working duo scraper
"""

from playwright.sync_api import sync_playwright
import time
import re

def scrape_counter_data_simple(champion_slug, patch):
    """Simple counter scraper - extract all table-like data and identify sections"""
    
    url = f"https://u.gg/lol/champions/{champion_slug}/counter?rank=overall&patch={patch}"
    
    print(f"🔍 Scraping counters: {champion_slug} | overall | {patch}")
    print(f"URL: {url}")
    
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
            
            # Extract all table data using the same method as duo scraper
            table_data = page.evaluate("""
                () => {
                    const rows = document.querySelectorAll('[role="table"] [role="row"], table tbody tr, .rt-tbody .rt-tr');
                    const allData = [];
                    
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
                        
                        if (rowData.length >= 3) {  // Need at least champion, stat, matches
                            allData.push({
                                rowIndex: i,
                                cells: rowData
                            });
                        }
                    }
                    
                    return allData;
                }
            """)
            
            browser.close()
            
            print(f"📊 Found {len(table_data)} table rows")
            
            # Process and identify the tables
            current_table_type = None
            table_index = 0
            
            for row_info in table_data:
                row_data = row_info['cells']
                
                print(f"Row {row_info['rowIndex']}: {row_data}")
                
                # Try to identify table type from patterns
                # Look for potential champion names and percentages/numbers
                if len(row_data) >= 3:
                    try:
                        # Filter non-empty cells
                        non_empty_cells = [cell for cell in row_data if cell.strip()]
                        
                        if len(non_empty_cells) >= 3:
                            # Assume: [champion, stat(winrate/gold), matches]
                            potential_champion = non_empty_cells[0]
                            potential_stat = non_empty_cells[1] 
                            potential_matches = non_empty_cells[2]
                            
                            # Check if this looks like champion data
                            is_champion = re.match(r'^[A-Za-z][A-Za-z\s\'\.&]+$', potential_champion) and len(potential_champion) > 2
                            has_percentage = '%' in potential_stat
                            has_gold_diff = re.match(r'^[+-]\d+', potential_stat)
                            has_matches = re.match(r'^\d{3,}$|^\d{1,3}(,\d{3})+$', potential_matches.replace(' ', ''))
                            
                            if is_champion and (has_percentage or has_gold_diff) and has_matches:
                                # Determine table type based on data and position
                                if table_index < 20:  # First table
                                    table_type = 'best_picks_vs'
                                elif table_index < 40:  # Second table  
                                    table_type = 'worst_picks_vs'
                                else:  # Third table
                                    table_type = 'best_lane_counters_vs'
                                
                                # Parse the data
                                champion_name = potential_champion
                                winrate = None
                                gold_diff = None
                                matches = None
                                
                                if has_percentage:
                                    try:
                                        winrate = float(potential_stat.replace('%', ''))
                                    except:
                                        pass
                                
                                if has_gold_diff:
                                    try:
                                        gold_diff = float(potential_stat.replace('+', '').replace(',', ''))
                                    except:
                                        pass
                                
                                if has_matches:
                                    try:
                                        matches = int(potential_matches.replace(',', '').replace(' ', ''))
                                    except:
                                        pass
                                
                                counter_entry = {
                                    'champion': champion_slug,
                                    'opponent': champion_name,
                                    'rank': 'overall',
                                    'patch': patch.replace('_', '.'),
                                    'list_type': table_type,
                                    'winrate': winrate,
                                    'matches': matches,
                                    'gold_diff': gold_diff,
                                    'source_url': url
                                }
                                
                                counters_data.append(counter_entry)
                                print(f"   ✅ Parsed: {champion_name} | {table_type} | {winrate}% | {matches} matches")
                                
                    except Exception as e:
                        print(f"   ⚠️ Failed to parse: {e}")
                        continue
                
                table_index += 1
            
            print(f"✅ Found {len(counters_data)} counter entries")
            
    except Exception as e:
        print(f"❌ Failed to scrape {url}: {e}")
    
    return counters_data

def test_simple_counter():
    """Test the simple counter scraper"""
    
    print("🧪 Testing simple counter scraping...")
    
    counters = scrape_counter_data_simple("twitch", "15_15")
    
    if counters:
        print(f"\\n📊 Results by table type:")
        for table_type in ['best_picks_vs', 'worst_picks_vs', 'best_lane_counters_vs']:
            type_entries = [c for c in counters if c['list_type'] == table_type]
            print(f"\\n{table_type.replace('_', ' ').title()}: {len(type_entries)} entries")
            for entry in type_entries[:3]:
                champ = entry['opponent']
                wr = entry['winrate']
                matches = entry['matches'] 
                gold = entry.get('gold_diff', 'N/A')
                print(f"   {champ}: {wr}% WR, {matches} matches, {gold} GD")
    
    return counters

if __name__ == "__main__":
    test_simple_counter()