#!/usr/bin/env python3
"""
Final working counter scraper that expands container search
"""

from playwright.sync_api import sync_playwright
import time
import re

def scrape_counter_data_final(champion_slug, patch):
    """Final counter scraper with expanded container search"""
    
    url = f"https://u.gg/lol/champions/{champion_slug}/counter?rank=overall&patch={patch}"
    
    print(f"🔍 Scraping counters: {champion_slug} | overall | {patch}")
    
    counters_data = []
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            page = context.new_page()
            
            page.goto(url, wait_until='networkidle', timeout=30000)
            time.sleep(5)
            
            # Extract data with expanded container search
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
            
            print(f"📊 Found {len(counter_sections)} champion sections with data")
            
            # Process each section to extract structured data
            processed_champions = set()  # Avoid duplicates
            
            for i, section in enumerate(counter_sections):
                champion_name = section['champion']
                cells = section['cells']
                
                # Skip if we've already processed this champion
                if champion_name in processed_champions:
                    continue
                
                processed_champions.add(champion_name)
                
                print(f"\\nSection {i}: {champion_name}")
                print(f"  Cells: {cells}")
                
                # Look for winrate (percentage) and matches (large number)
                winrate = None
                matches = None
                gold_diff = None
                
                for cell in cells:
                    # Winrate: percentage
                    if '%' in cell and re.match(r'^\\d+\\.?\\d*%$', cell.strip()):
                        try:
                            winrate = float(cell.replace('%', ''))
                        except:
                            pass
                    
                    # Matches: large number (3+ digits), possibly with commas
                    elif re.match(r'^\\d{3,}$|^\\d{1,3}(,\\d{3})+$', cell.replace(' ', '')):
                        try:
                            candidate_matches = int(cell.replace(',', '').replace(' ', ''))
                            # Prefer larger numbers (more likely to be match counts)
                            if matches is None or candidate_matches > matches:
                                matches = candidate_matches
                        except:
                            pass
                    
                    # Gold difference: starts with + or -, has numbers
                    elif re.match(r'^[+-]\\d+', cell):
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
                        'source_url': url
                    }
                    
                    counters_data.append(counter_entry)
                    print(f"  ✅ Parsed: {table_type} | {winrate}% | {matches} matches | {gold_diff} GD")
                else:
                    print(f"  ⚠️ Insufficient data for {champion_name}")
            
            print(f"\\n✅ Found {len(counters_data)} counter entries")
            
    except Exception as e:
        print(f"❌ Failed to scrape {url}: {e}")
    
    return counters_data

def test_final_counter():
    """Test the final counter scraper"""
    
    print("🧪 Testing final counter scraping...")
    
    counters = scrape_counter_data_final("twitch", "15_15")
    
    if counters:
        print(f"\\n📊 Final Results:")
        expected = {
            'best_picks_vs': ('Nilah', 56.76, 4228),
            'worst_picks_vs': ('Varus', 45.05, 6979),
            'best_lane_counters_vs': ('Draven', None, 5365)
        }
        
        for table_type in ['best_picks_vs', 'worst_picks_vs', 'best_lane_counters_vs']:
            type_entries = [c for c in counters if c['list_type'] == table_type]
            print(f"\\n{table_type.replace('_', ' ').title()}: {len(type_entries)} entries")
            
            for entry in type_entries[:5]:  # Show first 5
                champ = entry['opponent']
                wr = entry['winrate']
                matches = entry['matches'] 
                gold = entry.get('gold_diff', 'N/A')
                print(f"   {champ}: {wr}% WR, {matches} matches, {gold} GD")
                
                # Check against expected
                expected_champ, expected_wr, expected_matches = expected.get(table_type, (None, None, None))
                if expected_champ and expected_champ.lower() in champ.lower():
                    print(f"   🎯 MATCH! Expected {expected_champ}: {expected_wr}% WR, {expected_matches} matches")
    else:
        print("❌ No counter data found")
    
    return counters

if __name__ == "__main__":
    test_final_counter()