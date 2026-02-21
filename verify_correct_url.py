#!/usr/bin/env python3
"""
Verify the HTML table data from the correct u.gg URL
URL: https://u.gg/lol/champions/twitch/duos?rank=diamond_plus&patch=15_15
Expected ranking: Zilean, Renata Glasc, Braum, Neeko
Expected Zilean: 382 matches, 57.33% winrate
"""

from playwright.sync_api import sync_playwright
import time
import re
from bs4 import BeautifulSoup

def scrape_correct_url():
    """Scrape the correct u.gg URL provided"""
    
    url = "https://u.gg/lol/champions/twitch/duos?rank=diamond_plus&patch=15_15"
    
    print(f"🔍 Scraping correct URL: {url}")
    print("Expected results: Zilean (382 matches, 57.33% WR), Renata Glasc, Braum, Neeko")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = context.new_page()
        
        try:
            # Navigate to the page
            page.goto(url, wait_until='networkidle', timeout=30000)
            time.sleep(3)  # Give extra time for dynamic content
            
            # Get the HTML content
            content = page.content()
            
            # Save raw HTML for debugging
            with open('raw/twitch_duos_correct_url.html', 'w', encoding='utf-8') as f:
                f.write(content)
            
            print(f"✅ Page loaded successfully, saved HTML to raw/twitch_duos_correct_url.html")
            
            # Try to extract table data using JavaScript
            print("\n📊 Extracting table data...")
            
            table_data = page.evaluate("""
                () => {
                    const rows = document.querySelectorAll('[role="table"] [role="row"], table tbody tr, .rt-tbody .rt-tr, .duos-list-table .rt-tbody .rt-tr');
                    const data = [];
                    
                    for (let i = 0; i < Math.min(rows.length, 20); i++) {
                        const row = rows[i];
                        const cells = row.querySelectorAll('[role="cell"], td, .rt-td');
                        const rowData = [];
                        
                        for (const cell of cells) {
                            const text = cell.innerText || cell.textContent || '';
                            if (text.trim()) {
                                rowData.push(text.trim());
                            }
                        }
                        
                        if (rowData.length > 0) {
                            data.push({
                                row: i + 1,
                                cells: rowData
                            });
                        }
                    }
                    
                    return data;
                }
            """)
            
            print(f"\nFound {len(table_data)} table rows:")
            print("-" * 80)
            
            target_champions = ['zilean', 'renata', 'braum', 'neeko']
            found_targets = []
            
            for row_data in table_data:
                cells = row_data['cells']
                row_text = ' '.join(cells).lower()
                
                # Check if this row contains a target champion
                found_champion = None
                for champ in target_champions:
                    if champ in row_text:
                        found_champion = champ
                        break
                
                if found_champion:
                    print(f"🎯 Row {row_data['row']:2d} ({found_champion.upper()}): {cells}")
                    found_targets.append({
                        'champion': found_champion,
                        'row': row_data['row'],
                        'data': cells
                    })
                else:
                    print(f"   Row {row_data['row']:2d}: {cells}")
            
            # Summary of found targets
            print(f"\n📋 SUMMARY - Found {len(found_targets)} target champions:")
            for i, target in enumerate(found_targets, 1):
                print(f"{i}. {target['champion'].title()}: {target['data']}")
            
            # Try to find Zilean specifically and extract winrate/matches
            zilean_specific = page.evaluate("""
                () => {
                    const pageText = document.body.innerText || document.body.textContent || '';
                    
                    // Look for Zilean with percentage and matches
                    const patterns = [
                        /zilean[\\s\\S]*?([0-9]+(?:\\.[0-9]+)?%)[\\s\\S]*?([0-9]+)[\\s\\S]*?matches?/gi,
                        /([0-9]+(?:\\.[0-9]+)?%)[\\s\\S]*?zilean[\\s\\S]*?([0-9]+)[\\s\\S]*?matches?/gi,
                        /zilean.*?([0-9]+(?:\\.[0-9]+)?)%.*?([0-9]+).*?match/gi
                    ];
                    
                    const results = [];
                    for (const pattern of patterns) {
                        const matches = [...pageText.matchAll(pattern)];
                        for (const match of matches) {
                            results.push(match[0]);
                        }
                    }
                    
                    return results;
                }
            """)
            
            if zilean_specific:
                print(f"\n🎯 Zilean-specific data found:")
                for match in zilean_specific:
                    print(f"   {match}")
                    
                    # Try to extract numbers
                    percentages = re.findall(r'(\d+\.?\d*)%', match)
                    numbers = re.findall(r'\b(\d+)\b', match)
                    
                    if percentages and numbers:
                        print(f"      Possible winrate: {percentages}%")
                        print(f"      Possible matches: {numbers}")
            
            # Check what filters are currently applied
            filters = page.evaluate("""
                () => {
                    const filterElements = document.querySelectorAll('.filter-select, [class*="filter"]');
                    const filters = {};
                    
                    for (const elem of filterElements) {
                        const text = elem.innerText || elem.textContent || '';
                        if (text.includes('Diamond')) filters.rank = text.trim();
                        if (text.includes('15.15')) filters.patch = text.trim();
                        if (text.includes('Ranked')) filters.queue = text.trim();
                        if (text.includes('World')) filters.region = text.trim();
                    }
                    
                    return filters;
                }
            """)
            
            print(f"\n⚙️  Applied filters:")
            for key, value in filters.items():
                print(f"   {key}: {value}")
                
        except Exception as e:
            print(f"❌ Error: {e}")
        
        finally:
            browser.close()

def compare_with_api():
    """Compare the HTML results with our API results"""
    print(f"\n" + "="*80)
    print("COMPARISON: HTML vs API Results")
    print("="*80)
    
    print("\n📊 HTML Results (from u.gg page):")
    print("   Expected: Zilean (382 matches, 57.33% WR)")
    print("   Expected ranking: Zilean, Renata Glasc, Braum, Neeko")
    
    print("\n🔌 API Results (from our scraper):")
    print("   master_plus: Zilean (19 matches, 31.58% WR)")
    print("   platinum_plus: Zilean (4 matches, 50.00% WR)")
    
    print("\n💡 Key Differences:")
    print("   1. Sample size: 382 vs 19/4 matches (~20-95x difference)")
    print("   2. Winrate: 57.33% vs 31.58%/50.00%")
    print("   3. Rank filter: 'Diamond+' vs 'master_plus'/'platinum_plus'")
    
    print("\n🔍 Possible Issues:")
    print("   1. Rank mapping: 'Diamond+' might not map to our 'master_plus' or 'platinum_plus'")
    print("   2. Data aggregation: HTML might aggregate across regions/queues/sub-patches")
    print("   3. API endpoint: We might be hitting a different data source than the frontend")
    print("   4. Role filter: HTML URL doesn't specify role, might aggregate all roles")

if __name__ == "__main__":
    scrape_correct_url()
    compare_with_api()