#!/usr/bin/env python3
"""
Debug the Twitch query by trying different rank tiers and approaches
"""

from lol_scraper import LoLScraper
import pandas as pd

def debug_twitch_query():
    """Try different approaches to find the expected Zilean result"""
    scraper = LoLScraper()
    
    champion = "twitch"
    role = "adc"
    patch = "15_15"
    
    # Try all rank tiers
    ranks = ["all", "platinum_plus", "master_plus"]
    
    all_results = []
    
    for rank in ranks:
        print(f"\n=== Testing {champion} {role} - {rank} - {patch} ===")
        
        duos = scraper.scrape_duo_data(champion, role, rank, patch)
        
        if duos:
            df = pd.DataFrame(duos)
            
            # Find Zilean specifically
            zilean_data = df[df['duo_champion_id'] == 'zilean']
            
            total_entries = len(duos)
            total_matches = df['matches'].sum()
            
            print(f"Total duo entries: {total_entries}")
            print(f"Total matches across all duos: {total_matches}")
            
            if len(zilean_data) > 0:
                z = zilean_data.iloc[0]
                print(f"📊 ZILEAN in {rank}:")
                print(f"   Winrate: {z['winrate']:.2f}%")
                print(f"   Matches: {z['matches']}")
                print(f"   Record: {z['wins']}W-{z['losses']}L")
                
                all_results.append({
                    'rank': rank,
                    'winrate': z['winrate'],
                    'matches': z['matches'],
                    'wins': z['wins'],
                    'losses': z['losses']
                })
            else:
                print(f"❌ Zilean not found in {rank}")
            
            # Show top 5 duos by match count for this rank
            top_by_matches = df.nlargest(5, 'matches')
            print(f"Top 5 duos by sample size in {rank}:")
            for _, row in top_by_matches.iterrows():
                print(f"   {row['duo_champion_id']:12s}: {row['matches']:3d} matches ({row['winrate']:.1f}% WR)")
        
        else:
            print(f"❌ No data found for {rank}")
    
    # Summary
    if all_results:
        print(f"\n🔍 ZILEAN SUMMARY ACROSS ALL RANKS:")
        print("=" * 50)
        for result in all_results:
            print(f"{result['rank']:13s}: {result['winrate']:6.2f}% WR, {result['matches']:3d} matches")
        
        # Check which is closest to expected (57.33% WR, 382 matches)
        print(f"\nExpected: 57.33% WR, 382 matches")
        
        best_match = None
        best_score = float('inf')
        
        for result in all_results:
            # Score based on both winrate and match count differences
            wr_diff = abs(result['winrate'] - 57.33)
            match_diff = abs(result['matches'] - 382) / 10  # Scale match difference
            score = wr_diff + match_diff
            
            if score < best_score:
                best_score = score
                best_match = result
        
        if best_match:
            print(f"🎯 Closest match: {best_match['rank']} ({best_match['winrate']:.2f}% WR, {best_match['matches']} matches)")
    
    # Let's also try to directly inspect the API URL that u.gg might be using
    print(f"\n🔍 API URLs being called:")
    for rank in ranks:
        rank_mapping = {"all": 0, "platinum_plus": 1, "master_plus": 2}
        rank_id = rank_mapping[rank]
        url = f"https://stats2.u.gg/lol/1.5/champion_duos/{patch}/ranked_solo_5x5/29/1.5.0.json"
        print(f"   {rank:13s} (id={rank_id}): {url}")

if __name__ == "__main__":
    debug_twitch_query()