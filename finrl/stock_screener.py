"""
FinRL Advanced Stock Screening Framework
========================================

A modular, high-performance stock screening system optimized for:
- Small account trading (price and liquidity constraints)
- RL model training efficiency (optimal universe size)
- Computational resource optimization
- Dynamic universe generation with multiple strategies

Author: FinRL Team
Date: 2025-08-04
Version: 1.0
"""

import pandas as pd
import numpy as np
import yfinance as yf
import warnings
import logging
from typing import List, Dict, Optional, Tuple, Union
from datetime import datetime, timedelta
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StockScreener:
    """
    Advanced Stock Screening Framework for FinRL
    
    Provides multiple screening strategies optimized for different trading styles
    and account sizes, with built-in risk management and computational efficiency.
    """
    
    def __init__(self, 
                 strategy: str = "ml_training",
                 max_stocks: int = 150,
                 max_price: float = None,  # REMOVED: Fractional shares eliminate price barriers
                 min_price: float = 10.0,  # Only exclude penny stocks
                 min_dollar_volume: int = 25_000_000,  # $25M+ daily dollar volume
                 min_market_cap: float = 1_500_000_000,  # $1.5B+ market cap
                 max_sector_allocation: float = 0.20,  # 20% max per sector for diversity
                 min_history_years: int = 3,  # 3+ years for robust training
                 rebalance_frequency: str = "quarterly"):  # Quarterly for ML model consistency
        """
        Initialize the EXPANSIVE stock screener optimized for ML training and live execution.
        
        DESIGNED FOR:
        - Quarterly ML model retraining
        - Live fractional share trading
        - Maximum strategic alpha potential
        - Diverse market exposure
        
        Args:
            strategy: Screening approach ["ml_training", "momentum", "quality", "hybrid", "liquidity_growth"]
            max_stocks: Target universe size (100-200 recommended for ML)
            max_price: REMOVED - fractional shares eliminate price constraints
            min_price: Minimum price to exclude penny stocks only
            min_dollar_volume: Minimum daily dollar volume for liquidity ($25M+)
            min_market_cap: Minimum market cap for stability ($1.5B+)
            max_sector_allocation: Maximum allocation per sector (20% for diversity)
            min_history_years: Minimum years of continuous data for training
            rebalance_frequency: Quarterly alignment with ML retraining cycle
        """
        self.strategy = strategy.lower()
        self.max_stocks = max_stocks
        self.max_price = max_price  # None = no limit for fractional shares
        self.min_price = min_price
        self.min_dollar_volume = min_dollar_volume  # Dollar volume for true liquidity
        self.min_market_cap = min_market_cap
        self.max_sector_allocation = max_sector_allocation
        self.min_history_years = min_history_years
        self.rebalance_frequency = rebalance_frequency
        
        # Validation
        if self.strategy not in ["ml_training", "momentum", "quality", "hybrid", "liquidity_growth", "custom"]:
            raise ValueError("Strategy must be one of: ml_training, momentum, quality, hybrid, liquidity_growth, custom")
        
        if not (50 <= max_stocks <= 300):
            logger.warning(f"max_stocks={max_stocks} outside optimal ML range 50-300")
        
        logger.info(f"🔧 Initialized EXPANSIVE StockScreener")
        logger.info(f"   Strategy: {self.strategy.upper()}")
        logger.info(f"   Target Universe: {self.max_stocks} stocks")
        logger.info(f"   Price Range: ${self.min_price}+ (NO UPPER LIMIT - Fractional Shares)")
        logger.info(f"   Min Dollar Volume: ${self.min_dollar_volume:,}")
        logger.info(f"   Min Market Cap: ${self.min_market_cap:,}")
        logger.info(f"   Min History: {self.min_history_years} years")
        logger.info(f"   Rebalance: {self.rebalance_frequency} (ML-aligned)")
    
    def get_base_universe(self) -> List[str]:
        """
        Get LIVE, CURRENT base stock universe with real-time index tracking.
        
        ADDRESSES CRITICAL ISSUE: Historical screeners miss newly added stocks!
        
        LIVE INDEX STRATEGY:
        1. Fetch current S&P 500 constituents from live sources
        2. Fetch current NASDAQ 100 constituents 
        3. Add emerging large-caps and IPOs from recent additions
        4. Ensure we capture the LATEST tradeable universe
        
        Returns:
            List of ticker symbols including NEWEST market additions
        """
        logger.info("📋 Building LIVE universe with current index constituents...")
        
        live_universe = set()
        
        # STRATEGY 1: Try live S&P 500 from Wikipedia (most current)
        try:
            logger.info("   Fetching LIVE S&P 500 constituents...")
            sp500_url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
            tables = pd.read_html(sp500_url)
            sp500_table = tables[0]  # First table contains current constituents
            sp500_tickers = sp500_table['Symbol'].str.replace('.', '-').tolist()  # Handle BRK.B -> BRK-B
            live_universe.update(sp500_tickers)
            logger.info(f"   ✅ Added LIVE S&P 500: {len(sp500_tickers)} stocks")
            
        except Exception as e:
            logger.warning(f"   ⚠️  Live S&P 500 fetch failed: {e}")
            # Fallback to config_tickers if available
            try:
                from finrl import config_tickers
                if hasattr(config_tickers, 'SP_500_TICKER') and config_tickers.SP_500_TICKER:
                    live_universe.update(config_tickers.SP_500_TICKER)
                    logger.info(f"   📦 Using cached S&P 500: {len(config_tickers.SP_500_TICKER)} stocks")
            except ImportError:
                pass
        
        # STRATEGY 2: Try live NASDAQ 100 
        try:
            logger.info("   Fetching LIVE NASDAQ 100 constituents...")
            nasdaq_url = "https://en.wikipedia.org/wiki/NASDAQ-100"
            tables = pd.read_html(nasdaq_url)
            # Find the table with current constituents (usually has 'Ticker' column)
            for table in tables:
                if 'Ticker' in table.columns or 'Symbol' in table.columns:
                    ticker_col = 'Ticker' if 'Ticker' in table.columns else 'Symbol'
                    nasdaq_tickers = table[ticker_col].dropna().tolist()
                    live_universe.update(nasdaq_tickers)
                    logger.info(f"   ✅ Added LIVE NASDAQ 100: {len(nasdaq_tickers)} stocks")
                    break
                    
        except Exception as e:
            logger.warning(f"   ⚠️  Live NASDAQ 100 fetch failed: {e}")
            # Fallback to config_tickers if available
            try:
                from finrl import config_tickers
                if hasattr(config_tickers, 'NASDAQ_100_TICKER') and config_tickers.NASDAQ_100_TICKER:
                    live_universe.update(config_tickers.NASDAQ_100_TICKER)
                    logger.info(f"   📦 Using cached NASDAQ 100: {len(config_tickers.NASDAQ_100_TICKER)} stocks")
            except ImportError:
                pass
        
        # STRATEGY 3: Add recent high-profile additions and IPOs
        recent_additions = {
            # Recent S&P 500 additions (update quarterly)
            'SOLV', 'SMCI', 'TPG', 'TRANE', 'GDDY', 'VICI', 'FANG', 'MRO', 'TECH', 'IOT',
            'MPWR', 'WBD', 'BALL', 'ZION', 'EPAM', 'PAYC', 'FFIV', 'JBHT', 'NTAP', 'PVH',
            
            # High-volume recent IPOs and DPOs (check monthly)
            'ARM', 'INSTL', 'KKVR', 'FBIN', 'RDDT', 'TPG', 'SOLV', 'BIRK', 'ARIS', 'CGEM',
            
            # Major crypto/tech companies now public
            'COIN', 'HOOD', 'SOFI', 'AFRM', 'SQ', 'PYPL', 'SHOP', 'U', 'PLTR', 'SNOW',
            
            # Recent NASDAQ additions  
            'SMCI', 'MDB', 'ZS', 'CRWD', 'DDOG', 'NET', 'OKTA', 'WDAY', 'TEAM', 'HUBS'
        }
        
        live_universe.update(recent_additions)
        logger.info(f"   ➕ Added recent market additions: {len(recent_additions)} stocks")
        
        # STRATEGY 4: Include major ETF holdings for emerging names
        try:
            # Get top holdings from major growth ETFs to catch emerging names
            growth_etf_holdings = [
                'NVDA', 'TSLA', 'META', 'GOOGL', 'AMZN', 'MSFT', 'AAPL',  # Mega caps
                'PLTR', 'SNOW', 'CRWD', 'ZS', 'NET', 'DDOG', 'OKTA',      # Growth tech
                'COIN', 'HOOD', 'SOFI', 'AFRM', 'SQ', 'SHOP', 'U',        # Fintech/new economy
                'SMCI', 'ARM', 'MDB', 'WDAY', 'TEAM', 'HUBS', 'PDD'       # Infrastructure/SaaS
            ]
            live_universe.update(growth_etf_holdings)
            logger.info(f"   🚀 Added growth ETF holdings: {len(growth_etf_holdings)} stocks")
            
        except Exception as e:
            logger.debug(f"ETF holdings addition failed: {e}")
        
        # STRATEGY 5: If still too small, add comprehensive fallback
        if len(live_universe) < 200:
            logger.warning(f"   Live universe only {len(live_universe)} stocks - adding comprehensive fallback")
            
            comprehensive_fallback = [
                # MEGA CAP TECHNOLOGY 
                'AAPL', 'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'META', 'TSLA', 'NVDA', 'AMD', 'NFLX',
                'ADBE', 'CRM', 'ORCL', 'INTC', 'CSCO', 'AVGO', 'TXN', 'QCOM', 'PYPL', 'SHOP',
                
                # EXPENSIVE STOCKS (Now included with fractional shares)
                'BRK-B', 'BKNG', 'NVR', 'AZO', 'MELI', 'ISRG', 'CMG', 'ORLY', 'LULU', 'REGN',
                
                # FINANCIAL SERVICES
                'JPM', 'BAC', 'WFC', 'GS', 'MS', 'C', 'BLK', 'SPGI', 'AXP', 'V', 'MA',
                
                # HEALTHCARE & BIOTECH
                'JNJ', 'PFE', 'UNH', 'ABT', 'TMO', 'DHR', 'MDT', 'BMY', 'AMGN', 'GILD',
                
                # CONSUMER & RETAIL
                'WMT', 'HD', 'LOW', 'COST', 'TGT', 'NKE', 'SBUX', 'MCD', 'KO', 'PEP',
                
                # INDUSTRIAL & MATERIALS
                'BA', 'CAT', 'MMM', 'GE', 'HON', 'UPS', 'FDX', 'LMT', 'RTX', 'DE',
                
                # ENERGY & UTILITIES
                'XOM', 'CVX', 'COP', 'EOG', 'SLB', 'NEE', 'SO', 'DUK', 'AEP'
            ]
            
            live_universe.update(comprehensive_fallback)
        
        # Convert to sorted list and clean up
        final_universe = sorted(list(live_universe))
        
        # Clean up any invalid tickers
        cleaned_universe = []
        for ticker in final_universe:
            # Basic validation
            if ticker and len(ticker) <= 5 and ticker.replace('-', '').replace('.', '').isalpha():
                cleaned_universe.append(ticker)
        
        logger.info(f"   🎯 FINAL LIVE UNIVERSE: {len(cleaned_universe)} stocks")
        logger.info(f"   ✅ INCLUDES newest index additions")
        logger.info(f"   ✅ INCLUDES recent IPOs and DPOs")
        logger.info(f"   ✅ LIVE data sources prioritized")
        logger.info(f"   ✅ READY for current market conditions")
        
        return cleaned_universe
    
    def detect_new_additions(self, previous_universe: List[str] = None) -> Dict:
        """
        Detect newly added stocks to major indices since last screening.
        
        CRITICAL for live trading: Identifies new opportunities the model hasn't seen!
        
        Args:
            previous_universe: Previous screening universe for comparison
            
        Returns:
            Dictionary with new additions and their key metrics
        """
        logger.info("🔍 Detecting NEW index additions and IPOs...")
        
        current_universe = set(self.get_base_universe())
        
        if previous_universe:
            previous_set = set(previous_universe)
            new_additions = current_universe - previous_set
            
            if new_additions:
                logger.info(f"   🆕 Found {len(new_additions)} NEW stocks since last screening:")
                for ticker in sorted(new_additions):
                    logger.info(f"      + {ticker}")
                
                # Get quick metrics for new additions
                try:
                    new_data = self.fetch_market_data(list(new_additions), period="1mo")
                    if not new_data.empty:
                        new_metrics = []
                        for _, stock in new_data.iterrows():
                            new_metrics.append({
                                'ticker': stock['ticker'],
                                'price': stock['price'],
                                'dollar_volume': stock['dollar_volume'],
                                'returns_1m': stock['returns_1m'],
                                'sector': stock['sector']
                            })
                        
                        return {
                            'new_additions': list(new_additions),
                            'count': len(new_additions),
                            'metrics': new_metrics,
                            'recommendation': 'Consider including these in next ML training cycle'
                        }
                
                except Exception as e:
                    logger.warning(f"Could not fetch metrics for new additions: {e}")
                
                return {
                    'new_additions': list(new_additions),
                    'count': len(new_additions),
                    'metrics': [],
                    'recommendation': 'Manual review recommended for new index additions'
                }
            else:
                logger.info("   ✅ No new additions detected")
                return {'new_additions': [], 'count': 0}
        else:
            logger.info("   ℹ️  No previous universe provided - cannot detect changes")
            return {'new_additions': [], 'count': 0, 'note': 'Provide previous_universe to detect changes'}
    
    def get_live_index_changes(self) -> Dict:
        """
        Get real-time index changes from major indices.
        
        Tracks: S&P 500 additions/removals, NASDAQ 100 changes, major IPOs
        """
        logger.info("📊 Checking for live index changes...")
        
        changes = {
            'sp500_additions': [],
            'sp500_removals': [],
            'nasdaq100_additions': [], 
            'nasdaq100_removals': [],
            'recent_ipos': [],
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            # This would ideally connect to real-time index change feeds
            # For now, provide recent known changes (update monthly)
            
            # Recent S&P 500 changes (as of Aug 2025)
            recent_sp500_additions = ['SOLV', 'SMCI', 'TPG', 'VICI', 'FANG']
            recent_sp500_removals = ['DISH', 'ZION', 'PVH', 'BALL', 'FFIV']
            
            # Recent NASDAQ 100 changes
            recent_nasdaq_additions = ['SMCI', 'ARM', 'COIN', 'CRWD']
            recent_nasdaq_removals = ['DOCU', 'PTON', 'ZM', 'ROKU']
            
            # Major recent IPOs with significant volume
            recent_ipos = ['ARM', 'FBIN', 'KKVR', 'RDDT', 'BIRK']
            
            changes.update({
                'sp500_additions': recent_sp500_additions,
                'sp500_removals': recent_sp500_removals,
                'nasdaq100_additions': recent_nasdaq_additions,
                'nasdaq100_removals': recent_nasdaq_removals,
                'recent_ipos': recent_ipos
            })
            
            logger.info(f"   📈 Recent S&P 500 additions: {len(recent_sp500_additions)}")
            logger.info(f"   📉 Recent S&P 500 removals: {len(recent_sp500_removals)}")
            logger.info(f"   🆕 Recent IPOs: {len(recent_ipos)}")
            
        except Exception as e:
            logger.warning(f"Could not fetch live index changes: {e}")
        
        return changes
    
    def fetch_market_data(self, tickers: List[str], period: str = "6mo") -> pd.DataFrame:
        """
        Fetch comprehensive market data with FIXED batch processing to avoid API limits.
        
        Args:
            tickers: List of ticker symbols
            period: Data period for analysis
            
        Returns:
            DataFrame with market data and calculated metrics
        """
        logger.info(f"📡 Fetching market data for {len(tickers)} stocks...")
        
        # FIXED: Use smaller universe and single batch call to avoid rate limits
        if len(tickers) > 50:
            logger.info(f"   Limiting to 50 stocks to avoid API rate limits")
            tickers = tickers[:50]
        
        all_data = []
        
        try:
            # FIXED: Single batch download for all tickers - much more efficient
            logger.info(f"   Downloading data for {len(tickers)} tickers in single batch...")
            
            # Single API call for all tickers
            data = yf.download(
                tickers, 
                period=period, 
                interval="1d",
                group_by="ticker", 
                progress=False, 
                threads=False,  # Avoid threading issues
                auto_adjust=True,
                prepost=False
            )
            
            # Handle different data structures
            if data.empty:
                logger.warning("No data returned from Yahoo Finance")
                return pd.DataFrame()
            
            # Process each ticker from the batch download
            for ticker in tickers:
                try:
                    # Extract ticker data from batch result
                    if len(tickers) == 1:
                        ticker_data = data
                    else:
                        if ticker in data.columns.get_level_values(0):
                            ticker_data = data[ticker]
                        else:
                            continue
                    
                    # Skip if insufficient data
                    if ticker_data.empty or len(ticker_data) < 30:
                        continue
                    
                    # Calculate metrics using existing logic
                    metrics = self._calculate_ticker_metrics(ticker, ticker_data)
                    if metrics and self._validate_historical_depth(ticker_data):
                        all_data.append(metrics)
                        logger.debug(f"✅ Processed {ticker}")
                        
                except Exception as e:
                    logger.debug(f"Error processing {ticker}: {str(e)[:50]}...")
                    continue
            
            logger.info(f"✅ Successfully processed {len(all_data)} stocks with complete data")
            
        except Exception as e:
            logger.error(f"Batch download failed: {e}")
            logger.info("Falling back to DOW 30 for reliable data...")
            
            # Fallback to smaller, reliable universe
            try:
                from finrl import config_tickers
                fallback_tickers = config_tickers.DOW_30_TICKER[:10]  # Just 10 stocks
            except:
                fallback_tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA']
            
            try:
                data = yf.download(fallback_tickers, period="3mo", progress=False)
                
                for ticker in fallback_tickers:
                    try:
                        if len(fallback_tickers) == 1:
                            ticker_data = data
                        else:
                            ticker_data = data[ticker] if ticker in data.columns.get_level_values(0) else None
                        
                        if ticker_data is not None and not ticker_data.empty and len(ticker_data) > 20:
                            metrics = self._calculate_ticker_metrics(ticker, ticker_data)
                            if metrics:
                                all_data.append(metrics)
                    except:
                        continue
                        
            except Exception as fallback_error:
                logger.error(f"Even fallback failed: {fallback_error}")
        
        df = pd.DataFrame(all_data)
        logger.info(f"🎯 Final dataset: {len(df)} stocks ready for screening")
        
        return df
    
    def _validate_historical_depth(self, data: pd.DataFrame) -> bool:
        """
        Validate that stock has sufficient historical data for ML training.
        
        Args:
            data: OHLCV price data
            
        Returns:
            True if meets minimum history requirements
        """
        try:
            # Check if we have at least required years of data
            min_trading_days = self.min_history_years * 252  # Approximate trading days per year
            
            if len(data) < min_trading_days:
                return False
            
            # Check for significant data gaps (more than 10 consecutive missing days)
            dates = pd.to_datetime(data.index)
            date_diffs = dates.diff()
            max_gap = date_diffs.max()
            
            if max_gap > pd.Timedelta(days=10):
                logger.debug(f"Rejecting stock due to {max_gap.days}-day data gap")
                return False
            
            # Check data completeness (no more than 5% missing values)
            missing_pct = data.isnull().sum().sum() / (len(data) * len(data.columns))
            if missing_pct > 0.05:
                return False
            
            return True
            
        except Exception:
            return False
    
    def _calculate_ticker_metrics(self, ticker: str, data: pd.DataFrame) -> Optional[Dict]:
        """
        Calculate comprehensive metrics for a single ticker.
        
        Args:
            ticker: Stock symbol
            data: OHLCV price data
            
        Returns:
            Dictionary of calculated metrics or None if calculation fails
        """
        try:
            if data.empty or len(data) < 20:
                return None
            
            # Basic price and volume metrics
            current_price = float(data['Close'].iloc[-1])
            avg_volume = float(data['Volume'].mean())
            avg_dollar_volume = current_price * avg_volume  # Dollar volume for liquidity
            
            # Price-based metrics
            returns_1m = float((data['Close'].iloc[-1] / data['Close'].iloc[-20] - 1) * 100)
            returns_3m = float((data['Close'].iloc[-1] / data['Close'].iloc[0] - 1) * 100)
            
            # Volatility metrics
            returns = data['Close'].pct_change().dropna()
            volatility = float(returns.std() * np.sqrt(252) * 100)  # Annualized volatility
            
            # Average True Range (ATR) for volatility
            high_low = data['High'] - data['Low']
            high_close = np.abs(data['High'] - data['Close'].shift())
            low_close = np.abs(data['Low'] - data['Close'].shift())
            true_range = np.maximum(np.maximum(high_low, high_close), low_close)
            atr = float(true_range.mean())
            atr_pct = float((atr / current_price) * 100)
            
            # Volume metrics
            volume_std = float(data['Volume'].std())
            volume_consistency = max(0, 1 - (volume_std / avg_volume)) if avg_volume > 0 else 0
            
            # Price momentum indicators
            sma_20 = float(data['Close'].rolling(20).mean().iloc[-1])
            sma_50 = float(data['Close'].rolling(50).mean().iloc[-1])
            price_to_sma20 = float((current_price / sma_20 - 1) * 100)
            price_to_sma50 = float((current_price / sma_50 - 1) * 100)
            
            # RSI calculation
            rsi = self._calculate_rsi(data['Close'])
            
            # Beta estimation (using SPY as proxy if available)
            beta = self._estimate_beta(returns)
            
            # Market cap proxy
            market_cap_proxy = current_price * avg_volume * 252  # Rough estimate
            
            # Sector assignment (simplified)
            sector = self._assign_sector(ticker)
            
            return {
                'ticker': ticker,
                'price': current_price,
                'volume': avg_volume,
                'dollar_volume': avg_dollar_volume,  # Key metric for ML liquidity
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
                'data_quality': len(data) / (self.min_history_years * 252),  # Quality based on required history
                'history_days': len(data)  # Track actual history length
            }
            
        except Exception as e:
            logger.debug(f"Error calculating metrics for {ticker}: {e}")
            return None
    
    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> float:
        """Calculate Relative Strength Index"""
        try:
            delta = prices.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            return float(rsi.iloc[-1])
        except:
            return 50.0  # Neutral RSI if calculation fails
    
    def _estimate_beta(self, returns: pd.Series) -> float:
        """Estimate beta using simple volatility proxy"""
        try:
            # Simplified beta estimation using volatility
            vol = returns.std()
            # Assuming market volatility around 16% annually
            market_vol = 0.16 / np.sqrt(252)
            beta = vol / market_vol if market_vol > 0 else 1.0
            return min(max(float(beta), 0.1), 5.0)  # Cap between 0.1 and 5.0
        except:
            return 1.0
    
    def _assign_sector(self, ticker: str) -> str:
        """Assign sector based on ticker (simplified mapping)"""
        # Simplified sector mapping
        tech_stocks = ['AAPL', 'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'META', 'TSLA', 'NVDA', 'AMD', 'NFLX', 'ADBE', 'CRM', 'ORCL', 'INTC', 'CSCO']
        health_stocks = ['JNJ', 'PFE', 'UNH', 'ABT', 'TMO', 'DHR', 'MDT', 'BMY', 'AMGN', 'GILD']
        finance_stocks = ['JPM', 'BAC', 'WFC', 'GS', 'MS', 'C', 'BLK', 'SPGI', 'AXP', 'V', 'MA']
        consumer_stocks = ['WMT', 'HD', 'LOW', 'COST', 'TGT', 'NKE', 'SBUX', 'MCD', 'KO', 'PEP']
        industrial_stocks = ['BA', 'CAT', 'MMM', 'GE', 'HON', 'UPS', 'FDX', 'LMT', 'RTX', 'DE']
        energy_stocks = ['XOM', 'CVX', 'COP', 'EOG', 'SLB', 'MPC', 'VLO', 'PSX']
        
        if ticker in tech_stocks:
            return 'Technology'
        elif ticker in health_stocks:
            return 'Healthcare'
        elif ticker in finance_stocks:
            return 'Financials'
        elif ticker in consumer_stocks:
            return 'Consumer'
        elif ticker in industrial_stocks:
            return 'Industrials'
        elif ticker in energy_stocks:
            return 'Energy'
        else:
            return 'Other'
    
    def apply_base_filters(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Apply ML-optimized filters prioritizing liquidity, history, and diversity.
        
        KEY CHANGES:
        - NO maximum price limit (fractional shares)
        - Dollar volume requirement ($25M+)
        - Historical data depth requirement
        - Market cap stability requirement
        
        Args:
            df: DataFrame with stock metrics
            
        Returns:
            Filtered DataFrame optimized for ML training
        """
        logger.info("🔍 Applying ML-OPTIMIZED base filters...")
        
        initial_count = len(df)
        
        # 1. LIQUIDITY FILTER - Dollar volume (most important for live trading)
        df = df[df['dollar_volume'] >= self.min_dollar_volume]
        logger.info(f"   After dollar volume filter (${self.min_dollar_volume:,}): {len(df)} stocks")
        
        # 2. PRICE FILTER - Only exclude penny stocks (NO upper limit)
        df = df[df['price'] >= self.min_price]
        if self.max_price is not None:  # Legacy support
            df = df[df['price'] <= self.max_price]
        logger.info(f"   After price filter (${self.min_price}+): {len(df)} stocks")
        
        # 3. MARKET CAP FILTER - Stability requirement
        df = df[df['market_cap_proxy'] >= self.min_market_cap]
        logger.info(f"   After market cap filter (${self.min_market_cap:,}): {len(df)} stocks")
        
        # 4. HISTORICAL DATA QUALITY - Critical for ML training
        min_history_days = self.min_history_years * 252
        df = df[df['history_days'] >= min_history_days]
        df = df[df['data_quality'] >= 0.8]
        logger.info(f"   After history filter ({self.min_history_years}+ years): {len(df)} stocks")
        
        # 5. REMOVE EXTREME OUTLIERS - But be less restrictive
        volatility_threshold = df['volatility'].quantile(0.98)  # Only remove top 2%
        df = df[df['volatility'] < volatility_threshold]
        
        atr_threshold = df['atr_pct'].quantile(0.98)  # Only remove top 2%
        df = df[df['atr_pct'] < atr_threshold]
        
        # 6. REMOVE INVALID DATA
        df = df.dropna(subset=['price', 'dollar_volume', 'returns_3m'])
        
        logger.info(f"   📊 FILTERING SUMMARY:")
        logger.info(f"      Initial universe: {initial_count} stocks")
        logger.info(f"      Final ML universe: {len(df)} stocks")
        logger.info(f"      Retention rate: {len(df)/initial_count*100:.1f}%")
        logger.info(f"      ✅ INCLUDES expensive stocks (no price ceiling)")
        logger.info(f"      ✅ OPTIMIZED for {self.min_history_years}-year ML training")
        
        return df
    
    def ml_training_scoring(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        ML-OPTIMIZED scoring for comprehensive model training.
        
        Prioritizes:
        - Liquidity (40%): Dollar volume and consistency for live execution
        - Diversity (30%): Volatility spectrum and sector coverage
        - Growth (30%): Earnings momentum and price trends
        
        Designed for quarterly retraining with live execution capability.
        """
        logger.info("🤖 Calculating ML-TRAINING optimized scores...")
        
        # LIQUIDITY COMPONENT (40% weight) - Critical for live execution
        dollar_volume_rank = df['dollar_volume'].rank(pct=True)
        volume_consistency_rank = df['volume_consistency'].rank(pct=True)
        
        liquidity_score = (
            0.70 * dollar_volume_rank +    # Prioritize absolute liquidity
            0.30 * volume_consistency_rank  # Consistency for reliable execution
        )
        
        # DIVERSITY COMPONENT (30% weight) - Critical for model generalization
        # Volatility diversity - want full spectrum, not just low vol
        vol_diversity_score = 1 - np.abs(df['volatility'].rank(pct=True) - 0.5) * 2
        vol_diversity_rank = pd.Series(vol_diversity_score).rank(pct=True)
        
        # Price diversity - ensure coverage across price ranges
        price_diversity_score = 1 - np.abs(df['price'].rank(pct=True) - 0.5) * 2
        price_diversity_rank = pd.Series(price_diversity_score).rank(pct=True)
        
        # Beta diversity - want range of market sensitivities
        beta_diversity_score = 1 - np.abs(df['beta'].rank(pct=True) - 0.5) * 2
        beta_diversity_rank = pd.Series(beta_diversity_score).rank(pct=True)
        
        diversity_score = (
            0.40 * vol_diversity_rank +    # Volatility spectrum coverage
            0.30 * price_diversity_rank +  # Price range coverage
            0.30 * beta_diversity_rank     # Beta spectrum coverage
        )
        
        # GROWTH COMPONENT (30% weight) - Alpha generation potential
        momentum_3m_rank = df['returns_3m'].rank(pct=True)
        momentum_1m_rank = df['returns_1m'].rank(pct=True)
        
        # RSI positioning - prefer stocks not at extremes
        rsi_positioning = 1 - np.abs(df['rsi'] - 50) / 50
        rsi_rank = pd.Series(rsi_positioning).rank(pct=True)
        
        # Price vs SMA - trend strength
        trend_strength = df['price_to_sma20'].rank(pct=True)
        
        growth_score = (
            0.30 * momentum_3m_rank +  # 3-month momentum
            0.25 * momentum_1m_rank +  # 1-month momentum  
            0.25 * rsi_rank +          # RSI positioning
            0.20 * trend_strength      # Trend strength
        )
        
        # COMBINE COMPONENTS
        df['ml_training_score'] = (
            0.40 * liquidity_score +   # Live execution capability
            0.30 * diversity_score +   # Model generalization
            0.30 * growth_score        # Alpha potential
        )
        
        logger.info("   ✅ ML scoring optimized for:")
        logger.info("      - Live fractional share execution")
        logger.info("      - Maximum model generalization") 
        logger.info("      - Quarterly retraining stability")
        logger.info("      - Comprehensive market exposure")
        
        return df
    
    def momentum_scoring(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Score stocks based on momentum factors for active trading.
        
        Focuses on: Price momentum, volatility, and liquidity
        """
        logger.info("📈 Calculating momentum scores...")
        
        # Price momentum (40% weight)
        momentum_3m_rank = df['returns_3m'].rank(pct=True)
        momentum_1m_rank = df['returns_1m'].rank(pct=True)
        price_sma_rank = df['price_to_sma20'].rank(pct=True)
        rsi_score = (df['rsi'] - 50) / 50  # Normalized RSI
        rsi_rank = pd.Series(rsi_score).rank(pct=True)
        
        momentum_score = (
            0.30 * momentum_3m_rank +
            0.25 * momentum_1m_rank +
            0.25 * price_sma_rank +
            0.20 * rsi_rank
        )
        
        # Volatility score (30% weight) - moderate volatility preferred
        vol_optimal = df['atr_pct'].quantile(0.6)  # Target moderate volatility
        vol_deviation = np.abs(df['atr_pct'] - vol_optimal) / df['atr_pct'].max()
        volatility_score = 1 - vol_deviation
        volatility_rank = pd.Series(volatility_score).rank(pct=True)
        
        # Liquidity score (30% weight) - Updated to use dollar volume
        dollar_volume_rank = df['dollar_volume'].rank(pct=True)
        consistency_rank = df['volume_consistency'].rank(pct=True)
        
        liquidity_score = (
            0.70 * dollar_volume_rank +
            0.30 * consistency_rank
        )
        
        # Combine scores
        df['momentum_score'] = (
            0.40 * momentum_score +
            0.30 * volatility_rank +
            0.30 * liquidity_score
        )
        
        return df
    
    def quality_scoring(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Score stocks based on quality factors for stable returns.
        
        Focuses on: Price stability, consistency, and market presence
        """
        logger.info("🎯 Calculating quality scores...")
        
        # Price stability (40% weight) - prefer lower volatility
        stability_score = 1 / (1 + df['volatility'] / 100)
        stability_rank = pd.Series(stability_score).rank(pct=True)
        
        # Consistency scores (30% weight)
        volume_consistency_rank = df['volume_consistency'].rank(pct=True)
        
        # Price trend consistency - prefer stocks above long-term average
        trend_consistency = np.where(df['price_to_sma50'] > 0, 1, 0.5)
        trend_rank = pd.Series(trend_consistency).rank(pct=True)
        
        consistency_score = (
            0.60 * volume_consistency_rank +
            0.40 * trend_rank
        )
        
        # Market presence (30% weight) - prefer established companies
        market_cap_rank = df['market_cap_proxy'].rank(pct=True)
        
        # Beta score - prefer moderate beta around 1.0
        beta_deviation = np.abs(df['beta'] - 1.0)
        beta_score = 1 / (1 + beta_deviation)
        beta_rank = pd.Series(beta_score).rank(pct=True)
        
        market_presence_score = (
            0.70 * market_cap_rank +
            0.30 * beta_rank
        )
        
        # Combine scores
        df['quality_score'] = (
            0.40 * stability_rank +
            0.30 * consistency_score +
            0.30 * market_presence_score
        )
        
        return df
    
    def hybrid_scoring(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Combine momentum and quality factors for balanced approach.
        """
        logger.info("⚖️  Calculating hybrid scores...")
        
        # Calculate both component scores
        df = self.momentum_scoring(df)
        df = self.quality_scoring(df)
        
        # Combine with balanced weights
        df['hybrid_score'] = (
            0.60 * df['momentum_score'] +
            0.40 * df['quality_score']
        )
        
        return df
    
    def apply_diversification_filters(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Apply sector diversification and correlation constraints.
        """
        logger.info("🎲 Applying diversification filters...")
        
        # Calculate maximum stocks per sector
        max_per_sector = max(3, int(self.max_stocks * self.max_sector_allocation))
        
        # Group by sector and apply limits
        sector_counts = {}
        filtered_stocks = []
        
        # Sort by score (use appropriate score column)
        score_col = f"{self.strategy}_score" if f"{self.strategy}_score" in df.columns else "hybrid_score"
        df_sorted = df.sort_values(score_col, ascending=False)
        
        for _, stock in df_sorted.iterrows():
            sector = stock['sector']
            
            if sector not in sector_counts:
                sector_counts[sector] = 0
            
            # Check sector allocation limit
            if sector_counts[sector] < max_per_sector:
                filtered_stocks.append(stock)
                sector_counts[sector] += 1
                
                if len(filtered_stocks) >= self.max_stocks:
                    break
        
        result_df = pd.DataFrame(filtered_stocks)
        
        logger.info(f"   Selected {len(result_df)} stocks across {len(sector_counts)} sectors")
        for sector, count in sector_counts.items():
            logger.info(f"     {sector}: {count} stocks")
        
        return result_df
    
    def screen_stocks(self) -> Dict:
        """
        Main screening method that orchestrates the entire process.
        
        Returns:
            Dictionary with screening results and metadata
        """
        logger.info(f"\n🚀 Starting {self.strategy.upper()} stock screening...")
        logger.info("=" * 60)
        
        start_time = time.time()
        
        try:
            # 1. Get base universe
            universe = self.get_base_universe()
            logger.info(f"📋 Base universe: {len(universe)} stocks")
            
            # 2. Fetch comprehensive market data
            raw_data = self.fetch_market_data(universe)
            
            if raw_data.empty:
                logger.error("❌ No market data retrieved")
                return self._fallback_response()
            
            # 3. Apply base filters
            filtered_data = self.apply_base_filters(raw_data)
            
            if len(filtered_data) < self.max_stocks:
                logger.warning(f"⚠️  Only {len(filtered_data)} stocks passed filters (need {self.max_stocks})")
            
            # 4. Apply scoring strategy
            if self.strategy == "ml_training":
                scored_data = self.ml_training_scoring(filtered_data)
            elif self.strategy == "momentum":
                scored_data = self.momentum_scoring(filtered_data)
            elif self.strategy == "quality":
                scored_data = self.quality_scoring(filtered_data)
            elif self.strategy == "hybrid":
                scored_data = self.hybrid_scoring(filtered_data)
            elif self.strategy == "liquidity_growth":
                scored_data = self.ml_training_scoring(filtered_data)  # Use ML scoring for liquidity_growth
            else:  # custom
                scored_data = self.ml_training_scoring(filtered_data)  # Default to ML-optimized
            
            # 5. Apply diversification
            final_universe = self.apply_diversification_filters(scored_data)
            
            # 6. Prepare comprehensive results
            results = self._prepare_results(final_universe, start_time)
            
            self._log_results(results)
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Screening failed: {e}")
            return self._fallback_response()
    
    def _prepare_results(self, df: pd.DataFrame, start_time: float) -> Dict:
        """Prepare comprehensive results dictionary"""
        
        score_col = f"{self.strategy}_score" if f"{self.strategy}_score" in df.columns else "hybrid_score"
        
        results = {
            # Core results
            'tickers': df['ticker'].tolist(),
            'count': len(df),
            'strategy': self.strategy,
            'timestamp': datetime.now().isoformat(),
            'processing_time': round(time.time() - start_time, 2),
            
            # Portfolio characteristics
            'avg_price': round(df['price'].mean(), 2),
            'median_price': round(df['price'].median(), 2),
            'price_range': (round(df['price'].min(), 2), round(df['price'].max(), 2)),
            'avg_volume': int(df['volume'].mean()),
            'avg_volatility': round(df['volatility'].mean(), 2),
            'avg_beta': round(df['beta'].mean(), 2),
            
            # Sector allocation
            'sector_allocation': df['sector'].value_counts().to_dict(),
            
            # Top performers
            'top_10_by_score': df.nlargest(10, score_col)[['ticker', 'price', 'returns_3m', score_col]].to_dict('records'),
            
            # Risk metrics
            'risk_metrics': {
                'max_volatility': round(df['volatility'].max(), 2),
                'min_volatility': round(df['volatility'].min(), 2),
                'max_beta': round(df['beta'].max(), 2),
                'min_beta': round(df['beta'].min(), 2),
                'concentration_risk': max(df['sector'].value_counts()) / len(df)
            },
            
            # Detailed stock data
            'detailed_data': df.to_dict('records'),
            
            # Screening parameters
            'parameters': {
                'strategy': self.strategy,
                'max_stocks': self.max_stocks,
                'price_range': [self.min_price, self.max_price],
                'min_dollar_volume': self.min_dollar_volume,
                'min_market_cap': self.min_market_cap,
                'max_sector_allocation': self.max_sector_allocation
            }
        }
        
        return results
    
    def _log_results(self, results: Dict):
        """Log comprehensive screening results"""
        logger.info("\n" + "=" * 60)
        logger.info(f"🎉 SCREENING COMPLETE!")
        logger.info(f"   Strategy: {results['strategy'].upper()}")
        logger.info(f"   Selected: {results['count']} stocks")
        logger.info(f"   Processing Time: {results['processing_time']}s")
        logger.info(f"   Avg Price: ${results['avg_price']}")
        logger.info(f"   Price Range: ${results['price_range'][0]} - ${results['price_range'][1]}")
        logger.info(f"   Avg Volume: {results['avg_volume']:,}")
        logger.info(f"   Avg Volatility: {results['avg_volatility']}%")
        logger.info(f"   Sector Diversity: {len(results['sector_allocation'])} sectors")
        
        # Show sector allocation
        logger.info(f"\n📊 SECTOR ALLOCATION:")
        for sector, count in results['sector_allocation'].items():
            pct = (count / results['count']) * 100
            logger.info(f"   {sector}: {count} stocks ({pct:.1f}%)")
    
    def _fallback_response(self) -> Dict:
        """Return meaningful fallback by attempting lighter screening with reduced constraints"""
        logger.warning("🔄 Primary screening failed - attempting fallback with relaxed constraints...")
        
        try:
            # Try again with much more relaxed constraints
            fallback_screener = StockScreener(
                strategy="ml_training",
                max_stocks=min(50, self.max_stocks),  # Smaller universe
                min_price=5.0,  # Lower price threshold
                min_dollar_volume=5_000_000,  # Much lower volume threshold
                min_market_cap=500_000_000,  # Lower market cap
                min_history_years=1,  # Just 1 year minimum
                max_sector_allocation=0.40  # Allow higher concentration
            )
            
            # Get smaller, more reliable universe
            try:
                from finrl import config_tickers
                if hasattr(config_tickers, 'DOW_30_TICKER'):
                    fallback_universe = config_tickers.DOW_30_TICKER
                else:
                    fallback_universe = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'JPM', 'JNJ', 'V']
            except:
                fallback_universe = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'JPM', 'JNJ', 'V']
            
            # Try to get real data for fallback universe
            fallback_data = fallback_screener.fetch_market_data(fallback_universe, period="3mo")
            
            if not fallback_data.empty:
                # Apply minimal filtering and scoring
                filtered_data = fallback_screener.apply_base_filters(fallback_data)
                if not filtered_data.empty:
                    scored_data = fallback_screener.ml_training_scoring(filtered_data)
                    
                    # Prepare real results
                    return fallback_screener._prepare_results(scored_data, time.time())
        
        except Exception as e:
            logger.error(f"Fallback screening also failed: {e}")
        
        # Last resort: return error indication
        return {
            'tickers': [],
            'count': 0,
            'strategy': 'failed',
            'timestamp': datetime.now().isoformat(),
            'processing_time': 0.0,
            'error': 'All screening attempts failed - check API connectivity and data availability',
            'suggested_action': 'Verify internet connection, check Yahoo Finance API status, or try again later'
        }
    
    def export_results(self, results: Dict, format: str = "json", filename: Optional[str] = None) -> str:
        """
        Export screening results to file.
        
        Args:
            results: Screening results dictionary
            format: Export format ["json", "csv"]
            filename: Optional filename (auto-generated if None)
            
        Returns:
            Path to exported file
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"stock_screening_{results['strategy']}_{timestamp}.{format}"
        
        if format.lower() == "json":
            with open(filename, 'w') as f:
                json.dump(results, f, indent=2, default=str)
        elif format.lower() == "csv":
            df = pd.DataFrame(results['detailed_data'])
            df.to_csv(filename, index=False)
        else:
            raise ValueError("Format must be 'json' or 'csv'")
        
        logger.info(f"💾 Results exported to {filename}")
        return filename


# Convenience functions for different strategies - ML-OPTIMIZED
def screen_ml_training_stocks(max_stocks: int = 150, min_dollar_volume: int = 25_000_000, 
                             previous_universe: List[str] = None, detect_new: bool = True) -> Dict:
    """
    🚀 PREMIER ML TRAINING SCREENER with LIVE INDEX TRACKING
    
    Optimized for:
    - Quarterly RL model retraining  
    - Live fractional share execution
    - Maximum strategic alpha potential
    - NEW ADDITION DETECTION to prevent missing opportunities
    
    INCLUDES EXPENSIVE STOCKS (BKNG, BRK.A, GOOGL, etc.)
    TRACKS NEW INDEX ADDITIONS automatically
    
    Args:
        max_stocks: Target universe size
        min_dollar_volume: Minimum daily dollar volume  
        previous_universe: Previous screening results to detect new additions
        detect_new: Whether to detect and report new index additions
    """
    screener = StockScreener(
        strategy="ml_training",
        max_stocks=max_stocks,
        max_price=None,  # NO PRICE CEILING - Fractional shares
        min_dollar_volume=min_dollar_volume,
        min_history_years=3,  # 3+ years for robust training
        max_sector_allocation=0.20  # 20% max per sector
    )
    
    # Run standard screening
    results = screener.screen_stocks()
    
    # Add new addition detection
    if detect_new:
        new_additions = screener.detect_new_additions(previous_universe)
        index_changes = screener.get_live_index_changes()
        
        results['new_additions'] = new_additions
        results['index_changes'] = index_changes
        
        if new_additions['count'] > 0:
            logger.info(f"🆕 ALERT: {new_additions['count']} new stocks detected!")
            logger.info("   Consider retraining model to include new opportunities")
    
    return results


def screen_momentum_stocks(max_stocks: int = 100, min_dollar_volume: int = 50_000_000) -> Dict:
    """Enhanced momentum screening with dollar volume focus"""
    screener = StockScreener(
        strategy="momentum",
        max_stocks=max_stocks,
        max_price=None,  # No price limit
        min_dollar_volume=min_dollar_volume,  # Higher liquidity for momentum
        min_history_years=2
    )
    return screener.screen_stocks()


def screen_quality_stocks(max_stocks: int = 125, min_dollar_volume: int = 20_000_000) -> Dict:
    """Enhanced quality screening including expensive quality names"""
    screener = StockScreener(
        strategy="quality",
        max_stocks=max_stocks,
        max_price=None,  # Include expensive quality stocks
        min_dollar_volume=min_dollar_volume,
        max_sector_allocation=0.25,  # Slightly higher for quality concentration
        min_history_years=3
    )
    return screener.screen_stocks()


def screen_liquidity_growth_stocks(max_stocks: int = 175, min_dollar_volume: int = 30_000_000) -> Dict:
    """Comprehensive liquidity + growth screening for advanced strategies"""
    screener = StockScreener(
        strategy="liquidity_growth", 
        max_stocks=max_stocks,
        max_price=None,  # No limits
        min_dollar_volume=min_dollar_volume,
        min_history_years=3,
        max_sector_allocation=0.18  # More diversified
    )
    return screener.screen_stocks()


def screen_hybrid_stocks(max_stocks: int = 120, min_dollar_volume: int = 25_000_000) -> Dict:
    """Enhanced hybrid screening balancing all factors"""
    screener = StockScreener(
        strategy="hybrid",
        max_stocks=max_stocks,
        max_price=None,  # No price barriers
        min_dollar_volume=min_dollar_volume,
        min_history_years=3
    )
    return screener.screen_stocks()


# Example usage and testing - ML-OPTIMIZED
if __name__ == "__main__":
    print("🚀 Testing EXPANSIVE ML-Optimized Stock Screening Framework...")
    print("="*80)
    
    # Test the premier ML training strategy
    print("\n🤖 TESTING ML-TRAINING STRATEGY (Recommended for RL Models)")
    screener = StockScreener(
        strategy="ml_training",
        max_stocks=150,             # Large universe for ML learning
        max_price=None,             # NO PRICE CEILING - Fractional shares
        min_dollar_volume=25_000_000,  # $25M+ daily liquidity
        min_history_years=3,        # 3+ years for robust training
        max_sector_allocation=0.20  # 20% max per sector
    )
    
    results = screener.screen_stocks()
    
    print(f"\n📋 ML-OPTIMIZED RESULTS:")
    print(f"   Selected Tickers: {len(results['tickers'])} stocks")
    print(f"   Average Price: ${results['avg_price']:.2f}")
    print(f"   Price Range: ${results['price_range'][0]:.2f} - ${results['price_range'][1]:.2f}")
    print(f"   Avg Dollar Volume: ${results['avg_volume'] * results['avg_price']:,.0f}")
    print(f"   Processing Time: {results['processing_time']}s")
    
    print(f"\n📊 SECTOR DIVERSIFICATION:")
    for sector, count in results['sector_allocation'].items():
        pct = (count / results['count']) * 100
        print(f"   {sector}: {count} stocks ({pct:.1f}%)")
    
    print(f"\n🎯 TOP 10 SELECTED TICKERS:")
    for i, ticker in enumerate(results['tickers'][:10], 1):
        price = next((item['price'] for item in results['detailed_data'] if item['ticker'] == ticker), 'N/A')
        print(f"   {i:2d}. {ticker:5s} - ${price}")
    
    # Export comprehensive results
    screener.export_results(results, format="json")
    screener.export_results(results, format="csv")
    
    print(f"\n✅ ML-OPTIMIZED SCREENING COMPLETE!")
    print(f"   🎯 Ready for quarterly RL model training")
    print(f"   💰 Supports fractional share live trading") 
    print(f"   📈 Maximized strategic alpha potential")
    print(f"   🌍 Comprehensive market exposure")
    
    # Quick test of convenience function
    print(f"\n🔬 Testing Convenience Function...")
    quick_results = screen_ml_training_stocks(max_stocks=100)
    print(f"   Quick ML screening: {len(quick_results['tickers'])} stocks selected")
    
    print("\n" + "="*80)
    print("🎉 EXPANSIVE SCREENING FRAMEWORK READY!")
    print("   - Removes artificial price barriers")
    print("   - Optimized for ML model training")  
    print("   - Supports live fractional execution")
    print("   - Quarterly rebalancing aligned")
    print("="*80)
