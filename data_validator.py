"""
Data validation utilities for the LoL scraper
Performs sanity checks on scraped data
"""

import pandas as pd
from pathlib import Path
from typing import List, Dict, Tuple
import json

def validate_winrates(df: pd.DataFrame, column: str = 'winrate') -> List[str]:
    """Validate that winrates are within 0-100 range"""
    issues = []
    
    if column not in df.columns:
        issues.append(f"Column '{column}' not found in dataframe")
        return issues
    
    invalid_rates = df[(df[column] < 0) | (df[column] > 100)]
    if len(invalid_rates) > 0:
        issues.append(f"Found {len(invalid_rates)} invalid winrates (outside 0-100 range)")
        for idx, row in invalid_rates.iterrows():
            issues.append(f"  Row {idx}: {column}={row[column]}")
    
    return issues

def validate_matches(df: pd.DataFrame, column: str = 'matches') -> List[str]:
    """Validate that match counts are non-negative integers"""
    issues = []
    
    if column not in df.columns:
        issues.append(f"Column '{column}' not found in dataframe")
        return issues
    
    invalid_matches = df[df[column] < 0]
    if len(invalid_matches) > 0:
        issues.append(f"Found {len(invalid_matches)} negative match counts")
    
    # Check for very low match counts that might indicate parsing issues
    low_matches = df[df[column] < 10]
    if len(low_matches) > 0:
        issues.append(f"Warning: {len(low_matches)} entries with very low match counts (<10)")
    
    return issues

def check_duplicates(df: pd.DataFrame, key_columns: List[str]) -> List[str]:
    """Check for duplicate entries based on key columns"""
    issues = []
    
    missing_cols = [col for col in key_columns if col not in df.columns]
    if missing_cols:
        issues.append(f"Missing key columns for duplicate check: {missing_cols}")
        return issues
    
    duplicates = df.duplicated(subset=key_columns, keep=False)
    if duplicates.any():
        dup_count = duplicates.sum()
        issues.append(f"Found {dup_count} duplicate entries based on {key_columns}")
        
        # Show examples of duplicates
        dup_examples = df[duplicates].head()
        issues.append(f"Example duplicates:\n{dup_examples[key_columns].to_string()}")
    
    return issues

def validate_patch_format(df: pd.DataFrame, column: str = 'patch') -> List[str]:
    """Validate patch format (should be like 15.16)"""
    issues = []
    
    if column not in df.columns:
        issues.append(f"Column '{column}' not found in dataframe")
        return issues
    
    # Convert to string first to handle any non-string values
    patch_series = df[column].astype(str)
    
    # Check patch format
    valid_patch_pattern = r'^\d+\.\d+$'
    invalid_patches = df[~patch_series.str.match(valid_patch_pattern, na=False)]
    
    if len(invalid_patches) > 0:
        issues.append(f"Found {len(invalid_patches)} entries with invalid patch format")
        unique_invalid = invalid_patches[column].unique()
        issues.append(f"Invalid patch formats: {list(unique_invalid)}")
    
    return issues

def validate_roles(df: pd.DataFrame, column: str = 'role', valid_roles: List[str] = None) -> List[str]:
    """Validate role values"""
    issues = []
    
    if valid_roles is None:
        valid_roles = ['top', 'jungle', 'middle', 'adc', 'support']
    
    if column not in df.columns:
        issues.append(f"Column '{column}' not found in dataframe")
        return issues
    
    invalid_roles = df[~df[column].isin(valid_roles)]
    if len(invalid_roles) > 0:
        issues.append(f"Found {len(invalid_roles)} entries with invalid roles")
        unique_invalid = invalid_roles[column].unique()
        issues.append(f"Invalid roles: {list(unique_invalid)}")
        issues.append(f"Valid roles: {valid_roles}")
    
    return issues

def validate_duo_data(df: pd.DataFrame) -> List[str]:
    """Validate duo data specifically"""
    issues = []
    
    required_columns = ['champion_id', 'duo_champion_id', 'role', 'rank', 'patch', 'winrate', 'matches']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        issues.append(f"Missing required columns: {missing_columns}")
        return issues
    
    # Run general validations
    issues.extend(validate_winrates(df))
    issues.extend(validate_matches(df))
    issues.extend(validate_patch_format(df))
    issues.extend(validate_roles(df))
    
    # Check for duplicates
    key_columns = ['champion_id', 'duo_champion_id', 'role', 'rank', 'patch']
    issues.extend(check_duplicates(df, key_columns))
    
    return issues

