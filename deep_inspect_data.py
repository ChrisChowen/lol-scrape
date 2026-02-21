#!/usr/bin/env python3
"""
Deep inspection of u.gg page to find where the duo data comes from
"""

from playwright.sync_api import sync_playwright
import json
import re
import time

def deep_inspect_data():
    """Deep inspection of page data sources"""
    
    url = "https://u.gg/lol/champions/twitch/duos?rank=diamond_plus&patch=15_15"
    
    print(f"🔍 Deep inspection of data sources")
    print(f"URL: {url}")
    print("=" * 80)
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        
        page = context.new_page()
        
        try:
            print(f"\n🌐 Loading page...")
            page.goto(url, wait_until='networkidle', timeout=60000)
            time.sleep(5)
            
            # Extract all script tags and look for data
            print(f"\n📜 Extracting all script contents...")
            
            script_contents = page.evaluate("""
                () => {
                    const scripts = document.querySelectorAll('script');
                    const contents = [];
                    
                    for (let i = 0; i < scripts.length; i++) {
                        const script = scripts[i];
                        const content = script.textContent || script.innerHTML || '';
                        
                        if (content.trim()) {
                            contents.push({
                                index: i,
                                hasData: content.includes('zilean') || content.includes('Zilean') || 
                                        content.includes('"57') || content.includes('382') ||
                                        content.includes('duo') || content.includes('champion'),
                                preview: content.substring(0, 100),
                                length: content.length,
                                content: content
                            });
                        }
                    }
                    
                    return contents;
                }
            """)
            
            print(f"\n📊 Found {len(script_contents)} script tags:")
            
            potential_data_scripts = []
            for script in script_contents:
                if script['hasData'] and script['length'] > 100:
                    potential_data_scripts.append(script)
                    print(f"   Script {script['index']:2d}: {script['length']:6d} chars | {script['preview']}...")
            
            print(f"\n🎯 Found {len(potential_data_scripts)} scripts with potential data")
            
            # Look for specific patterns in each script
            for script in potential_data_scripts:
                content = script['content']
                
                print(f"\n🔍 Analyzing Script {script['index']} ({script['length']} chars):")
                
                # Look for JSON data structures
                json_patterns = [
                    r'window\.__[A-Z_]+__\s*=\s*({.*?});',
                    r'self\.__[A-Z_]+__\s*=\s*({.*?});',
                    r'var\s+\w+\s*=\s*({.*?"zilean".*?});',
                    r'const\s+\w+\s*=\s*({.*?"zilean".*?});',
                    r'({.*?"57\.33".*?})',
                    r'({.*?"382".*?})',
                ]
                
                for pattern in json_patterns:
                    matches = re.findall(pattern, content, re.IGNORECASE | re.DOTALL)
                    if matches:
                        print(f"   🎯 Found JSON pattern: {pattern[:30]}...")
                        for match in matches[:3]:  # First 3 matches
                            try:
                                # Try to parse as JSON
                                data = json.loads(match)
                                print(f"      ✅ Valid JSON found! Keys: {list(data.keys())[:10]}")
                                
                                # Look for Zilean or duo data
                                if 'zilean' in str(data).lower() or '57.33' in str(data):
                                    print(f"      🎯 CONTAINS ZILEAN DATA!")
                                    # Save this data
                                    with open(f'script_{script["index"]}_data.json', 'w') as f:
                                        json.dump(data, f, indent=2)
                                    print(f"      💾 Saved to script_{script['index']}_data.json")
                                
                            except json.JSONDecodeError:
                                # Maybe it's embedded in a larger structure
                                print(f"      ⚠️  Not valid JSON, checking for embedded data...")
                                if '57.33' in match or 'zilean' in match.lower():
                                    print(f"      📄 Contains target data: {match[:200]}...")
                
                # Look for specific data patterns
                if '57.33' in content:
                    print(f"   🎯 Contains '57.33' winrate!")
                    # Extract context around it
                    pos = content.find('57.33')
                    context = content[max(0, pos-100):pos+100]
                    print(f"      Context: ...{context}...")
                
                if '382' in content:
                    print(f"   🎯 Contains '382' matches!")
                    pos = content.find('382')
                    context = content[max(0, pos-100):pos+100]
                    print(f"      Context: ...{context}...")
            
            # Also check for any window variables that might contain the data
            print(f"\n🔍 Checking all window variables for data...")
            
            window_vars = page.evaluate("""
                () => {
                    const vars = {};
                    for (const key in window) {
                        try {
                            const value = window[key];
                            if (typeof value === 'object' && value !== null) {
                                const str = JSON.stringify(value);
                                if (str.includes('57.33') || str.includes('382') || 
                                    str.toLowerCase().includes('zilean')) {
                                    vars[key] = value;
                                }
                            }
                        } catch (e) {
                            // Skip variables that can't be accessed
                        }
                    }
                    return vars;
                }
            """)
            
            if window_vars:
                print(f"   🎯 Found {len(window_vars)} window variables with target data:")
                for key, value in window_vars.items():
                    print(f"      {key}: {type(value)} ({len(str(value))} chars)")
                    
                    # Save the data
                    with open(f'window_{key}_data.json', 'w') as f:
                        json.dump(value, f, indent=2, default=str)
                    print(f"      💾 Saved to window_{key}_data.json")
            else:
                print("   ❌ No window variables contain target data")
            
        except Exception as e:
            print(f"❌ Error: {e}")
        
        finally:
            browser.close()

if __name__ == "__main__":
    deep_inspect_data()