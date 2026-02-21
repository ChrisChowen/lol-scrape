#!/usr/bin/env python3
"""
Simple test of the fixed scraper
"""

from lol_scraper_fixed import scrape_duo_data, get_available_patches

def test_simple():
    print("🧪 Testing simple duo scraping...")
    
    # Test the known working case: Twitch duos, Diamond+, patch 15_15
    duos = scrape_duo_data("twitch", "all", "diamond_plus", "15_15")
    
    print(f"✅ Found {len(duos)} duo entries")
    
    if duos:
        # Check if we found Zilean
        zilean_entries = [d for d in duos if 'zilean' in d['duo_champion'].lower()]
        if zilean_entries:
            zilean = zilean_entries[0]
            print(f"🎯 ZILEAN FOUND!")
            print(f"   Winrate: {zilean['winrate']}%")
            print(f"   Matches: {zilean['matches']}")
            print(f"   Expected: 57.33% WR, 382 matches")
            
            # Check if it's close to expected
            if abs(zilean['winrate'] - 57.33) < 1 and abs(zilean['matches'] - 382) < 50:
                print("✅ Data matches expected values!")
            else:
                print("⚠️ Data doesn't match expected values")
        else:
            print("❌ Zilean not found in results")
            print("Top 3 duos found:")
            for i, duo in enumerate(duos[:3], 1):
                print(f"   {i}. {duo['duo_champion']}: {duo['winrate']}% ({duo['matches']} matches)")
    else:
        print("❌ No duo data found")

if __name__ == "__main__":
    test_simple()