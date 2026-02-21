#!/usr/bin/env python3
"""
Comprehensive analysis of the u.gg API structure to understand rank/role/tier mapping
"""

import requests
import json

def analyze_api_structure():
    """Analyze the complete API structure"""
    
    url = "https://stats2.u.gg/lol/1.5/champion_duos/15_15/ranked_solo_5x5/29/1.5.0.json"
    
    print(f"🔍 Comprehensive API Structure Analysis")
    print(f"URL: {url}")
    print("=" * 80)
    
    response = requests.get(url)
    data = response.json()
    
    # Map known information
    zilean_id = 26
    twitch_id = 29
    
    print(f"\n📊 Data Structure Overview:")
    print(f"Available ranks: {sorted(data.keys(), key=int)}")
    
    # Analyze each rank
    for rank_id in sorted(data.keys(), key=int):
        rank_data = data[rank_id]
        
        if isinstance(rank_data, dict):
            print(f"\n🏆 RANK {rank_id}:")
            print(f"   Available roles: {sorted(rank_data.keys(), key=int)}")
            
            zilean_counts = []
            
            for role_id in sorted(rank_data.keys(), key=int):
                role_data = rank_data[role_id]
                
                if isinstance(role_data, dict):
                    role_zilean_count = 0
                    
                    for tier_id in sorted(role_data.keys(), key=int):
                        tier_data = role_data[tier_id]
                        
                        if isinstance(tier_data, list) and len(tier_data) >= 2:
                            entries = tier_data[0]
                            
                            # Count Zilean entries in this tier
                            tier_zilean_count = 0
                            for entry in entries:
                                if len(entry) >= 10 and entry[0] == zilean_id:
                                    tier_zilean_count += 1
                                    wins, losses = entry[1], entry[2]
                                    total = wins + losses
                                    wr = (wins/total*100) if total > 0 else 0
                                    
                                    # Check if this is close to our target
                                    if total > 300 and wr > 50:  # Potential matches
                                        print(f"      🎯 POTENTIAL MATCH - Role {role_id}, Tier {tier_id}: "
                                              f"{wr:.2f}% WR, {total} matches ({wins}W-{losses}L)")
                            
                            role_zilean_count += tier_zilean_count
                    
                    if role_zilean_count > 0:
                        zilean_counts.append(f"Role {role_id}: {role_zilean_count}")
            
            if zilean_counts:
                print(f"   Zilean entries: {', '.join(zilean_counts)}")

def check_html_vs_api():
    """Compare what we expect from HTML vs what API shows"""
    
    print(f"\n" + "=" * 80)
    print("HTML vs API COMPARISON")
    print("=" * 80)
    
    print(f"\n📄 Expected from HTML (Diamond+, Patch 15.15, Twitch duos):")
    print(f"   Zilean: 57.33% WR, 382 matches")
    print(f"   URL: https://u.gg/lol/champions/twitch/duos?rank=diamond_plus&patch=15_15")
    
    print(f"\n🔌 API Endpoint Analysis:")
    print(f"   Champion: Twitch (ID: 29)")
    print(f"   Duo Partner: Zilean (ID: 26)")
    print(f"   Queue: ranked_solo_5x5")
    print(f"   Patch: 15_15")
    
    # Test different rank hypotheses
    print(f"\n🧪 Rank Mapping Hypotheses:")
    
    rank_hypotheses = {
        "4": "Diamond+",
        "5": "Diamond+", 
        "12": "Diamond+",
        "11": "Master+",
        "10": "Platinum+"
    }
    
    for rank_id, hypothesis in rank_hypotheses.items():
        print(f"   Rank {rank_id} = {hypothesis}")

def find_winrate_matches():
    """Find entries that match our expected winrate range"""
    
    print(f"\n" + "=" * 80)
    print("WINRATE ANALYSIS")
    print("=" * 80)
    
    url = "https://stats2.u.gg/lol/1.5/champion_duos/15_15/ranked_solo_5x5/29/1.5.0.json"
    response = requests.get(url)
    data = response.json()
    
    zilean_id = 26
    target_wr_min = 55.0  # Close to 57.33%
    target_wr_max = 60.0
    target_matches_min = 300  # Close to 382
    
    matches = []
    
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
                                if len(entry) >= 10 and entry[0] == zilean_id:
                                    wins, losses = entry[1], entry[2]
                                    total = wins + losses
                                    wr = (wins/total*100) if total > 0 else 0
                                    
                                    if (target_wr_min <= wr <= target_wr_max or 
                                        total >= target_matches_min):
                                        matches.append({
                                            'rank_id': rank_id,
                                            'role_id': role_id,
                                            'tier_id': tier_id,
                                            'wins': wins,
                                            'losses': losses,
                                            'matches': total,
                                            'winrate': round(wr, 2)
                                        })
    
    print(f"\n🎯 Found {len(matches)} potential matches:")
    print(f"   Criteria: WR {target_wr_min}-{target_wr_max}% OR matches >= {target_matches_min}")
    
    # Sort by how close to target
    matches.sort(key=lambda x: abs(x['winrate'] - 57.33) + abs(x['matches'] - 382)/10)
    
    for i, match in enumerate(matches[:10], 1):
        print(f"{i:2d}. Rank {match['rank_id']:2s} | Role {match['role_id']:2s} | Tier {match['tier_id']} | "
              f"{match['winrate']:6.2f}% | {match['matches']:3d} matches | "
              f"{match['wins']}W-{match['losses']}L")

if __name__ == "__main__":
    analyze_api_structure()
    check_html_vs_api()
    find_winrate_matches()