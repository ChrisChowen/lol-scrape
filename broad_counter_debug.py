#!/usr/bin/env python3
"""
Broad debugging of counter page content
"""

from playwright.sync_api import sync_playwright
import time

def debug_counter_content():
    """Debug what's actually on the counter page"""
    
    url = "https://u.gg/lol/champions/twitch/counter?rank=overall&patch=15_15"
    
    print(f"🔍 Broad debugging: {url}")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = context.new_page()
        
        page.goto(url, wait_until='networkidle', timeout=30000)
        time.sleep(5)  # Wait longer
        
        # Look for ANY element containing known champion names and numbers
        broad_search = page.evaluate("""
            () => {
                const knownChampions = ['nilah', 'varus', 'draven', 'jinx', 'caitlyn', 'ezreal'];
                const results = [];
                
                // Search all text content for champion names + percentages/numbers
                const walker = document.createTreeWalker(
                    document.body,
                    NodeFilter.SHOW_TEXT,
                    null,
                    false
                );
                
                let node;
                const textNodes = [];
                while (node = walker.nextNode()) {
                    const text = node.textContent.trim();
                    if (text.length > 0) {
                        textNodes.push({
                            text: text,
                            parent: node.parentElement.tagName + '.' + node.parentElement.className
                        });
                    }
                }
                
                // Look for champion names in text
                for (const textNode of textNodes) {
                    const text = textNode.text.toLowerCase();
                    for (const champ of knownChampions) {
                        if (text.includes(champ)) {
                            results.push({
                                type: 'champion_found',
                                champion: champ,
                                text: textNode.text,
                                context: textNode.parent
                            });
                        }
                    }
                }
                
                // Look for percentage values
                const percentageRegex = /\\b\\d+\\.\\d+%|\\b\\d+%/g;
                const bodyText = document.body.textContent;
                const percentages = bodyText.match(percentageRegex) || [];
                
                // Look for large numbers (potential match counts)
                const numberRegex = /\\b\\d{3,}\\b/g;
                const numbers = bodyText.match(numberRegex) || [];
                
                return {
                    championReferences: results.slice(0, 10),
                    percentages: percentages.slice(0, 10),
                    largeNumbers: numbers.slice(0, 10),
                    totalTextLength: bodyText.length
                };
            }
        """)
        
        browser.close()
        
        print(f"\\n📊 Broad Search Results:")
        print(f"Total page text length: {broad_search['totalTextLength']} characters")
        
        print(f"\\nChampion references found:")
        for ref in broad_search['championReferences']:
            print(f"  - {ref['champion']}: {ref['text'][:50]}... in {ref['context'][:50]}")
        
        print(f"\\nPercentages found: {broad_search['percentages']}")
        print(f"Large numbers found: {broad_search['largeNumbers']}")

if __name__ == "__main__":
    debug_counter_content()