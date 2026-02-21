#!/usr/bin/env python3
"""
Find which rank tier in the API contains the Diamond+ data (Zilean with 382 matches)
"""

import requests
import json

def find_diamond_rank():
    """Find which rank ID maps to Diamond+"""
    
    url = "https://stats2.u.gg/lol/1.5/champion_duos/15_15/ranked_solo_5x5/29/1.5.0.json"
    
    print(f"🔍 Analyzing API response to find Diamond+ rank...")
    print(f"Looking for Zilean with ~382 matches and ~57% winrate")
    
    response = requests.get(url)
    data = response.json()
    
    print(f"\nAvailable rank tiers: {list(data.keys())}")
    
    # Zilean's champion ID is 26
    zilean_id = 26
    
    found_zilean = []
    
    for rank_id in data.keys():
        rank_data = data[rank_id]
        
        if isinstance(rank_data, dict):
            # Look through all roles for this rank
            for role_id in rank_data.keys():
                role_data = rank_data[role_id]
                
                if isinstance(role_data, dict):
                    # Look through all tiers
                    for tier_id in role_data.keys():
                        tier_data = role_data[tier_id]
                        
                        if isinstance(tier_data, list) and len(tier_data) >= 2:
                            entries = tier_data[0]  # Data entries
                            
                            for entry in entries:
                                if len(entry) >= 10:
                                    champ_id = entry[0]
                                    wins = entry[1]
                                    losses = entry[2]
                                    total_games = wins + losses
                                    winrate = (wins / total_games * 100) if total_games > 0 else 0
                                    
                                    if champ_id == zilean_id:
                                        found_zilean.append({
                                            'rank_id': rank_id,
                                            'role_id': role_id,
                                            'tier_id': tier_id,
                                            'wins': wins,
                                            'losses': losses,
                                            'matches': total_games,
                                            'winrate': round(winrate, 2),
                                            'entry': entry
                                        })
    
    print(f"\n🎯 Found Zilean in {len(found_zilean)} rank/role/tier combinations:")
    print("=" * 80)
    
    for i, result in enumerate(found_zilean, 1):
        print(f"{i:2d}. Rank {result['rank_id']:2s} | Role {result['role_id']} | Tier {result['tier_id']} | "
              f"{result['winrate']:6.2f}% | {result['matches']:3d} matches | "
              f"{result['wins']}W-{result['losses']}L")
    
    # Find the one closest to expected (57.33%, 382 matches)
    target_winrate = 57.33
    target_matches = 382
    
    best_match = None
    best_score = float('inf')
    
    for result in found_zilean:
        wr_diff = abs(result['winrate'] - target_winrate)
        match_diff = abs(result['matches'] - target_matches)
        score = wr_diff + (match_diff / 10)  # Scale match difference
        
        if score < best_score:
            best_score = score
            best_match = result
    
    if best_match:
        print(f"\n🎯 BEST MATCH (closest to 57.33%, 382 matches):")
        print(f"   Rank ID: {best_match['rank_id']}")
        print(f"   Role ID: {best_match['role_id']}")
        print(f"   Tier ID: {best_match['tier_id']}")
        print(f"   Winrate: {best_match['winrate']}% (expected: 57.33%)")
        print(f"   Matches: {best_match['matches']} (expected: 382)")
        print(f"   Record: {best_match['wins']}W-{best_match['losses']}L")
        print(f"   Raw entry: {best_match['entry']}")
        
        return best_match
    
    return None

if __name__ == "__main__":
    result = find_diamond_rank()