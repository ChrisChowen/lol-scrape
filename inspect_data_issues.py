#!/usr/bin/env python3
"""
Investigate the data issues found by validator
"""

import pandas as pd

def inspect_issues():
    """Inspect the validation issues"""
    
    # Read the latest data
    df = pd.read_csv("data/caitlyn_duos_mini_20250814_183737.csv")
    
    print(f"Data shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    
    # Check negative matches
    negative_matches = df[df['matches'] < 0]
    print(f"\nNegative matches ({len(negative_matches)} entries):")
    if len(negative_matches) > 0:
        print(negative_matches[['duo_champion_id', 'wins', 'losses', 'matches', 'winrate']].to_string())
    
    # Check low match counts
    low_matches = df[df['matches'] < 10]
    print(f"\nLow match counts ({len(low_matches)} entries):")
    print(low_matches[['duo_champion_id', 'wins', 'losses', 'matches', 'winrate']].head(10).to_string())
    
    # Check if wins + losses matches the matches field
    df['total_games'] = df['wins'] + df['losses']
    df['match_diff'] = df['matches'] - df['total_games']
    
    print(f"\nMatch count discrepancies:")
    print(f"Min difference: {df['match_diff'].min()}")
    print(f"Max difference: {df['match_diff'].max()}")
    print(f"Mean difference: {df['match_diff'].mean():.2f}")
    
    # Show examples with large discrepancies
    large_diff = df[abs(df['match_diff']) > 5]
    if len(large_diff) > 0:
        print(f"\nLarge discrepancies (>{5}):")
        print(large_diff[['duo_champion_id', 'wins', 'losses', 'total_games', 'matches', 'match_diff']].head())
    
    # Check data types
    print(f"\nData types:")
    print(df.dtypes)
    
    # Check for any NaN values
    print(f"\nMissing values:")
    print(df.isnull().sum()[df.isnull().sum() > 0])
    
    return df

if __name__ == "__main__":
    df = inspect_issues()