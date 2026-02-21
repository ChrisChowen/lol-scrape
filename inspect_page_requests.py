#!/usr/bin/env python3
"""
Inspect the actual network requests made by the u.gg page to understand data mapping
"""

from playwright.sync_api import sync_playwright
import json
import time

def inspect_page_network():
    """Inspect network requests and JavaScript execution"""
    
    url = "https://u.gg/lol/champions/twitch/duos?rank=diamond_plus&patch=15_15"
    
    print(f"🔍 Inspecting page network requests and JS execution")
    print(f"URL: {url}")
    print("=" * 80)
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        
        # Track all network requests
        requests_log = []
        responses_log = []
        
        def log_request(request):
            if any(keyword in request.url for keyword in ['stats', 'api', 'champion', 'duo']):
                requests_log.append({
                    'url': request.url,
                    'method': request.method,
                    'headers': dict(request.headers),
                    'post_data': request.post_data
                })
                print(f"📤 REQUEST: {request.method} {request.url}")
        
        def log_response(response):
            if any(keyword in response.url for keyword in ['stats', 'api', 'champion', 'duo']):
                responses_log.append({
                    'url': response.url,
                    'status': response.status,
                    'headers': dict(response.headers)
                })
                print(f"📥 RESPONSE: {response.status} {response.url}")
        
        page = context.new_page()
        page.on('request', log_request)
        page.on('response', log_response)
        
        try:
            print(f"\n🌐 Loading page...")
            page.goto(url, wait_until='networkidle', timeout=60000)
            time.sleep(5)  # Wait for all async requests
            
            print(f"\n📊 Extracting page data and JavaScript variables...")
            
            # Extract all global JavaScript variables
            js_globals = page.evaluate("""
                () => {
                    const globals = {};
                    
                    // Check for common data variables
                    if (typeof window.__INITIAL_STATE__ !== 'undefined') {
                        globals.__INITIAL_STATE__ = window.__INITIAL_STATE__;
                    }
                    if (typeof window.__SSR_DATA__ !== 'undefined') {
                        globals.__SSR_DATA__ = window.__SSR_DATA__;
                    }
                    if (typeof window.__APOLLO_STATE__ !== 'undefined') {
                        globals.__APOLLO_STATE__ = window.__APOLLO_STATE__;
                    }
                    if (typeof window.REACT_APP_DATA !== 'undefined') {
                        globals.REACT_APP_DATA = window.REACT_APP_DATA;
                    }
                    
                    // Look for any variables containing 'duo', 'champion', or 'stats'
                    for (const key in window) {
                        if (typeof window[key] === 'object' && window[key] !== null) {
                            const keyLower = key.toLowerCase();
                            if (keyLower.includes('duo') || keyLower.includes('champion') || 
                                keyLower.includes('stats') || keyLower.includes('data')) {
                                try {
                                    globals[key] = window[key];
                                } catch (e) {
                                    globals[key] = '[Error accessing: ' + e.message + ']';
                                }
                            }
                        }
                    }
                    
                    return globals;
                }
            """)
            
            print(f"\n🔍 Found JavaScript globals:")
            for key, value in js_globals.items():
                print(f"   {key}: {type(value)} ({len(str(value))} chars)")
            
            # Extract current page filters/settings
            page_settings = page.evaluate("""
                () => {
                    // Try to find current filter settings
                    const settings = {};
                    
                    // Look for filter elements
                    const rankFilter = document.querySelector('[data-testid*="rank"], .rank-filter, .filter-rank');
                    if (rankFilter) {
                        settings.rank = rankFilter.textContent || rankFilter.value;
                    }
                    
                    const patchFilter = document.querySelector('[data-testid*="patch"], .patch-filter, .filter-patch');
                    if (patchFilter) {
                        settings.patch = patchFilter.textContent || patchFilter.value;
                    }
                    
                    const roleFilter = document.querySelector('[data-testid*="role"], .role-filter, .filter-role');
                    if (roleFilter) {
                        settings.role = roleFilter.textContent || roleFilter.value;
                    }
                    
                    // Check URL parameters
                    const urlParams = new URLSearchParams(window.location.search);
                    settings.urlParams = Object.fromEntries(urlParams);
                    
                    return settings;
                }
            """)
            
            print(f"\n⚙️  Page Settings:")
            for key, value in page_settings.items():
                print(f"   {key}: {value}")
            
            # Try to get the actual table data as it appears
            table_data = page.evaluate("""
                () => {
                    // Find all table rows with champion data
                    const rows = document.querySelectorAll('[role="table"] [role="row"], table tbody tr, .rt-tbody .rt-tr');
                    const data = [];
                    
                    for (let i = 0; i < Math.min(rows.length, 5); i++) {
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
            
            print(f"\n📋 Table Data (first 5 rows):")
            for i, row in enumerate(table_data, 1):
                print(f"   {i}. {row}")
            
            # Save detailed logs
            with open('network_requests.json', 'w') as f:
                json.dump({
                    'requests': requests_log,
                    'responses': responses_log,
                    'js_globals': js_globals,
                    'page_settings': page_settings,
                    'table_data': table_data
                }, f, indent=2, default=str)
            
            print(f"\n💾 Saved detailed logs to network_requests.json")
            
            # Check for specific API endpoints
            api_endpoints = [req for req in requests_log if 'stats' in req['url'] or 'api' in req['url']]
            
            print(f"\n🔌 API Endpoints Found ({len(api_endpoints)}):")
            for i, req in enumerate(api_endpoints, 1):
                print(f"   {i}. {req['method']} {req['url']}")
            
            print("✅ Page inspection complete")
            
        except Exception as e:
            print(f"❌ Error: {e}")
        
        finally:
            browser.close()
            
        return {
            'requests': requests_log,
            'responses': responses_log, 
            'js_globals': js_globals,
            'page_settings': page_settings,
            'table_data': table_data
        }

def analyze_specific_responses():
    """Analyze the actual response data from captured requests"""
    
    print(f"\n" + "=" * 80)
    print("ANALYZING CAPTURED API RESPONSES")
    print("=" * 80)
    
    try:
        with open('network_requests.json', 'r') as f:
            data = json.load(f)
        
        print(f"\n📊 Summary:")
        print(f"   Requests captured: {len(data['requests'])}")
        print(f"   Responses captured: {len(data['responses'])}")
        print(f"   JS globals found: {len(data['js_globals'])}")
        
        # Look for data that contains Zilean
        for key, value in data['js_globals'].items():
            if isinstance(value, (dict, list)) and 'zilean' in str(value).lower():
                print(f"\n🎯 Found Zilean data in {key}!")
                print(f"   Preview: {str(value)[:200]}...")
        
    except FileNotFoundError:
        print("❌ network_requests.json not found. Run inspect_page_network() first.")

if __name__ == "__main__":
    page_data = inspect_page_network()
    analyze_specific_responses()