"""
Test script for the LoL scraper
Demonstrates basic usage and validates functionality
"""

from lol_scraper import collectChampionData, LoLScraper
import logging

def test_patch_discovery():
    """Test patch discovery functionality"""
    print("Testing patch discovery...")
    scraper = LoLScraper()
    patches = scraper.get_available_patches("caitlyn")
    print(f"Found patches: {patches[:5]}..." if len(patches) > 5 else f"Found patches: {patches}")
    return patches

def test_data_collection_limited():
    """Test data collection with limited scope for faster testing"""
    print("\nTesting limited data collection...")
    
    # Temporarily modify the scraper to use fewer patches for testing
    scraper = LoLScraper()
    
    # Override patches with just the latest ones
    scraper.patches = ["15_16", "15_15"]  # Only test with 2 patches
    
    # Test duo scraping for one combination
    duos = scraper.scrape_duo_data("caitlyn", "adc", "platinum_plus", "15_16")
    print(f"Duo data test: Found {len(duos)} entries")
    
    # Test counter scraping  
    counters = scraper.scrape_counter_data("caitlyn", "adc", "platinum_plus", "15_16")
    print(f"Counter data test: Found {len(counters)} entries")
    
    # Test tier list scraping
    tiers = scraper.scrape_tier_list_data("adc", "platinum_plus", "15_16")
    print(f"Tier list test: Found {len(tiers)} entries")

def test_full_collection():
    """Test full data collection (WARNING: This will make many requests!)"""
    print("\nStarting full data collection test...")
    print("WARNING: This will make many requests to u.gg and may take a long time!")
    
    response = input("Continue? (y/N): ")
    if response.lower() != 'y':
        print("Skipping full collection test.")
        return
    
    result = collectChampionData("caitlyn")
    
    print(f"\nResults:")
    print(f"Duo entries: {len(result['duos'])}")
    print(f"Counter entries: {len(result['counters'])}")
    print(f"Tier entries: {len(result['tiers'])}")
    print(f"Total requests: {result['metadata']['total_requests']}")

if __name__ == "__main__":
    # Set logging level for testing
    logging.getLogger().setLevel(logging.INFO)
    
    print("LoL Scraper Test Suite")
    print("=" * 50)
    
    try:
        # Test individual components
        patches = test_patch_discovery()
        
        if patches:
            test_data_collection_limited()
            
            # Uncomment the line below to test full collection
            # test_full_collection()
        else:
            print("Could not discover patches, skipping further tests.")
            
    except KeyboardInterrupt:
        print("\nTest interrupted by user.")
    except Exception as e:
        print(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\nTest complete!")