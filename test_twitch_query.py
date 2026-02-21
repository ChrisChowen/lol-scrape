#!/usr/bin/env python3
"""
Test specific query: Best support duo for Twitch ADC in Diamond+, patch 15.15
Expected: Zilean (382 matches, 57.33% winrate)
"""

from lol_scraper import LoLScraper
from champion_ids import get_champion_id
import pandas as pd

def test_twitch_query():
    """Test the specific Twitch query"""
    scraper = LoLScraper()
    
    # First check if we have Twitch's champion ID
    twitch_id = get_champion_id('twitch')
    print(f"Twitch champion ID: {twitch_id}")
    
    # Note: u.gg uses "master_plus" for Diamond+ equivalent
    # The API doesn't have a specific "diamond_plus" rank, so we'll use master_plus
    # which typically includes Diamond+ players
    
    champion = "twitch"
    role = "adc"  # Twitch ADC
    rank = "master_plus"  # This should be Diamond+ equivalent
    patch = "15_15"  # Patch 15.15
    
    print(f"\nQuery: {champion} {role} - {rank} - {patch}")
    print(f"Looking for best support duo...")
    
    # Get duo data
    duos = scraper.scrape_duo_data(champion, role, rank, patch)
    
    if duos:
        # Convert to DataFrame for analysis
        df = pd.DataFrame(duos)
        
        print(f"\nFound {len(duos)} duo entries")
        
        # Filter for supports (we need to identify support champions)
        # Common support champions - this is a simplified approach
        support_champs = [
            'thresh', 'leona', 'nautilus', 'braum', 'alistar', 'blitzcrank',
            'soraka', 'lulu', 'janna', 'nami', 'sona', 'karma', 'zilean',
            'pyke', 'rakan', 'bard', 'yuumi', 'seraphine', 'senna', 'milio',
            'renata', 'rell', 'taric', 'morgana', 'brand', 'zyra', 'xerath',
            'velkoz', 'swain', 'pantheon', 'galio', 'poppy', 'tahkench'
        ]
        
        # Filter for likely supports
        support_duos = df[df['duo_champion_id'].isin(support_champs)]
        
        print(f"Support duos found: {len(support_duos)}")
        
        if len(support_duos) > 0:
            # Sort by winrate (descending)
            support_duos_sorted = support_duos.sort_values('winrate', ascending=False)
            
            print(f"\nTop 10 support duos for {champion.title()} ADC:")
            print("=" * 60)
            
            top_10 = support_duos_sorted.head(10)
            for idx, row in top_10.iterrows():
                print(f"{row['duo_champion_id']:12s} | {row['winrate']:6.2f}% | {row['wins']:3d}W {row['losses']:3d}L | {row['matches']:3d} matches")
            
            # Check specifically for Zilean
            zilean_data = support_duos[support_duos['duo_champion_id'] == 'zilean']
            if len(zilean_data) > 0:
                z = zilean_data.iloc[0]
                print(f"\n🎯 ZILEAN RESULT:")
                print(f"   Winrate: {z['winrate']:.2f}% (Expected: 57.33%)")
                print(f"   Matches: {z['matches']} (Expected: 382)")
                print(f"   Record: {z['wins']}W-{z['losses']}L")
                
                # Check if this matches expected result
                winrate_match = abs(z['winrate'] - 57.33) < 1.0  # Within 1%
                matches_match = abs(z['matches'] - 382) < 50   # Within 50 matches (API differences)
                
                if winrate_match and matches_match:
                    print("   ✅ MATCHES EXPECTED RESULT!")
                else:
                    print("   ⚠️  Differs from expected result")
                    print(f"      (Expected: 57.33% WR, 382 matches)")
            else:
                print(f"\n❌ Zilean not found in support duos")
        
        else:
            print("No support duos found (might need to adjust support champion list)")
            
            # Show all duos for debugging
            print(f"\nAll duo champions found:")
            for duo in df['duo_champion_id'].unique():
                print(f"  {duo}")
    
    else:
        print("❌ No duo data found!")
        
    return duos

if __name__ == "__main__":
    duos = test_twitch_query()