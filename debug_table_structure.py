#!/usr/bin/env python3
"""
Debug the table structure to understand the data format
"""

from playwright.sync_api import sync_playwright
import time

def debug_table_structure():
    """Debug the actual table structure"""
    
    url = "https://u.gg/lol/champions/twitch/duos?rank=diamond_plus&patch=15_15"
    
    print(f"🔍 Debugging table structure: {url}")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = context.new_page()
        
        page.goto(url, wait_until='networkidle', timeout=30000)
        time.sleep(3)
        
        # Extract the first few rows with detailed information
        table_data = page.evaluate("""
            () => {
                const rows = document.querySelectorAll('[role="table"] [role="row"], table tbody tr, .rt-tbody .rt-tr');
                const data = [];
                
                for (let i = 0; i < Math.min(rows.length, 5); i++) {
                    const row = rows[i];
                    const cells = row.querySelectorAll('[role="cell"], td, .rt-td');
                    const rowData = [];
                    
                    for (let j = 0; j < cells.length; j++) {
                        const cell = cells[j];
                        const text = cell.innerText || cell.textContent || '';
                        rowData.push({
                            index: j,
                            text: text.trim(),
                            html: cell.innerHTML.substring(0, 100) + '...'
                        });
                    }
                    
                    data.push({
                        rowIndex: i,
                        cells: rowData
                    });
                }
                
                return data;
            }
        """)
        
        browser.close()
        
        print(f"\\n📊 Found {len(table_data)} rows:")
        print("=" * 80)
        
        for row in table_data:
            print(f"\\nRow {row['rowIndex']}:")
            for cell in row['cells']:
                if cell['text']:
                    print(f"  [{cell['index']}] '{cell['text']}'")
            print("-" * 40)

if __name__ == "__main__":
    debug_table_structure()