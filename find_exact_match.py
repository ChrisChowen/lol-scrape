#!/usr/bin/env python3
"""
Find the exact Zilean entry that matches 57.33% winrate and ~382 matches
"""

import requests
import json

def find_exact_zilean_match():
    """Find the exact Zilean match"""
    
    url = "https://stats2.u.gg/lol/1.5/champion_duos/15_15/ranked_solo_5x5/29/1.5.0.json"
    
    print(f"🔍 Looking for EXACT match: Zilean ~57.33% WR, ~382 matches")
    
    response = requests.get(url)
    data = response.json()
    
    # Zilean's champion ID is 26
    zilean_id = 26
    
    # Look for matches with winrate close to 57.33% and matches close to 382
    target_winrate = 57.33
    target_matches = 382
    
    close_matches = []
    
    for rank_id in data.keys():
        rank_data = data[rank_id]
        
        if isinstance(rank_data, dict):
            for role_id in rank_data.keys():
                role_data = rank_data[role_id]
                
                if isinstance(role_data, dict):
                    for tier_id in role_data.keys():
                        tier_data = role_data[tier_id]
                        
                        if isinstance(tier_data, list) and len(tier_data) >= 2:
                            entries = tier_data[0]
                            
                            for entry in entries:
                                if len(entry) >= 10:
                                    champ_id = entry[0]
                                    wins = entry[1]
                                    losses = entry[2]
                                    total_games = wins + losses
                                    winrate = (wins / total_games * 100) if total_games > 0 else 0
                                    
                                    if champ_id == zilean_id:
                                        # Check if close to target
                                        wr_diff = abs(winrate - target_winrate)
                                        match_diff = abs(total_games - target_matches)
                                        
                                        if wr_diff < 5 or match_diff < 50:  # Close matches
                                            close_matches.append({
                                                'rank_id': rank_id,
                                                'role_id': role_id, 
                                                'tier_id': tier_id,
                                                'wins': wins,
                                                'losses': losses,
                                                'matches': total_games,
                                                'winrate': round(winrate, 2),
                                                'wr_diff': round(wr_diff, 2),
                                                'match_diff': match_diff,
                                                'entry': entry
                                            })
    
    print(f"\n🎯 Found {len(close_matches)} close matches:")
    print("=" * 100)
    
    # Sort by combined score (winrate diff + scaled match diff)
    close_matches.sort(key=lambda x: x['wr_diff'] + x['match_diff']/10)
    
    for i, match in enumerate(close_matches[:10], 1):  # Top 10
        print(f"{i:2d}. Rank {match['rank_id']:2s} | Role {match['role_id']:2s} | Tier {match['tier_id']} | "
              f"{match['winrate']:6.2f}% (Δ{match['wr_diff']:5.2f}) | "
              f"{match['matches']:3d} matches (Δ{match['match_diff']:3d}) | "
              f"{match['wins']}W-{match['losses']}L")
    
    # Now look specifically for the data that appears in the HTML table
    # The HTML shows Role is ADC (role_id 4) for Twitch
    print(f"\n🔍 Looking specifically at ADC role (role_id=4) combinations:")
    
    adc_matches = [m for m in close_matches if m['role_id'] == '4']
    if adc_matches:
        print("ADC role matches:")
        for match in adc_matches:
            print(f"   Rank {match['rank_id']:2s} | Tier {match['tier_id']} | "
                  f"{match['winrate']:6.2f}% | {match['matches']:3d} matches | "
                  f"{match['wins']}W-{match['losses']}L")
    else:
        print("   No ADC matches found in close results")
    
    # Check what the structure looks like for rank 12 (which seems to be Diamond+)
    print(f"\n🔍 Examining Rank 12 structure (likely Diamond+):")
    if '12' in data:
        rank12_data = data['12']
        print(f"   Available roles in Rank 12: {list(rank12_data.keys())}")
        
        # Look at ADC role specifically
        if '4' in rank12_data:
            adc_data = rank12_data['4']
            print(f"   Available tiers in Rank 12, Role 4 (ADC): {list(adc_data.keys())}")
            
            for tier_id in adc_data.keys():
                tier_data = adc_data[tier_id]
                if isinstance(tier_data, list) and len(tier_data) >= 2:
                    entries = tier_data[0]
                    print(f"   Tier {tier_id}: {len(entries)} entries")
                    
                    # Look for Zilean in this tier
                    for entry in entries:
                        if len(entry) >= 10 and entry[0] == zilean_id:
                            wins, losses = entry[1], entry[2]
                            total = wins + losses
                            wr = (wins/total*100) if total > 0 else 0
                            print(f"      ZILEAN FOUND: {wr:.2f}% WR, {total} matches ({wins}W-{losses}L)")

if __name__ == "__main__":
    find_exact_zilean_match()