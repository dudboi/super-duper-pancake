#!/usr/bin/env python3
"""
Test script to verify ticker updater integration with config_tickers.py
"""

import sys
import os

# Add the finrl directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'finrl'))

def test_ticker_integration():
    """Test the ticker updater integration."""
    print("Testing FinRL Ticker Integration")
    print("=" * 50)
    
    try:
        # Test importing config_tickers with auto-update functionality
        from finrl import config_tickers
        
        print("✅ Successfully imported config_tickers")
        
        # Test accessing ticker lists (should maintain original variable names)
        print(f"📊 DOW_30_TICKER length: {len(config_tickers.DOW_30_TICKER)}")
        print(f"📊 SP_500_TICKER length: {len(config_tickers.SP_500_TICKER)}")  
        print(f"📊 NAS_100_TICKER length: {len(config_tickers.NAS_100_TICKER)}")
        
        # Test the new getter functions
        print("\nTesting getter functions:")
        dow_tickers = config_tickers.get_dow_30_tickers()
        sp500_tickers = config_tickers.get_sp_500_tickers()
        nasdaq_tickers = config_tickers.get_nasdaq_100_tickers()
        
        print(f"📈 get_dow_30_tickers() returned {len(dow_tickers)} tickers")
        print(f"📈 get_sp_500_tickers() returned {len(sp500_tickers)} tickers")
        print(f"📈 get_nasdaq_100_tickers() returned {len(nasdaq_tickers)} tickers")
        
        # Show first 5 DOW tickers as example
        print(f"\nFirst 5 DOW 30 tickers: {dow_tickers[:5]}")
        
        # Test manual update function
        print("\nTesting manual update functionality...")
        config_tickers.update_tickers_now()
        print("✅ Manual update completed successfully")
        
        print("\n" + "=" * 50)
        print("🎉 All tests passed! Integration working correctly.")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_ticker_integration()
    sys.exit(0 if success else 1)
