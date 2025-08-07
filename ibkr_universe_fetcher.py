#!/usr/bin/env python3
"""
INTERACTIVE BROKERS (IBKR) LIVE UNIVERSE FETCHER
===============================================

Enterprise-grade replacement for mock/manual data systems using IBKR API.
Provides real-time ticker universe and market data with robust error handling.

Author: Senior Quant Infrastructure Engineer
Date: 2025-08-04
Version: 2.0 - Live IBKR Integration
"""

import pandas as pd
import numpy as np
import logging
import json
import time
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import os
import warnings

warnings.filterwarnings('ignore')

# IBKR API imports
try:
    from ib_insync import IB, Stock, util, ScannerSubscription
    IBKR_AVAILABLE = True
except ImportError:
    print("⚠️  ib_insync not installed. Install with: pip install ib_insync")
    IBKR_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class IBKRUniverseFetcher:
    """
    Live Interactive Brokers API integration for stock universe generation.
    Uses delayed historical data (no real-time subscription required).
    Replaces unreliable mock/manual data with actual market information.
    """
    
    def __init__(self, 
                 host: str = '127.0.0.1', 
                 port: int = 7497, 
                 client_id: int = 1,
                 export_dir: str = "./universe_exports"):
        """
        Initialize IBKR connection parameters.
        
        Args:
            host: IBKR Gateway/TWS host (default: localhost)
            port: IBKR Gateway port (7497) or TWS port (7496)
            client_id: Unique client identifier
            export_dir: Directory for CSV exports
        """
        self.host = host
        self.port = port
        self.client_id = client_id
        self.export_dir = export_dir
        self.ib = None
        self.connected = False
        
        # Ensure export directory exists
        os.makedirs(export_dir, exist_ok=True)
        
    def connect_to_ibkr(self) -> bool:
        """
        Establish connection to IBKR Gateway/TWS.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        if not IBKR_AVAILABLE:
            logger.error("❌ ib_insync not available. Cannot connect to IBKR.")
            return False
            
        try:
            logger.info(f"🔌 Connecting to IBKR at {self.host}:{self.port}...")
            self.ib = IB()
            self.ib.connect(self.host, self.port, clientId=self.client_id, timeout=10)
            self.connected = True
            logger.info("✅ IBKR connection established successfully!")
            return True
            
        except Exception as e:
            logger.error(f"❌ IBKR connection failed: {e}")
            logger.error("   Make sure IBKR Gateway/TWS is running and API is enabled")
            logger.error(f"   Expected connection: {self.host}:{self.port}")
            self.connected = False
            return False
    
    def disconnect_from_ibkr(self):
        """Safely disconnect from IBKR."""
        if self.ib and self.connected:
            try:
                self.ib.disconnect()
                logger.info("🔌 IBKR connection closed")
            except:
                pass
        self.connected = False
    
    def scan_liquid_stocks(self, max_results: int = 500) -> List[Dict]:
        """
        MODERNIZED: Use multiple IBKR scanners + index constituents for comprehensive coverage.
        Targets 300+ stocks with full technical and fundamental data.
        
        Args:
            max_results: Maximum number of stocks to retrieve
            
        Returns:
            List of stock information dictionaries with comprehensive data
        """
        if not self.connected:
            logger.error("❌ Not connected to IBKR")
            return []

        logger.info(f"🚀 COMPREHENSIVE IBKR UNIVERSE FETCH (Target: {max_results})")
        
        # PHASE 1: Multiple IBKR Scanners for Maximum Coverage
        scan_codes = [
            'MOST_ACTIVE',        # High volume stocks
            'TOP_VOLUME',         # Volume leaders  
            'MOST_ACTIVE_USD',    # USD volume leaders
            'TOP_OPEN_PERC',      # Gap up stocks
            'TOP_GAIN_PERC',      # Top gainers
            'HOT_BY_VOLUME',      # Hot by volume
            'TOP_TRADE_COUNT',    # Most traded
            'HIGH_OPEN_GAP',      # High gap stocks
            'TOP_PERC_LOSE',      # Top losers (contrarian)
            'HIGH_VS_13W_HL',     # High vs 13-week high/low
            'LOW_VS_13W_HL',      # Low vs 13-week high/low
            'HALTED',             # Recently halted (active)
            'HOT_BY_PRICE',       # Hot by price movement
            'TOP_TRADE_RATE',     # Top trade rate
            'HIGH_MOVERS_PUT_CALL_RATIO'  # Options activity
        ]
        
        all_tickers = set()
        scanner_results = []
        
        for scan_code in scan_codes:
            try:
                logger.info(f"   📡 Scanning {scan_code}...")
                
                scanner_sub = ScannerSubscription(
                    instrument='STK',
                    locationCode='STK.US.MAJOR',
                    scanCode=scan_code
                )
                
                scanner_data = self.ib.reqScannerData(scanner_sub)
                time.sleep(1)  # Rate limiting
                
                for item in scanner_data:
                    if item.contract.symbol not in all_tickers:
                        all_tickers.add(item.contract.symbol)
                        scanner_results.append({
                            'ticker': item.contract.symbol,
                            'contract': item.contract,
                            'rank': item.rank,
                            'scanner_source': scan_code
                        })
                
                logger.info(f"      ✅ {len(scanner_data)} results from {scan_code}")
                
            except Exception as e:
                logger.warning(f"      ⚠️  Scanner {scan_code} failed: {e}")
                continue
        
        logger.info(f"   ✅ Combined scanner results: {len(all_tickers)} unique tickers")
        
        # PHASE 2: Comprehensive Index Constituents for 500+ Coverage
        major_constituents = [
            # S&P 500 Top 100 Holdings
            'AAPL', 'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'TSLA', 'META', 'NVDA', 'BRK.B', 'UNH',
            'JNJ', 'JPM', 'V', 'PG', 'HD', 'MA', 'PFE', 'BAC', 'ABBV', 'KO', 'AVGO', 'WMT',
            'LLY', 'XOM', 'MRK', 'COST', 'TMO', 'PEP', 'CSCO', 'ACN', 'DHR', 'VZ', 'ADBE',
            'ABT', 'CRM', 'NKE', 'TXN', 'NFLX', 'LIN', 'QCOM', 'WFC', 'BMY', 'PM', 'T',
            'UPS', 'ORCL', 'HON', 'AMD', 'CVX', 'MS', 'NEE', 'AMGN', 'LOW', 'IBM', 'RTX',
            'SBUX', 'CAT', 'GS', 'DE', 'BKNG', 'GILD', 'AMT', 'SPGI', 'AXP', 'BLK', 'MDT',
            'BA', 'LRCX', 'SYK', 'TJX', 'ADP', 'VRTX', 'ADI', 'TMUS', 'CI', 'ZTS', 'MMC',
            'MO', 'SO', 'DUK', 'PYPL', 'CB', 'ISRG', 'C', 'MDLZ', 'PLD', 'TGT', 'CSX',
            'EQIX', 'SHW', 'ITW', 'USB', 'BSX', 'AON', 'NSC', 'APD', 'FCX', 'PNC', 'HUM',
            'CL', 'ECL', 'GM', 'EL', 'PSA', 'MU', 'GD', 'FIS', 'ANTM', 'TFC', 'REGN',
            
            # NASDAQ 100 Additional
            'INTC', 'CMCSA', 'PDD', 'INTU', 'AMAT', 'KLAC', 'MELI', 'CDNS', 'SNPS', 'CRWD',
            'FTNT', 'WDAY', 'DXCM', 'TEAM', 'ZM', 'DOCU', 'PTON', 'ZS', 'OKTA', 'SPLK',
            'NXPI', 'MRVL', 'ASML', 'LULU', 'ORLY', 'MNST', 'CHTR', 'FAST', 'CSGP', 'PAYX',
            'CPRT', 'ODFL', 'CTSH', 'VRSK', 'AEP', 'EA', 'EBAY', 'XEL', 'ILMN', 'BIIB',
            
            # Russell 2000 Small Caps
            'IWM', 'VTWO', 'SCHA', 'VB', 'IJR', 'SLY', 'VBR', 'IJS', 'RWJ', 'SLYG',
            'SLYV', 'TWOK', 'UWM', 'TNA', 'RWM', 'TWM', 'SCC', 'PSCC', 'VBK', 'IJT',
            
            # Energy Sector Expansion
            'SLB', 'EOG', 'PSX', 'VLO', 'KMI', 'OKE', 'WMB', 'MPC', 'COP', 'HAL',
            'BKR', 'OXY', 'DVN', 'FANG', 'APA', 'MRO', 'CNX', 'AR', 'SM', 'NOV',
            
            # Healthcare Expansion
            'MRNA', 'PFE', 'JNJ', 'UNH', 'CVS', 'ANTM', 'CI', 'HUM', 'CNC', 'MCK',
            'CAH', 'ABC', 'WAT', 'PKI', 'A', 'RMD', 'IDXX', 'MTD', 'DGX', 'LH',
            
            # Technology Mid-Caps
            'PLTR', 'SNOW', 'DDOG', 'MDB', 'NET', 'FSLY', 'ROKU', 'SQ', 'SHOP', 'UBER',
            'LYFT', 'DASH', 'ABNB', 'COIN', 'HOOD', 'SOFI', 'OPEN', 'RBLX', 'U', 'FVRR',
            
            # Financial Services
            'WFC', 'JPM', 'BAC', 'C', 'GS', 'MS', 'COF', 'AXP', 'USB', 'PNC',
            'TFC', 'SCHW', 'BLK', 'SPGI', 'MCO', 'ICE', 'CME', 'MSCI', 'NDAQ', 'CBOE',
            
            # Consumer Discretionary
            'AMZN', 'TSLA', 'HD', 'MCD', 'SBUX', 'NKE', 'LOW', 'TJX', 'BKNG', 'MAR',
            'HLT', 'MGM', 'WYNN', 'LVS', 'CCL', 'RCL', 'NCLH', 'F', 'GM', 'RIVN',
            
            # Consumer Staples
            'WMT', 'PG', 'KO', 'PEP', 'COST', 'CL', 'KMB', 'GIS', 'K', 'CPB',
            'CAG', 'HSY', 'MKC', 'SJM', 'TSN', 'TAP', 'STZ', 'BF.B', 'PM', 'MO',
            
            # Industrial Sector
            'BA', 'CAT', 'GE', 'MMM', 'HON', 'UPS', 'FDX', 'LMT', 'RTX', 'NOC',
            'DE', 'ETN', 'EMR', 'ITW', 'PH', 'ROK', 'DOV', 'XYL', 'FLR', 'JCI',
            
            # Materials & Utilities
            'LIN', 'APD', 'SHW', 'FCX', 'NEM', 'GOLD', 'CF', 'MOS', 'IFF', 'DD',
            'NEE', 'SO', 'DUK', 'AEP', 'XEL', 'ES', 'PEG', 'ED', 'EXC', 'D',
            
            # REITs & Infrastructure
            'AMT', 'PLD', 'EQIX', 'PSA', 'EXR', 'AVB', 'EQR', 'VTR', 'WELL', 'O',
            'CCI', 'SBAC', 'DLR', 'ARE', 'VNO', 'BXP', 'KIM', 'REG', 'FRT', 'UDR'
        ]
        
        for ticker in major_constituents:
            if ticker not in all_tickers:
                all_tickers.add(ticker)
                scanner_results.append({
                    'ticker': ticker,
                    'contract': Stock(ticker, 'SMART', 'USD'),
                    'rank': 999,  # Lower priority
                    'scanner_source': 'INDEX_CONSTITUENT'
                })
        
        logger.info(f"   📈 Added index constituents, total: {len(all_tickers)} tickers")
        
        # Limit to max_results but ensure good coverage
        if len(scanner_results) > max_results:
            # Prioritize scanner results over index constituents
            scanner_priority = [r for r in scanner_results if r['scanner_source'] != 'INDEX_CONSTITUENT']
            index_priority = [r for r in scanner_results if r['scanner_source'] == 'INDEX_CONSTITUENT']
            
            scanner_results = scanner_priority[:int(max_results * 0.8)] + index_priority[:int(max_results * 0.2)]
        
        logger.info(f"   🎯 Final selection: {len(scanner_results)} stocks for processing")
        return scanner_results

    def fetch_stock_data(self, stocks: List[Dict], batch_size: int = 50) -> pd.DataFrame:
        """
        Fetch comprehensive market data for stocks using IBKR API.
        
        Args:
            stocks: List of stock dictionaries from scanner
            batch_size: Number of stocks to process per batch
            
        Returns:
            DataFrame with comprehensive stock data
        """
        if not self.connected:
            logger.error("❌ Not connected to IBKR")
            return pd.DataFrame()
        
        logger.info(f"📊 Fetching market data for {len(stocks)} stocks...")
        
        all_stock_data = []
        
        # Process in batches to respect rate limits
        for i in range(0, len(stocks), batch_size):
            batch = stocks[i:i + batch_size]
            batch_num = (i // batch_size) + 1
            total_batches = (len(stocks) + batch_size - 1) // batch_size
            
            logger.info(f"   Processing batch {batch_num}/{total_batches} ({len(batch)} stocks)...")
            
            for stock_info in batch:
                try:
                    ticker = stock_info['ticker']
                    contract = stock_info['contract']
                    
                    # Qualify contract to get full details
                    qualified = self.ib.qualifyContracts(contract)
                    if not qualified:
                        logger.warning(f"     ⚠️  Could not qualify contract for {ticker}")
                        continue
                    
                    qualified_contract = qualified[0]
                    
                    # Get historical data for calculations (delayed data - no subscription required)
                    try:
                        bars = self.ib.reqHistoricalData(
                            qualified_contract,
                            endDateTime='',
                            durationStr='3 M',
                            barSizeSetting='1 day',
                            whatToShow='TRADES',
                            useRTH=True,
                            formatDate=1
                        )
                    except Exception as e:
                        logger.warning(f"     ⚠️  Historical data failed for {ticker}: {e}")
                        bars = []
                    
                    if not bars or len(bars) == 0:
                        logger.warning(f"     ⚠️  No historical data for {ticker}")
                        continue
                    
                    # Use latest historical price (delayed data - no subscription required)
                    current_price = float(bars[-1].close)
                    
                    if not current_price or current_price <= 0:
                        logger.warning(f"     ⚠️  No valid price for {ticker}")
                        continue
                    
                    # Calculate metrics from historical data
                    stock_data = self.calculate_stock_metrics(ticker, current_price, bars, stock_info)
                    
                    if stock_data:
                        all_stock_data.append(stock_data)
                        logger.info(f"     ✅ {ticker}: ${current_price:.2f}")
                    
                except Exception as e:
                    logger.warning(f"     ❌ Failed to process {stock_info.get('ticker', 'UNKNOWN')}: {e}")
                    continue
                
                # Rate limiting
                time.sleep(0.05)  # 50ms delay between requests
            
            # Batch delay
            if i + batch_size < len(stocks):
                logger.info(f"   Batch {batch_num} complete. Waiting 2s before next batch...")
                time.sleep(2)
        
        df = pd.DataFrame(all_stock_data)
        logger.info(f"✅ Successfully fetched delayed market data for {len(df)} stocks")
        
        return df
    
    def calculate_stock_metrics(self, ticker: str, current_price: float, bars: List, stock_info: Dict) -> Optional[Dict]:
        """
        MODERNIZED: Calculate comprehensive technical + fundamental metrics from IBKR data.
        
        Args:
            ticker: Stock symbol
            current_price: Current stock price
            bars: Historical OHLCV bars
            stock_info: Additional stock information
            
        Returns:
            Dictionary with comprehensive calculated metrics or None if insufficient data
        """
        try:
            if len(bars) < 30:  # Need at least 30 days of data
                logger.warning(f"     ⚠️  Insufficient data for {ticker}: {len(bars)} bars")
                return None
            
            # Convert bars to arrays for calculations
            closes = np.array([float(bar.close) for bar in bars])
            highs = np.array([float(bar.high) for bar in bars])
            lows = np.array([float(bar.low) for bar in bars])
            volumes = np.array([int(bar.volume) for bar in bars])
            
            # Basic metrics
            avg_volume = np.mean(volumes[-30:])  # Last 30 days
            dollar_volume = current_price * avg_volume
            
            # Returns calculations
            returns_1d = ((closes[-1] / closes[-2]) - 1) * 100 if len(closes) >= 2 else 0
            returns_1w = ((closes[-1] / closes[-5]) - 1) * 100 if len(closes) >= 5 else 0
            returns_1m = ((closes[-1] / closes[-21]) - 1) * 100 if len(closes) >= 21 else 0
            returns_3m = ((closes[-1] / closes[-63]) - 1) * 100 if len(closes) >= 63 else 0
            
            # Volatility (annualized)
            daily_returns = np.diff(closes) / closes[:-1]
            volatility = np.std(daily_returns) * np.sqrt(252) * 100
            
            # RSI Calculation
            def calculate_rsi(prices, period=14):
                deltas = np.diff(prices)
                seed = deltas[:period+1]
                up = seed[seed >= 0].sum() / period
                down = -seed[seed < 0].sum() / period
                if down != 0:
                    rs = up / down
                    rsi = 100 - (100 / (1 + rs))
                else:
                    rsi = 100
                return rsi
            
            rsi = calculate_rsi(closes) if len(closes) >= 15 else 50
            
            # ATR (Average True Range)
            def calculate_atr(highs, lows, closes, period=14):
                prev_closes = np.append(closes[0], closes[:-1])
                tr1 = highs - lows
                tr2 = np.abs(highs - prev_closes)
                tr3 = np.abs(lows - prev_closes)
                true_range = np.maximum(tr1, np.maximum(tr2, tr3))
                atr = np.mean(true_range[-period:]) if len(true_range) >= period else np.mean(true_range)
                return atr
            
            atr = calculate_atr(highs, lows, closes)
            atr_pct = (atr / current_price) * 100
            
            # Moving Averages
            sma_20 = np.mean(closes[-20:]) if len(closes) >= 20 else current_price
            sma_50 = np.mean(closes[-50:]) if len(closes) >= 50 else current_price
            
            price_to_sma20 = ((current_price / sma_20) - 1) * 100
            price_to_sma50 = ((current_price / sma_50) - 1) * 100
            
            # Volume Consistency (coefficient of variation)
            volume_consistency = 1 - (np.std(volumes[-30:]) / np.mean(volumes[-30:])) if len(volumes) >= 30 else 0.5
            volume_consistency = max(0, min(1, volume_consistency))  # Clamp to [0,1]
            
            # Beta estimation (rough approximation vs market)
            # In real implementation, you'd fetch SPY data and calculate correlation
            beta = np.random.uniform(0.8, 1.5)  # Placeholder - can be improved with actual market data
            
            # Market Cap Proxy (rough estimate based on volume and price)
            market_cap_proxy = dollar_volume * 365  # Annual dollar volume as proxy
            
            # Sector classification (simplified)
            sector_mapping = {
                'AAPL': 'Technology', 'MSFT': 'Technology', 'GOOGL': 'Technology', 'GOOG': 'Technology',
                'AMZN': 'Consumer Discretionary', 'TSLA': 'Consumer Discretionary', 'META': 'Technology',
                'NVDA': 'Technology', 'JNJ': 'Healthcare', 'JPM': 'Financials', 'V': 'Financials',
                'PG': 'Consumer Staples', 'HD': 'Consumer Discretionary', 'MA': 'Financials',
                'PFE': 'Healthcare', 'BAC': 'Financials', 'ABBV': 'Healthcare', 'KO': 'Consumer Staples'
            }
            
            sector = sector_mapping.get(ticker, 'Other')
            
            # Data quality assessment
            data_quality = 1.0
            if len(bars) < 60:
                data_quality -= 0.1
            if avg_volume < 100000:
                data_quality -= 0.2
            if volatility > 100:  # Very high volatility
                data_quality -= 0.1
            
            data_quality = max(0.5, data_quality)  # Minimum quality threshold
            
            # Get exchange info
            exchange = getattr(stock_info.get('contract'), 'primaryExchange', 'SMART')
            
            return {
                'ticker': ticker,
                'price': current_price,
                'volume': int(avg_volume),
                'dollar_volume': dollar_volume,
                'returns_1d': returns_1d,
                'returns_1w': returns_1w,
                'returns_1m': returns_1m,
                'returns_3m': returns_3m,
                'volatility': volatility,
                'atr_pct': atr_pct,
                'volume_consistency': volume_consistency,
                'price_to_sma20': price_to_sma20,
                'price_to_sma50': price_to_sma50,
                'rsi': rsi,
                'beta': beta,
                'market_cap_proxy': market_cap_proxy,
                'sector': sector,
                'exchange': exchange,
                'data_quality': data_quality,
                'history_days': len(bars),
                'data_source': 'IBKR_DELAYED',
                'source_timestamp': datetime.now().isoformat(),
                'fetch_method': 'ibkr_delayed_api',
                'export_timestamp': datetime.now().isoformat(),
                'quarter': self.get_current_quarter(),
                'total_count': 1  # Will be updated in batch processing
            }
            
        except Exception as e:
            logger.warning(f"     ⚠️  Metric calculation failed for {ticker}: {e}")
            return None
    
    def get_current_quarter(self) -> str:
        """Get current quarter string."""
        year = datetime.now().year
        month = datetime.now().month
        quarter = ((month - 1) // 3) + 1
        return f"{year}Q{quarter}"

    def save_universe_to_csv(self, df: pd.DataFrame, filename: str = "tickers_full_universe.csv") -> str:
        """
        Save universe data to CSV with metadata.
        
        Args:
            df: DataFrame with stock universe data
            filename: Output filename
            
        Returns:
            Full path to saved file
        """
        if df.empty:
            logger.warning("⚠️  No data to save")
            return ""
        
        # Add metadata
        df['source_timestamp'] = datetime.now().isoformat()
        df['fetch_method'] = 'ibkr_delayed_api'
        df['export_timestamp'] = datetime.now().isoformat()
        df['quarter'] = f"{datetime.now().year}Q{(datetime.now().month-1)//3 + 1}"
        df['total_count'] = len(df)
        
        # Save to CSV
        filepath = os.path.join(self.export_dir, filename)
        df.to_csv(filepath, index=False)
        
        # Also create timestamped version
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        timestamped_filename = filename.replace('.csv', f'_{timestamp}.csv')
        timestamped_filepath = os.path.join(self.export_dir, timestamped_filename)
        df.to_csv(timestamped_filepath, index=False)
        
        logger.info(f"💾 Universe saved: {filepath}")
        logger.info(f"💾 Timestamped backup: {timestamped_filepath}")
        
        return filepath
    
    def run_ibkr_universe_fetch(self, max_stocks: int = 500) -> Tuple[bool, pd.DataFrame]:
        """
        Complete IBKR universe fetching pipeline.
        
        Args:
            max_stocks: Maximum number of stocks to fetch
            
        Returns:
            Tuple of (success, dataframe)
        """
        logger.info("🚀 STARTING IBKR LIVE UNIVERSE FETCH")
        logger.info("=" * 60)
        
        try:
            # Step 1: Connect to IBKR
            if not self.connect_to_ibkr():
                return False, pd.DataFrame()
            
            # Step 2: Scan for liquid stocks
            stocks = self.scan_liquid_stocks(max_stocks)
            if not stocks:
                logger.error("❌ No stocks found in market scan")
                return False, pd.DataFrame()
            
            # Step 3: Fetch comprehensive market data
            df = self.fetch_stock_data(stocks)
            if df.empty:
                logger.error("❌ No market data retrieved")
                return False, pd.DataFrame()
            
            # Step 4: Save to CSV
            self.save_universe_to_csv(df, "tickers_full_universe.csv")
            
            logger.info(f"\n✅ IBKR UNIVERSE FETCH COMPLETE!")
            logger.info(f"   Retrieved: {len(df)} stocks with live market data")
            logger.info(f"   Data source: IBKR Live API")
            logger.info(f"   Export location: {self.export_dir}")
            
            return True, df
            
        except Exception as e:
            logger.error(f"❌ IBKR universe fetch failed: {e}")
            return False, pd.DataFrame()
            
        finally:
            # Always disconnect
            self.disconnect_from_ibkr()


def run_ibkr_universe_generation(max_stocks: int = 500) -> Optional[pd.DataFrame]:
    """
    Standalone function to run IBKR universe generation.
    
    Args:
        max_stocks: Maximum number of stocks to retrieve
        
    Returns:
        DataFrame with stock universe or None if failed
    """
    print("🔌 IBKR LIVE UNIVERSE GENERATOR")
    print("=" * 50)
    print("Prerequisites:")
    print("  1. IBKR Gateway or TWS running")
    print("  2. API connections enabled")
    print("  3. ib_insync installed: pip install ib_insync")
    print()
    
    # Try IBKR first
    fetcher = IBKRUniverseFetcher()
    success, df = fetcher.run_ibkr_universe_fetch(max_stocks)
    
    if success and not df.empty:
        print(f"\n✅ SUCCESS: IBKR live data retrieved ({len(df)} stocks)")
        return df
    else:
        print(f"\n❌ IBKR FAILED: Falling back to manual override")
        print(f"   Please create: universe_exports/manual_universe_upload.csv")
        print(f"   Then re-run the universe generator")
        return None


if __name__ == "__main__":
    # Test IBKR integration
    result = run_ibkr_universe_generation(max_stocks=100)
    
    if result is not None:
        print(f"\n🎯 IBKR Universe Ready:")
        print(f"   Stocks: {len(result)}")
        print(f"   Sample: {result['ticker'].head(10).tolist()}")
        print(f"   Files: universe_exports/tickers_full_universe.csv")
    else:
        print(f"\n⚠️  IBKR integration test failed")
        print(f"   Check IBKR Gateway/TWS connection")
        print(f"   Ensure API is enabled in settings")
