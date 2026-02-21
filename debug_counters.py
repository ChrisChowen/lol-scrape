#!/usr/bin/env python3
"""
Debug counter page structure
"""

from playwright.sync_api import sync_playwright
import time

def debug_counter_page():
    """Debug the counter page structure"""
    
    url = "https://u.gg/lol/champions/twitch/counter?rank=overall&patch=15_15"
    
    print(f"🔍 Debugging counter page: {url}")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = context.new_page()
        
        page.goto(url, wait_until='networkidle', timeout=30000)
        time.sleep(3)
        
        # Check what tables/sections exist
        page_structure = page.evaluate("""
            () => {
                const info = {
                    tables: [],
                    headings: [],
                    sections: []
                };
                
                // Find all tables
                const tables = document.querySelectorAll('[role="table"], table');
                for (let i = 0; i < tables.length; i++) {
                    const table = tables[i];
                    const rows = table.querySelectorAll('[role="row"], tr');
                    info.tables.push({
                        index: i,
                        rowCount: rows.length,
                        html: table.outerHTML.substring(0, 200) + '...'
                    });
                }
                
                // Find headings
                const headings = document.querySelectorAll('h1, h2, h3, h4, h5, h6');
                for (const heading of headings) {
                    const text = heading.textContent.trim();
                    if (text) {
                        info.headings.push(text);
                    }
                }
                
                // Find any text that mentions "best", "worst", "counter"
                const bodyText = document.body.textContent.toLowerCase();
                const keywords = ['best', 'worst', 'counter', 'pick', 'vs'];
                info.keywords_found = keywords.filter(kw => bodyText.includes(kw));
                
                return info;
            }
        """)
        
        browser.close()
        
        print(f"\\n📊 Page Structure:")
        print(f"Tables found: {len(page_structure['tables'])}")
        for table in page_structure['tables']:
            print(f"  Table {table['index']}: {table['rowCount']} rows")
        
        print(f"\\nHeadings found:")
        for heading in page_structure['headings'][:10]:
            print(f"  - {heading}")
        
        print(f"\\nKeywords found: {page_structure['keywords_found']}")

if __name__ == "__main__":
    debug_counter_page()