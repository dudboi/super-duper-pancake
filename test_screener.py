#!/usr/bin/env python3
"""
Test the enhanced stock screener
"""

from finrl.stock_screener import screen_ml_training_stocks, StockScreener
import time

print('🚀 RUNNING ENHANCED STOCK SCREENER')
print('='*60)

# Test with smaller parameters to avoid API limits
print('\n🤖 Running ML-Optimized Stock Screening...')
print('   Configuration: 30 stocks, $10M min volume (testing mode)')

start_time = time.time()

# Use smaller, more realistic parameters
results = screen_ml_training_stocks(
    max_stocks=30,  # Smaller for reliable testing
    min_dollar_volume=10_000_000  # $10M instead of $25M for more results
)

total_time = time.time() - start_time

print(f'\n📊 SCREENING RESULTS:')
print(f'   Status: {results.get("strategy", "unknown")}')
print(f'   Selected: {results["count"]} stocks')
print(f'   Total Processing Time: {total_time:.2f}s')

if results['count'] > 0:
    print(f'   Average Price: ${results["avg_price"]:.2f}')
    print(f'   Price Range: ${results["price_range"][0]:.2f} - ${results["price_range"][1]:.2f}')
    print(f'   Average Volume: {results["avg_volume"]:,}')
    print(f'   Average Volatility: {results["avg_volatility"]:.1f}%')
    
    print(f'\n🎯 SELECTED TICKERS:')
    for i, ticker in enumerate(results['tickers'][:15], 1):  # Show first 15
        print(f'   {i:2d}. {ticker}')
    
    if len(results['tickers']) > 15:
        print(f'   ... and {len(results["tickers"]) - 15} more')
    
    print(f'\n📈 SECTOR ALLOCATION:')
    for sector, count in results['sector_allocation'].items():
        pct = (count / results['count']) * 100
        print(f'   {sector}: {count} stocks ({pct:.1f}%)')
        
    # Show top performers if available
    if 'top_10_by_score' in results and results['top_10_by_score']:
        print(f'\n⭐ TOP 5 BY SCORE:')
        for i, stock in enumerate(results['top_10_by_score'][:5], 1):
            ticker = stock['ticker']
            price = stock['price']
            returns = stock.get('returns_3m', 0)
            print(f'   {i}. {ticker:5s} - ${price:6.2f} (3m: {returns:+6.1f}%)')

else:
    print(f'\n❌ NO STOCKS SELECTED')
    if 'error' in results:
        print(f'   Error: {results["error"]}')
    if 'suggested_action' in results:
        print(f'   Suggestion: {results["suggested_action"]}')

print(f'\n✅ Screening completed in {total_time:.2f}s')

# Test with even smaller universe if needed
if results['count'] == 0:
    print('\n🔄 Trying with even smaller constraints...')
    
    simple_screener = StockScreener(
        strategy="ml_training",
        max_stocks=20,
        min_price=5.0,
        min_dollar_volume=1_000_000,  # Just $1M
        min_market_cap=100_000_000,   # $100M
        min_history_years=1
    )
    
    simple_results = simple_screener.screen_stocks()
    
    if simple_results['count'] > 0:
        print(f'✅ Fallback screening found {simple_results["count"]} stocks:')
        for ticker in simple_results['tickers'][:10]:
            print(f'   - {ticker}')
    else:
        print('❌ Even fallback screening failed')
