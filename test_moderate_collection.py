#!/usr/bin/env python3
"""
Test moderate data collection - 2 roles, 2 ranks, 2 patches
"""

from lol_scraper import LoLScraper
import pandas as pd
import json
from datetime import datetime

def test_moderate_collection():
    """Test moderate collection with limited combinations"""
    scraper = LoLScraper()
    
    # Test with moderate combinations: 2×2×2 = 8 requests
    champion = "caitlyn"
    roles = ["adc", "support"]  # Test 2 roles
    ranks = ["platinum_plus", "master_plus"]  # Test 2 ranks  
    patches = ["15_16", "15_15"]  # Test 2 patches
    
    print(f"Testing {champion} collection:")
    print(f"Roles: {roles}")
    print(f"Ranks: {ranks}")
    print(f"Patches: {patches}")
    print(f"Total combinations: {len(roles) * len(ranks) * len(patches)} requests")
    print()
    
    all_duos = []
    request_count = 0
    
    for role in roles:
        for rank in ranks:
            for patch in patches:
                print(f"[{request_count+1:2d}] {champion} - {role:7s} - {rank:13s} - {patch}")
                duos = scraper.scrape_duo_data(champion, role, rank, patch)
                all_duos.extend(duos)
                print(f"     → {len(duos)} entries")
                request_count += 1
    
    if all_duos:
        # Create DataFrame
        df = pd.DataFrame(all_duos)
        
        # Save to files
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        csv_file = f"data/{champion}_duos_moderate_{timestamp}.csv"
        parquet_file = f"data/{champion}_duos_moderate_{timestamp}.parquet"
        
        df.to_csv(csv_file, index=False)
        df.to_parquet(parquet_file)
        
        print(f"\n=== Collection Results ===")
        print(f"Total requests: {request_count}")
        print(f"Total entries: {len(all_duos)}")
        print(f"Saved to: {csv_file}")
        
        print(f"\n=== Data Analysis ===")
        print(f"Shape: {df.shape}")
        print(f"Unique duo champions: {df['duo_champion_id'].nunique()}")
        print(f"Roles covered: {sorted(df['role'].unique())}")
        print(f"Ranks covered: {sorted(df['rank'].unique())}")
        print(f"Patches covered: {sorted(df['patch'].unique())}")
        print(f"Average winrate: {df['winrate'].mean():.2f}%")
        print(f"Total matches: {df['matches'].sum()}")
        
        # Show distribution by role
        print(f"\n=== Distribution by Role ===")
        role_stats = df.groupby('role').agg({
            'duo_champion_id': 'nunique',
            'matches': 'sum',
            'winrate': 'mean'
        }).round(2)
        role_stats.columns = ['Unique_Duos', 'Total_Matches', 'Avg_Winrate']
        print(role_stats)
        
        # Show top performers overall
        print(f"\n=== Top 10 Performers (by winrate, min 3 matches) ===")
        filtered = df[df['matches'] >= 3]
        if len(filtered) > 0:
            top = filtered.nlargest(10, 'winrate')[['duo_champion_id', 'role', 'winrate', 'wins', 'losses', 'matches']]
            print(top.to_string(index=False))
        
        return df
    else:
        print("No data collected!")
        return None

if __name__ == "__main__":
    df = test_moderate_collection()