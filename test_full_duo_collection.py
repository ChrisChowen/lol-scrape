#!/usr/bin/env python3
"""
Test a small scale data collection and save to files
"""

from lol_scraper import LoLScraper
import pandas as pd
import json
from datetime import datetime

def test_mini_collection():
    """Test collection with just a few combinations"""
    scraper = LoLScraper()
    
    # Test with limited combinations
    champion = "caitlyn"
    roles = ["adc"]  # Just test ADC role
    ranks = ["platinum_plus"]  # Just test one rank
    patches = ["15_16", "15_15"]  # Just test 2 patches
    
    all_duos = []
    
    for role in roles:
        for rank in ranks:
            for patch in patches:
                print(f"Testing {champion} - {role} - {rank} - {patch}")
                duos = scraper.scrape_duo_data(champion, role, rank, patch)
                all_duos.extend(duos)
                print(f"  Found {len(duos)} entries")
    
    if all_duos:
        # Create DataFrame
        df = pd.DataFrame(all_duos)
        
        # Save to files
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        csv_file = f"data/{champion}_duos_mini_{timestamp}.csv"
        parquet_file = f"data/{champion}_duos_mini_{timestamp}.parquet"
        
        df.to_csv(csv_file, index=False)
        df.to_parquet(parquet_file)
        
        print(f"\nSaved {len(all_duos)} total entries to:")
        print(f"  CSV: {csv_file}")
        print(f"  Parquet: {parquet_file}")
        
        print(f"\nData summary:")
        print(f"Shape: {df.shape}")
        print(f"Unique duo champions: {df['duo_champion_id'].nunique()}")
        print(f"Average winrate: {df['winrate'].mean():.2f}%")
        print(f"Total matches: {df['matches'].sum()}")
        
        # Show top duos
        print(f"\nTop 5 duo champions by winrate:")
        top_duos = df.nlargest(5, 'winrate')[['duo_champion_id', 'winrate', 'wins', 'losses', 'matches']]
        print(top_duos.to_string(index=False))
        
        return df
    else:
        print("No data collected!")
        return None

if __name__ == "__main__":
    df = test_mini_collection()