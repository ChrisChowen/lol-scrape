#!/usr/bin/env python3
"""
Verify the HTML table data on u.gg page for Twitch duos
Expected ranking: Zilean, Renata Glasc, Braum, Neeko
"""

from playwright.sync_api import sync_playwright
import time
import re
from bs4 import BeautifulSoup
import pandas as pd

def scrape_twitch_html_table():
    """Scrape the actual HTML table from u.gg page"""
    
    # Test different URLs to see which gives us the expected results
    test_urls = [
        "https://u.gg/lol/champions/twitch/duos?role=adc&rank=diamond_plus&patch=15_15&region=world",
        "https://u.gg/lol/champions/twitch/duos?role=adc&rank=master_plus&patch=15_15&region=world",
        "https://u.gg/lol/champions/twitch/duos?role=adc&rank=diamond_plus&patch=15_15",
        "https://u.gg/lol/champions/twitch/duos?role=adc&rank=all&patch=15_15&region=world"
    ]
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = context.new_page()
        
        for i, url in enumerate(test_urls):
            print(f"\n{'='*80}")
            print(f"Testing URL {i+1}: {url}")
            print('='*80)
            
            try:
                # Navigate to the page
                page.goto(url, wait_until='networkidle', timeout=30000)
                time.sleep(3)  # Give extra time for dynamic content
                
                # Get the HTML content
                content = page.content()
                
                # Save raw HTML for debugging
                with open(f'raw/twitch_duos_test_{i+1}.html', 'w', encoding='utf-8') as f:
                    f.write(content)
                
                # Parse with BeautifulSoup
                soup = BeautifulSoup(content, 'html.parser')
                
                # Look for table structures
                print("\n🔍 Searching for table data...")
                
                # Try multiple table selectors
                table_selectors = [
                    'table tbody tr',
                    '.rt-tbody .rt-tr',
                    '[role="table"] [role="row"]',
                    '.duos-list-table tbody tr',
                    '.duos-list-table .rt-tbody .rt-tr'
                ]
                
                found_data = False
                for selector in table_selectors:
                    rows = soup.select(selector)
                    if rows:
                        print(f"Found {len(rows)} rows with selector: {selector}")
                        
                        duo_data = []
                        for j, row in enumerate(rows[:20]):  # Limit to first 20 rows
                            try:
                                # Extract text from all cells
                                cells = row.find_all(['td', 'div', 'span'])
                                cell_texts = [cell.get_text(strip=True) for cell in cells if cell.get_text(strip=True)]
                                
                                if cell_texts:
                                    print(f"Row {j+1:2d}: {cell_texts}")
                                    
                                    # Look for champion names and stats
                                    for text in cell_texts:
                                        if any(champ in text.lower() for champ in ['zilean', 'renata', 'braum', 'neeko']):
                                            duo_data.append({
                                                'row': j+1,
                                                'content': cell_texts
                                            })
                                            found_data = True
                                            
                            except Exception as e:
                                continue
                        
                        if duo_data:
                            print(f"\n🎯 Found target champions:")
                            for data in duo_data:
                                print(f"   Row {data['row']}: {data['content']}")
                        
                        break
                
                # Also look for specific champion mentions in the HTML
                champion_mentions = {
                    'zilean': len(re.findall(r'zilean', content, re.IGNORECASE)),
                    'renata': len(re.findall(r'renata', content, re.IGNORECASE)), 
                    'braum': len(re.findall(r'braum', content, re.IGNORECASE)),
                    'neeko': len(re.findall(r'neeko', content, re.IGNORECASE))
                }
                
                print(f"\n📊 Champion mentions in HTML:")
                for champ, count in champion_mentions.items():
                    print(f"   {champ:8s}: {count} mentions")
                
                # Look for data tables or structured data
                data_tables = soup.find_all('table')
                if data_tables:
                    print(f"\n📋 Found {len(data_tables)} table elements")
                    for k, table in enumerate(data_tables):
                        print(f"   Table {k+1}: {len(table.find_all('tr'))} rows")
                
                # Look for React/dynamic content indicators
                react_content = soup.find_all(['div'], class_=re.compile(r'(rt-|table|duo)'))
                if react_content:
                    print(f"\n⚛️  Found {len(react_content)} React/table-like elements")
                
                # Check if page is fully loaded
                loading_elements = soup.find_all(['div'], class_=re.compile(r'loading'))
                if loading_elements:
                    print(f"⚠️  Warning: Found {len(loading_elements)} loading elements - page might not be fully loaded")
                
                if found_data:
                    print(f"\n✅ Successfully found expected champions in this URL!")
                    break
                else:
                    print(f"\n❌ No expected champions found in this URL")
                    
            except Exception as e:
                print(f"❌ Error loading URL: {e}")
                continue
        
        browser.close()

def extract_specific_table_data():
    """Try to extract the specific duo table data using more targeted selectors"""
    
    url = "https://u.gg/lol/champions/twitch/duos?role=adc&rank=diamond_plus&patch=15_15&region=world"
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # Visible browser for debugging
        context = browser.new_context()
        page = context.new_page()
        
        print(f"Loading page: {url}")
        page.goto(url, wait_until='networkidle')
        
        # Wait for table to load
        print("Waiting for table to load...")
        try:
            page.wait_for_selector('[role="table"]', timeout=10000)
        except:
            print("Table selector not found, trying alternative...")
        
        time.sleep(5)  # Additional wait
        
        # Try to extract table data using JavaScript
        print("Extracting table data with JavaScript...")
        
        table_data = page.evaluate("""
            () => {
                const rows = document.querySelectorAll('[role="table"] [role="row"], table tbody tr, .rt-tbody .rt-tr');
                const data = [];
                
                for (let i = 0; i < Math.min(rows.length, 15); i++) {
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
        
        print(f"\n📊 Extracted table data:")
        for row_data in table_data:
            print(f"Row {row_data['row']:2d}: {row_data['cells']}")
            
            # Check for target champions
            row_text = ' '.join(row_data['cells']).lower()
            if any(champ in row_text for champ in ['zilean', 'renata', 'braum', 'neeko']):
                print(f"   🎯 FOUND TARGET CHAMPION!")
        
        # Try to get any Zilean-specific data
        zilean_data = page.evaluate("""
            () => {
                const pageText = document.body.innerText || document.body.textContent || '';
                const zileanMatches = pageText.match(/zilean[^\\n]*([0-9]+(?:\\.[0-9]+)?%)[^\\n]*([0-9]+)[^\\n]*matches?/gi);
                return zileanMatches;
            }
        """)
        
        if zilean_data:
            print(f"\n🎯 Zilean mentions found:")
            for mention in zilean_data:
                print(f"   {mention}")
        
        input("Press Enter to close browser...")
        browser.close()

if __name__ == "__main__":
    print("🔍 Verifying u.gg HTML table data for Twitch duos...")
    print("Expected ranking: Zilean, Renata Glasc, Braum, Neeko")
    
    # First try automated scraping
    scrape_twitch_html_table()
    
    # Then try interactive debugging
    print(f"\n" + "="*80)
    response = input("Run interactive browser debugging? (y/N): ")
    if response.lower() == 'y':
        extract_specific_table_data()