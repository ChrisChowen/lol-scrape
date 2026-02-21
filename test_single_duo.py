#!/usr/bin/env python3
"""
Quick test script to examine just the duo data in detail
"""

from lol_scraper import LoLScraper
import pandas as pd
import json

def test_duo_extraction():
    """Test detailed duo data extraction"""
    scraper = LoLScraper()
    
    # Test single duo extraction
    duos = scraper.scrape_duo_data("caitlyn", "adc", "platinum_plus", "15_16")
    
    if duos:
        print(f"Found {len(duos)} duo entries")
        print("\nSample duo entry:")
        print(json.dumps(duos[0], indent=2))
        
        # Convert to DataFrame and examine
        df = pd.DataFrame(duos)
        print(f"\nDataFrame shape: {df.shape}")
        print(f"\nColumns: {list(df.columns)}")
        print(f"\nDataFrame info:")
        df.info()
        
        print(f"\nSample data:")
        print(df[['duo_champion_id', 'winrate', 'matches', 'wins', 'losses']].head())
        
        # Check winrate calculations
        df['calculated_winrate'] = df['wins'] / (df['wins'] + df['losses']) * 100
        df['winrate_diff'] = abs(df['winrate'] - df['calculated_winrate'])
        
        print(f"\nWinrate validation:")
        print(f"Max winrate difference: {df['winrate_diff'].max()}")
        print(f"Any significant differences: {(df['winrate_diff'] > 0.01).any()}")
        
        return duos
    else:
        print("No duo data found!")
        return []

if __name__ == "__main__":
    duos = test_duo_extraction()