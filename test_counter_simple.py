#!/usr/bin/env python3
"""
Simple test of counter scraping
"""

from streamlined_scraper import scrape_counter_data

def test_counter():
    print("🧪 Testing counter scraping for Twitch...")
    
    counters = scrape_counter_data("twitch", "15_15")
    
    print(f"✅ Found {len(counters)} counter entries")
    
    if counters:
        # Check for expected champions
        expected = {
            'best_picks_vs': ('Nilah', 56.76, 4228),
            'worst_picks_vs': ('Varus', 45.05, 6979),
            'best_lane_counters_vs': ('Draven', None, 5365)  # No winrate expected for lane counters
        }
        
        for list_type, (expected_champ, expected_wr, expected_matches) in expected.items():
            type_entries = [c for c in counters if c['list_type'] == list_type]
            
            if type_entries:
                print(f"\\n🎯 {list_type.replace('_', ' ').title()}:")
                for entry in type_entries[:3]:  # Show top 3
                    champ = entry['opponent']
                    wr = entry['winrate']
                    matches = entry['matches']
                    gold = entry.get('gold_diff', 'N/A')
                    print(f"   {champ}: {wr}% WR, {matches} matches, {gold} GD")
                    
                    # Check if we found the expected champion
                    if expected_champ.lower() in champ.lower():
                        print(f"   ✅ Found expected {expected_champ}!")
            else:
                print(f"❌ No entries found for {list_type}")
    else:
        print("❌ No counter data found")

if __name__ == "__main__":
    test_counter()