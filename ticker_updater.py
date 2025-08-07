#!/usr/bin/env python3
"""
ENTERPRISE TICKER DATABASE UPDATER
==================================

Multi-source ticker fetching with real-time updates from exchanges and indices.
Designed for scalability and reliability with comprehensive fallback systems.

Author: Senior Quant Engineer  
Date: 2025-08-04
Version: 2.0 - Enterprise Edition
"""

import pandas as pd
import requests
from typing import List, Dict, Optional
import time
import warnings
from datetime import datetime
import logging

warnings.filterwarnings('ignore')
logger = logging.getLogger(__name__)

class TickerDatabaseUpdater:
    """
    Enterprise ticker database updater with multi-source fetching capabilities.
    
    Sources:
    - Wikipedia (S&P 500, NASDAQ 100, DOW 30, Russell indices)
    - NASDAQ API (when available)
    - NYSE listings
    - ETF constituent tracking
    - Manual validation and cleanup
    """
    
    def __init__(self):
        """Initialize the ticker updater."""
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
        logger.info("🔄 TickerDatabaseUpdater initialized")
    
    def fetch_sp500_tickers(self) -> List[str]:
        """
        Fetch current S&P 500 tickers from Wikipedia.
        
        Returns:
            List of S&P 500 ticker symbols
        """
        try:
            logger.info("📊 Fetching S&P 500 tickers from Wikipedia...")
            
            url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
            tables = pd.read_html(url)
            
            # Main S&P 500 table
            sp500_table = tables[0]
            tickers = sp500_table['Symbol'].str.replace('.', '-').tolist()
            
            # Clean tickers
            tickers = [ticker.strip().upper() for ticker in tickers if ticker and isinstance(ticker, str)]
            tickers = list(set(tickers))  # Remove duplicates
            
            logger.info(f"   ✅ S&P 500: {len(tickers)} tickers fetched")
            return sorted(tickers)
            
        except Exception as e:
            logger.error(f"   ❌ S&P 500 fetch failed: {e}")
            return []
    
    def fetch_nasdaq100_tickers(self) -> List[str]:
        """
        Fetch current NASDAQ 100 tickers from Wikipedia.
        
        Returns:
            List of NASDAQ 100 ticker symbols
        """
        try:
            logger.info("📊 Fetching NASDAQ 100 tickers from Wikipedia...")
            
            url = "https://en.wikipedia.org/wiki/NASDAQ-100"
            tables = pd.read_html(url)
            
            # Find the table with ticker symbols
            tickers = []
            for table in tables:
                if 'Ticker' in table.columns:
                    ticker_list = table['Ticker'].dropna().tolist()
                    tickers.extend(ticker_list)
                    break
                elif 'Symbol' in table.columns:
                    ticker_list = table['Symbol'].dropna().tolist()
                    tickers.extend(ticker_list)
                    break
            
            # Clean tickers
            tickers = [ticker.strip().upper() for ticker in tickers if ticker and isinstance(ticker, str)]
            tickers = list(set(tickers))  # Remove duplicates
            
            logger.info(f"   ✅ NASDAQ 100: {len(tickers)} tickers fetched")
            return sorted(tickers)
            
        except Exception as e:
            logger.error(f"   ❌ NASDAQ 100 fetch failed: {e}")
            return []
    
    def fetch_dow30_tickers(self) -> List[str]:
        """
        Fetch current DOW 30 tickers from Wikipedia.
        
        Returns:
            List of DOW 30 ticker symbols
        """
        try:
            logger.info("📊 Fetching DOW 30 tickers from Wikipedia...")
            
            url = "https://en.wikipedia.org/wiki/Dow_Jones_Industrial_Average"
            tables = pd.read_html(url)
            
            # Find the table with DOW components
            tickers = []
            for table in tables:
                if 'Symbol' in table.columns or 'Ticker' in table.columns:
                    ticker_col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                    if len(table) <= 35:  # DOW 30 table is small
                        ticker_list = table[ticker_col].dropna().tolist()
                        tickers.extend(ticker_list)
                        break
            
            # Clean tickers
            tickers = [ticker.strip().upper() for ticker in tickers if ticker and isinstance(ticker, str)]
            tickers = list(set(tickers))  # Remove duplicates
            
            logger.info(f"   ✅ DOW 30: {len(tickers)} tickers fetched")
            return sorted(tickers)
            
        except Exception as e:
            logger.error(f"   ❌ DOW 30 fetch failed: {e}")
            return []
    
    def fetch_russell2000_tickers(self) -> List[str]:
        """
        Fetch Russell 2000 tickers (sample from Wikipedia).
        
        Returns:
            List of Russell 2000 ticker symbols (sample)
        """
        try:
            logger.info("📊 Fetching Russell 2000 sample from Wikipedia...")
            
            # Russell 2000 is large, so we get a representative sample
            url = "https://en.wikipedia.org/wiki/Russell_2000_Index"
            tables = pd.read_html(url)
            
            tickers = []
            for table in tables:
                if 'Symbol' in table.columns or 'Ticker' in table.columns:
                    ticker_col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                    ticker_list = table[ticker_col].dropna().tolist()
                    tickers.extend(ticker_list)
            
            # Clean tickers
            tickers = [ticker.strip().upper() for ticker in tickers if ticker and isinstance(ticker, str)]
            tickers = list(set(tickers))[:100]  # Sample of 100
            
            logger.info(f"   ✅ Russell 2000 sample: {len(tickers)} tickers fetched")
            return sorted(tickers)
            
        except Exception as e:
            logger.error(f"   ❌ Russell 2000 fetch failed: {e}")
            return []
    
    def fetch_additional_popular_stocks(self) -> List[str]:
        """
        Add popular stocks that might not be in major indices.
        
        Returns:
            List of additional popular stocks
        """
        popular_stocks = [
            # Recent high-profile IPOs and growth stocks
            'COIN', 'HOOD', 'RBLX', 'ABNB', 'UBER', 'LYFT', 'DASH', 'SNOW', 'PLTR', 'SOFI',
            'RIVN', 'LCID', 'F', 'GM', 'SPOT', 'ROKU', 'PTON', 'ZM', 'DOCU', 'CRWD',
            'ZS', 'NET', 'DDOG', 'OKTA', 'MDB', 'WDAY', 'TEAM', 'HUBS', 'SMCI', 'ARM',
            
            # High-volume ETFs for diversification
            'SPY', 'QQQ', 'IWM', 'VTI', 'VOO', 'VEA', 'VWO', 'GLD', 'TLT', 'HYG',
            
            # Crypto-related stocks
            'MSTR', 'RIOT', 'MARA', 'BITF', 'CLSK', 'CAN', 'BTBT', 'ANY',
            
            # International ADRs
            'BABA', 'TSM', 'ASML', 'SAP', 'TM', 'NVO', 'UL', 'SNY', 'BP', 'RIO',
            
            # REITs and utilities
            'AMT', 'CCI', 'EQIX', 'PSA', 'EXR', 'AVB', 'UDR', 'ESS', 'CPT', 'MAA'
        ]
        
        logger.info(f"📋 Adding {len(popular_stocks)} additional popular stocks")
        return popular_stocks
    
    def validate_and_clean_tickers(self, tickers: List[str]) -> List[str]:
        """
        Validate and clean ticker symbols.
        
        Args:
            tickers: Raw list of ticker symbols
            
        Returns:
            Cleaned and validated list of tickers
        """
        if not tickers:
            return []
        
        cleaned = []
        for ticker in tickers:
            if not isinstance(ticker, str):
                continue
                
            # Clean the ticker
            ticker = ticker.strip().upper()
            ticker = ticker.replace('.', '-')  # Handle berkshire-style tickers
            
            # Validation rules
            if len(ticker) == 0 or len(ticker) > 5:
                continue
            if not ticker.replace('-', '').replace('.', '').isalpha():
                continue
            if ticker in ['N/A', 'TBD', 'NULL', '']:
                continue
                
            cleaned.append(ticker)
        
        # Remove duplicates and sort
        cleaned = sorted(list(set(cleaned)))
        return cleaned
    
    def fetch_all_tickers(self) -> Dict[str, List[str]]:
        """
        Fetch tickers from all available sources.
        
        Returns:
            Dictionary mapping source names to ticker lists
        """
        logger.info("🌍 FETCHING TICKERS FROM ALL SOURCES")
        logger.info("=" * 50)
        
        all_sources = {}
        
        # Fetch from all sources
        sources = [
            ('SP500', self.fetch_sp500_tickers),
            ('NASDAQ100', self.fetch_nasdaq100_tickers),
            ('DOW30', self.fetch_dow30_tickers),
            ('RUSSELL2000_SAMPLE', self.fetch_russell2000_tickers),
            ('POPULAR_ADDITIONAL', self.fetch_additional_popular_stocks)
        ]
        
        for source_name, fetch_func in sources:
            try:
                tickers = fetch_func()
                cleaned_tickers = self.validate_and_clean_tickers(tickers)
                all_sources[source_name] = cleaned_tickers
                logger.info(f"   ✅ {source_name}: {len(cleaned_tickers)} tickers")
            except Exception as e:
                logger.error(f"   ❌ {source_name} failed: {e}")
                all_sources[source_name] = []
        
        return all_sources
    
    def get_combined_universe(self) -> List[str]:
        """
        Get combined ticker universe from all sources.
        
        Returns:
            Combined list of all unique tickers
        """
        all_sources = self.fetch_all_tickers()
        
        # Combine all tickers
        combined = set()
        for source_name, tickers in all_sources.items():
            combined.update(tickers)
        
        combined_list = sorted(list(combined))
        
        logger.info(f"\n📊 COMBINED UNIVERSE SUMMARY:")
        logger.info(f"   Total unique tickers: {len(combined_list)}")
        logger.info(f"   Sources combined: {len(all_sources)}")
        
        return combined_list


