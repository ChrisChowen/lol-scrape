#!/usr/bin/env python3
"""
Targeted counter scraper using the discovered CSS classes
"""

from playwright.sync_api import sync_playwright
import time
import re

def scrape_counter_data_targeted(champion_slug, patch):
    """Targeted counter scraper using discovered CSS patterns"""
    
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
            
            # Extract data using the specific CSS classes we found
            counter_sections = page.evaluate("""
                () => {
                    const sections = [];
                    
                    // Look for champion names in the specific div class
                    const championElements = document.querySelectorAll('div.text-white.text-\\\\[14px\\\\].font-bold.truncate');
                    
                    for (let i = 0; i < championElements.length; i++) {
                        const championEl = championElements[i];
                        const championName = championEl.textContent.trim();
                        
                        if (championName && championName.length > 2) {
                            // Look for associated data in nearby elements
                            const container = championEl.closest('div[class*="flex"], div[class*="grid"], div[class*="row"]');
                            
                            if (container) {
                                const allText = container.textContent;
                                const cells = [];
                                
                                // Extract all text nodes from the container
                                const walker = document.createTreeWalker(
                                    container,
                                    NodeFilter.SHOW_TEXT,
                                    null,
                                    false
                                );
                                
                                let node;
                                while (node = walker.nextNode()) {
                                    const text = node.textContent.trim();
                                    if (text && !text.includes('\\\\n') && text.length > 0) {
                                        cells.push(text);
                                    }
                                }
                                
                                sections.push({
                                    index: i,
                                    champion: championName,
                                    container_text: allText,
                                    cells: cells,
                                    html: container.outerHTML.substring(0, 200) + '...'
                                });
                            }
                        }
                    }
                    
                    return sections;
                }
            """)
            
            browser.close()
            
            print(f"📊 Found {len(counter_sections)} champion sections")
            
            # Process each section to extract structured data
            for i, section in enumerate(counter_sections):
                champion_name = section['champion']
                cells = section['cells']
                
                print(f"\\nSection {i}: {champion_name}")
                print(f"  Cells: {cells[:10]}...")  # Show first 10 cells
                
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
                            matches = int(cell.replace(',', '').replace(' ', ''))
                        except:
                            pass
                    
                    # Gold difference: starts with + or -, has numbers
                    elif re.match(r'^[+-]\\d+', cell):
                        try:
                            gold_diff = float(cell.replace('+', '').replace(',', ''))
                        except:
                            pass
                
                # Determine table type based on position (rough heuristic)
                if i < len(counter_sections) // 3:
                    table_type = 'best_picks_vs'
                elif i < 2 * len(counter_sections) // 3:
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

def test_targeted_counter():
    """Test the targeted counter scraper"""
    
    print("🧪 Testing targeted counter scraping...")
    
    counters = scrape_counter_data_targeted("twitch", "15_15")
    
    if counters:
        print(f"\\n📊 Results by table type:")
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
    
    return counters

if __name__ == "__main__":
    test_targeted_counter()