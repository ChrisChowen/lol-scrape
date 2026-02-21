#!/usr/bin/env python3
"""
Detailed debug of counter page
"""

from playwright.sync_api import sync_playwright
import time

def debug_counter_detailed():
    """Debug with more detailed counter page inspection"""
    
    url = "https://u.gg/lol/champions/twitch/counter?rank=overall&patch=15_15"
    
    print(f"🔍 Detailed counter debugging: {url}")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = context.new_page()
        
        page.goto(url, wait_until='networkidle', timeout=30000)
        time.sleep(5)  # Wait longer
        
        # Look for any champion names or data rows
        counter_data = page.evaluate("""
            () => {
                // Look for any elements containing champion names we know
                const knownChampions = ['jinx', 'caitlyn', 'ezreal', 'vayne', 'ashe', 'lucian'];
                const foundElements = [];
                
                // Check all text nodes
                const walker = document.createTreeWalker(
                    document.body,
                    NodeFilter.SHOW_TEXT,
                    null,
                    false
                );
                
                let node;
                while (node = walker.nextNode()) {
                    const text = node.textContent.toLowerCase();
                    for (const champ of knownChampions) {
                        if (text.includes(champ)) {
                            foundElements.push({
                                type: 'text',
                                champion: champ,
                                text: text.trim(),
                                parentTag: node.parentElement.tagName,
                                parentClass: node.parentElement.className
                            });
                        }
                    }
                }
                
                // Also look for percentage values (potential winrates)
                const percentageRegex = /\\b\\d+\\.\\d+%/g;
                const percentages = [];
                const bodyText = document.body.textContent;
                const matches = bodyText.match(percentageRegex);
                if (matches) {
                    percentages.push(...matches.slice(0, 10)); // First 10
                }
                
                // Look for any div/section that might contain counter data
                const dataSections = [];
                const allDivs = document.querySelectorAll('div[class*="counter"], div[class*="matchup"], div[class*="vs"], div[class*="table"], div[class*="grid"]');
                for (let i = 0; i < Math.min(allDivs.length, 10); i++) {
                    const div = allDivs[i];
                    const text = div.textContent.trim();
                    if (text.length > 0 && text.length < 500) {
                        dataSections.push({
                            tag: div.tagName,
                            class: div.className,
                            text: text.substring(0, 100)
                        });
                    }
                }
                
                return {
                    championElements: foundElements,
                    percentages: percentages,
                    dataSections: dataSections
                };
            }
        """)
        
        browser.close()
        
        print(f"\\n📊 Counter Data Analysis:")
        
        print(f"\\nChampion references found: {len(counter_data['championElements'])}")
        for elem in counter_data['championElements'][:5]:
            print(f"  - {elem['champion']}: {elem['text'][:50]}...")
        
        print(f"\\nPercentages found: {counter_data['percentages']}")
        
        print(f"\\nData sections: {len(counter_data['dataSections'])}")
        for section in counter_data['dataSections'][:5]:
            print(f"  - {section['tag']}.{section['class'][:30]}: {section['text'][:50]}...")

if __name__ == "__main__":
    debug_counter_detailed()