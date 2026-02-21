#!/usr/bin/env python3
"""
Test extended data collection across more combinations
"""

from lol_scraper import collectChampionData
import pandas as pd

def test_extended_collection():
    """Test more extensive data collection"""
    print("Starting extended collection test...")
    print("This will collect duo data across multiple roles, ranks, and patches.")
    print("Expected requests: 5 roles × 3 ranks × 5 patches = 75 requests")
    
    response = input("Continue? (y/N): ")
    if response.lower() != 'y':
        print("Skipping extended test.")
        return
    
    # This will collect data for:
    # - All 5 roles (top, jungle, middle, adc, support) 
    # - All 3 ranks (all, platinum_plus, master_plus)
    # - First 5 patches (15_16, 15_15, 15_14, 15_13, 15_12)
    result = collectChampionData("caitlyn")
    
    print(f"\n=== Collection Results ===")
    print(f"Total requests: {result['metadata']['total_requests']}")
    print(f"Duo entries: {len(result['duos'])}")
    print(f"Counter entries: {len(result['counters'])}")
    print(f"Tier entries: {len(result['tiers'])}")
    
    # Analyze duo data
    if result['duos']:
        df_duos = pd.DataFrame(result['duos'])
        print(f"\n=== Duo Data Analysis ===")
        print(f"Shape: {df_duos.shape}")
        print(f"Unique duo champions: {df_duos['duo_champion_id'].nunique()}")
        print(f"Roles covered: {df_duos['role'].unique()}")
        print(f"Ranks covered: {df_duos['rank'].unique()}")
        print(f"Patches covered: {df_duos['patch'].unique()}")
        
        # Show top performers by role
        for role in df_duos['role'].unique():
            role_data = df_duos[df_duos['role'] == role]
            top_duo = role_data.nlargest(1, 'winrate').iloc[0]
            print(f"Best {role} duo: {top_duo['duo_champion_id']} ({top_duo['winrate']:.1f}% over {top_duo['matches']} games)")

if __name__ == "__main__":
    test_extended_collection()