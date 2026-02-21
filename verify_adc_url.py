#!/usr/bin/env python3
"""
Verify the ADC-specific URL to confirm it's defaulting to ADC role
"""

from playwright.sync_api import sync_playwright
import time

def verify_adc_url():
    """Verify the ADC-specific URL"""
    
    url = "https://u.gg/lol/champions/twitch/duos?rank=diamond_plus&patch=15_15&role=adc"
    
    print(f"🔍 Verifying ADC URL: {url}")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = context.new_page()
        
        try:
            page.goto(url, wait_until='networkidle', timeout=30000)
            time.sleep(3)
            
            # Extract table data
            table_data = page.evaluate("""
                () => {
                    const rows = document.querySelectorAll('[role="table"] [role="row"], table tbody tr, .rt-tbody .rt-tr, .duos-list-table .rt-tbody .rt-tr');
                    const data = [];
                    
                    for (let i = 0; i < Math.min(rows.length, 10); i++) {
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
                            data.push(rowData);
                        }
                    }
                    
                    return data;
                }
            """)
            
            print(f"\n📊 Top 10 results from ADC-specific URL:")
            for i, row in enumerate(table_data[:10], 1):
                if len(row) >= 3:  # Has rank, name, winrate
                    champion = row[1] if len(row) > 1 else "Unknown"
                    winrate = row[2] if len(row) > 2 else "Unknown"
                    matches = row[-1] if len(row) > 3 else "Unknown"
                    print(f"{i:2d}. {champion:15s} | {winrate:8s} | {matches} matches")
            
            # Check for Zilean specifically
            zilean_found = any('zilean' in str(row).lower() for row in table_data)
            if zilean_found:
                for row in table_data:
                    if 'zilean' in str(row).lower():
                        print(f"\n🎯 ZILEAN FOUND: {row}")
                        break
            
        except Exception as e:
            print(f"❌ Error: {e}")
        
        finally:
            browser.close()

if __name__ == "__main__":
    verify_adc_url()