def validate_counter_data(df: pd.DataFrame) -> List[str]:
    """Validate counter data specifically"""
    issues = []
    
    required_columns = ['champion_id', 'opponent_id', 'role', 'rank', 'patch', 'list_type', 'winrate', 'matches']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        issues.append(f"Missing required columns: {missing_columns}")
        return issues
    
    # Run general validations
    issues.extend(validate_winrates(df))
    issues.extend(validate_matches(df))
    issues.extend(validate_patch_format(df))
    issues.extend(validate_roles(df))
    
    # Validate list types
    valid_list_types = ['best_picks', 'worst_picks', 'lane_counters']
    invalid_types = df[~df['list_type'].isin(valid_list_types)]
    if len(invalid_types) > 0:
        issues.append(f"Found {len(invalid_types)} entries with invalid list_type")
        unique_invalid = invalid_types['list_type'].unique()
        issues.append(f"Invalid list types: {list(unique_invalid)}")
    
    # Check for duplicates
    key_columns = ['champion_id', 'opponent_id', 'role', 'rank', 'patch', 'list_type']
    issues.extend(check_duplicates(df, key_columns))
    
    return issues

def validate_tier_data(df: pd.DataFrame) -> List[str]:
    """Validate tier list data specifically"""
    issues = []
    
    required_columns = ['role', 'champion_id', 'rank', 'patch', 'winrate', 'pickrate', 'banrate', 'matches']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        issues.append(f"Missing required columns: {missing_columns}")
        return issues
    
    # Run general validations
    issues.extend(validate_winrates(df, 'winrate'))
    issues.extend(validate_winrates(df, 'pickrate'))
    issues.extend(validate_winrates(df, 'banrate'))
    issues.extend(validate_matches(df))
    issues.extend(validate_patch_format(df))
    issues.extend(validate_roles(df))
    
    # Check for duplicates
    key_columns = ['role', 'champion_id', 'rank', 'patch']
    issues.extend(check_duplicates(df, key_columns))
    
    return issues

def validate_champion_data(champion_slug: str, data_dir: str = "data") -> Dict[str, List[str]]:
    """Validate all data files for a champion"""
    results = {
        'duos': [],
        'counters': [],
        'tiers': [],
        'general': []
    }
    
    data_path = Path(data_dir)
    if not data_path.exists():
        results['general'].append(f"Data directory '{data_dir}' does not exist")
        return results
    
    # Find latest files for the champion
    duo_files = list(data_path.glob(f"{champion_slug}_duos_*.csv"))
    counter_files = list(data_path.glob(f"{champion_slug}_counters_*.csv"))
    tier_files = list(data_path.glob(f"{champion_slug}_tiers_*.csv"))
    
    if not duo_files and not counter_files and not tier_files:
        results['general'].append(f"No data files found for champion '{champion_slug}'")
        return results
    
    # Validate each data type
    if duo_files:
        latest_duo_file = max(duo_files, key=lambda x: x.stat().st_mtime)
        print(f"Validating duo data: {latest_duo_file.name}")
        try:
            df_duos = pd.read_csv(latest_duo_file)
            results['duos'] = validate_duo_data(df_duos)
            print(f"  Duo data shape: {df_duos.shape}")
        except Exception as e:
            results['duos'].append(f"Error reading duo file: {e}")
    
    if counter_files:
        latest_counter_file = max(counter_files, key=lambda x: x.stat().st_mtime)
        print(f"Validating counter data: {latest_counter_file.name}")
        try:
            df_counters = pd.read_csv(latest_counter_file)
            results['counters'] = validate_counter_data(df_counters)
            print(f"  Counter data shape: {df_counters.shape}")
        except Exception as e:
            results['counters'].append(f"Error reading counter file: {e}")
    
    if tier_files:
        latest_tier_file = max(tier_files, key=lambda x: x.stat().st_mtime)
        print(f"Validating tier data: {latest_tier_file.name}")
        try:
            df_tiers = pd.read_csv(latest_tier_file)
            results['tiers'] = validate_tier_data(df_tiers)
            print(f"  Tier data shape: {df_tiers.shape}")
        except Exception as e:
            results['tiers'].append(f"Error reading tier file: {e}")
    
    return results

def print_validation_report(results: Dict[str, List[str]]) -> None:
    """Print a formatted validation report"""
    print("\n" + "=" * 60)
    print("VALIDATION REPORT")
    print("=" * 60)
    
    total_issues = sum(len(issues) for issues in results.values())
    
    if total_issues == 0:
        print("✅ All validations passed! No issues found.")
        return
    
    print(f"⚠️  Found {total_issues} validation issues:")
    
    for data_type, issues in results.items():
        if issues:
            print(f"\n{data_type.upper()} DATA:")
            print("-" * 30)
            for i, issue in enumerate(issues, 1):
                print(f"{i:2}. {issue}")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python data_validator.py <champion_slug>")
        print("Example: python data_validator.py caitlyn")
        sys.exit(1)
    
    champion_slug = sys.argv[1]
    print(f"Validating data for champion: {champion_slug}")
    
    results = validate_champion_data(champion_slug)
    print_validation_report(results)