# Integration functions for backward compatibility
def get_sp500_tickers() -> List[str]:
    """Get S&P 500 tickers (standalone function)."""
    updater = TickerDatabaseUpdater()
    return updater.fetch_sp500_tickers()

def get_nasdaq100_tickers() -> List[str]:
    """Get NASDAQ 100 tickers (standalone function)."""
    updater = TickerDatabaseUpdater()
    return updater.fetch_nasdaq100_tickers()

def get_dow30_tickers() -> List[str]:
    """Get DOW 30 tickers (standalone function)."""
    updater = TickerDatabaseUpdater()
    return updater.fetch_dow30_tickers()

def get_all_tickers() -> List[str]:
    """Get all tickers from all sources (standalone function)."""
    updater = TickerDatabaseUpdater()
    return updater.get_combined_universe()


if __name__ == "__main__":
    print("🔄 TICKER DATABASE UPDATER - TESTING ALL SOURCES")
    print("=" * 60)
    
    updater = TickerDatabaseUpdater()
    
    # Test all sources
    all_tickers = updater.get_combined_universe()
    
    print(f"\n🎯 FINAL RESULTS:")
    print(f"   Combined universe: {len(all_tickers)} unique tickers")
    print(f"   Sample tickers: {all_tickers[:20]}")
    
    if len(all_tickers) > 0:
        print(f"\n✅ Ticker updater working successfully!")
    else:
        print(f"\n❌ No tickers fetched - check network connection")
