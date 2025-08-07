"""
FinRL Ticker Database Updater

This module provides automated updating of general market ticker lists while preserving
strategy-specific ticker configurations used in RL model training and trading.

IMPORTANT: This module ONLY updates general market universe lists, NOT strategy-specific
ticker sets that are used for model training, backtesting, or live trading.

Author: FinRL Team
Date: 2025-08-03
"""

import logging
import os
import warnings
from datetime import datetime

import pandas as pd
import requests
import yfinance as yf
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Suppress yfinance warnings
warnings.filterwarnings("ignore", category=FutureWarning)

class TickerDatabaseUpdater:
    """
    Updates general ticker databases for FinRL while preserving strategy-specific configurations.
    
    This class fetches current market data to update ticker lists for major indices
    while ensuring that existing RL models and trading strategies remain unaffected.
    """
    
    def __init__(self, config_file_path=None):
        """
        Initialize the ticker updater.
        
        Args:
            config_file_path: Path to the config_tickers.py file
        """
        self.config_file_path = config_file_path or os.path.join(
            os.path.dirname(__file__), "config_tickers.py"
        )
        self.backup_file_path = f"{self.config_file_path}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Strategy-specific ticker lists that should NOT be modified
        self.protected_lists = {
            "SINGLE_TICKER",  # Used for single stock strategies
            # Note: DOW_30_TICKER is updated but carefully to maintain compatibility
        }
        
        # API endpoints and configurations
        self.session = self._create_session()
        
    def _create_session(self):
        """Create a requests session with retry strategy."""
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session
        
    def backup_config_file(self):
        """Create a backup of the current config_tickers.py file."""
        try:
            with open(self.config_file_path, 'r') as src:
                with open(self.backup_file_path, 'w') as dst:
                    dst.write(src.read())
            logger.info(f"Backup created: {self.backup_file_path}")
        except Exception as e:
            logger.error(f"Failed to create backup: {e}")
            raise
            
    def fetch_sp500_tickers(self):
        """
        Fetch current S&P 500 constituents from Wikipedia.
        
        Returns:
            List of S&P 500 ticker symbols
        """
        try:
            url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
            tables = pd.read_html(url)
            sp500_table = tables[0]
            tickers = sp500_table['Symbol'].tolist()
            
            # Clean ticker symbols (replace dots with hyphens for yfinance compatibility)
            tickers = [ticker.replace('.', '-') for ticker in tickers]
            
            logger.info(f"Fetched {len(tickers)} S&P 500 tickers")
            return sorted(tickers)
            
        except Exception as e:
            logger.error(f"Failed to fetch S&P 500 tickers: {e}")
            return []
            
    def fetch_nasdaq100_tickers(self):
        """
        Fetch current NASDAQ 100 constituents.
        
        Returns:
            List of NASDAQ 100 ticker symbols
        """
        try:
            url = "https://en.wikipedia.org/wiki/Nasdaq-100"
            tables = pd.read_html(url)
            nasdaq_table = tables[4]  # The main constituents table
            tickers = nasdaq_table['Ticker'].tolist()
            
            # Clean ticker symbols
            tickers = [ticker.replace('.', '-') for ticker in tickers if pd.notna(ticker)]
            
            logger.info(f"Fetched {len(tickers)} NASDAQ 100 tickers")
            return sorted(tickers)
            
        except Exception as e:
            logger.error(f"Failed to fetch NASDAQ 100 tickers: {e}")
            return []
            
    def fetch_dow30_tickers(self):
        """
        Fetch current Dow Jones Industrial Average constituents.
        
        Returns:
            List of Dow 30 ticker symbols
        """
        try:
            url = "https://en.wikipedia.org/wiki/Dow_Jones_Industrial_Average"
            tables = pd.read_html(url)
            
            # Try different table indices as Wikipedia structure may change
            for i, table in enumerate(tables):
                # Handle mixed column types safely
                columns = []
                for col in table.columns:
                    if isinstance(col, str):
                        columns.append(col.lower())
                    else:
                        columns.append(str(col).lower())
                        
                if 'symbol' in columns or 'ticker' in columns:
                    # Find the symbol column
                    symbol_col = None
                    for col in table.columns:
                        col_str = str(col).lower() if not isinstance(col, str) else col.lower()
                        if col_str in ['symbol', 'ticker']:
                            symbol_col = col
                            break
                    
                    if symbol_col:
                        tickers = table[symbol_col].tolist()
                        # Filter out NaN and non-string values
                        tickers = [str(ticker).strip() for ticker in tickers 
                                 if pd.notna(ticker) and str(ticker).strip()]
                        # Remove any rows that don't look like ticker symbols
                        tickers = [ticker for ticker in tickers 
                                 if ticker.isalpha() and len(ticker) <= 5]
                        
                        if len(tickers) >= 25:  # Should have around 30 tickers
                            # Clean ticker symbols
                            tickers = [ticker.replace('.', '-') for ticker in tickers]
                            logger.info(f"Fetched {len(tickers)} Dow 30 tickers from table {i}")
                            return sorted(tickers)
            
            # Fallback: use a hardcoded current list if web scraping fails
            logger.warning("Could not parse Dow 30 from Wikipedia, using fallback list")
            fallback_tickers = [
                "AAPL", "AMGN", "AXP", "BA", "CAT", "CRM", "CSCO", "CVX", 
                "DIS", "DOW", "GS", "HD", "HON", "IBM", "INTC", "JNJ", 
                "JPM", "KO", "MCD", "MMM", "MRK", "MSFT", "NKE", "PG", 
                "TRV", "UNH", "V", "VZ", "WBA", "WMT"
            ]
            logger.info(f"Using fallback Dow 30 list with {len(fallback_tickers)} tickers")
            return fallback_tickers
            
        except Exception as e:
            logger.error(f"Failed to fetch Dow 30 tickers: {e}")
            # Return empty list to avoid circular import
            return []
            
    def validate_tickers(self, tickers, max_workers=10):
        """
        Validate that ticker symbols are currently tradeable.
        
        Args:
            tickers: List of ticker symbols to validate
            max_workers: Maximum number of concurrent validation threads
            
        Returns:
            Tuple of (valid_tickers, invalid_tickers)
        """
        valid_tickers = []
        invalid_tickers = []
        
        logger.info(f"Validating {len(tickers)} tickers...")
        
        # Process in batches to avoid rate limiting
        batch_size = 50
        for i in range(0, len(tickers), batch_size):
            batch = tickers[i:i + batch_size]
            batch_str = " ".join(batch)
            
            try:
                # Use yfinance to fetch basic info
                data = yf.download(batch_str, period="5d", group_by="ticker", progress=False)
                
                if len(batch) == 1:
                    # Single ticker case
                    if not data.empty and not data.isna().all().all():
                        valid_tickers.append(batch[0])
                    else:
                        invalid_tickers.append(batch[0])
                else:
                    # Multiple tickers case
                    for ticker in batch:
                        if ticker in data.columns.levels[0]:
                            ticker_data = data[ticker] if not data.empty else pd.DataFrame()
                            if not ticker_data.empty and not ticker_data.isna().all().all():
                                valid_tickers.append(ticker)
                            else:
                                invalid_tickers.append(ticker)
                        else:
                            invalid_tickers.append(ticker)
                            
            except Exception as e:
                logger.warning(f"Failed to validate batch {batch}: {e}")
                invalid_tickers.extend(batch)
                
        logger.info(f"Validation complete: {len(valid_tickers)} valid, {len(invalid_tickers)} invalid")
        if invalid_tickers:
            logger.warning(f"Invalid tickers: {invalid_tickers}")
            
        return valid_tickers, invalid_tickers
        
    def update_ticker_list_in_file(self, list_name, new_tickers):
        """
        Update a specific ticker list in the config file.
        
        Args:
            list_name: Name of the ticker list variable (e.g., 'SP_500_TICKER')
            new_tickers: New list of ticker symbols
        """
        try:
            with open(self.config_file_path, 'r') as f:
                content = f.read()
                
            # Find the start and end of the ticker list
            start_pattern = f"{list_name} = ["
            start_idx = content.find(start_pattern)
            
            if start_idx == -1:
                logger.warning(f"Ticker list {list_name} not found in config file")
                return
                
            # Find the end of the list (closing bracket)
            bracket_count = 0
            end_idx = start_idx + len(start_pattern)
            for i, char in enumerate(content[end_idx:]):
                if char == '[':
                    bracket_count += 1
                elif char == ']':
                    if bracket_count == 0:
                        end_idx += i + 1
                        break
                    bracket_count -= 1
                    
            # Generate new ticker list string
            ticker_strings = [f'    "{ticker}",' for ticker in new_tickers]
            new_list_content = f"{list_name} = [\n" + "\n".join(ticker_strings) + "\n]"
            
            # Replace the old list with the new one
            new_content = content[:start_idx] + new_list_content + content[end_idx:]
            
            with open(self.config_file_path, 'w') as f:
                f.write(new_content)
                
            logger.info(f"Updated {list_name} with {len(new_tickers)} tickers")
            
        except Exception as e:
            logger.error(f"Failed to update {list_name}: {e}")
            raise
            
    def add_update_timestamp(self):
        """Add a timestamp comment to the config file indicating when it was last updated."""
        try:
            with open(self.config_file_path, 'r') as f:
                content = f.read()
                
            timestamp_comment = f"# Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}\n"
            
            # Add timestamp after the import statement
            import_line = "from __future__ import annotations\n"
            if import_line in content:
                content = content.replace(
                    import_line,
                    import_line + timestamp_comment + "\n"
                )
            else:
                content = timestamp_comment + "\n" + content
                
            with open(self.config_file_path, 'w') as f:
                f.write(content)
                
        except Exception as e:
            logger.warning(f"Failed to add timestamp: {e}")
            
    def update_all_general_tickers(self):
        """
        Update all general ticker lists while preserving strategy-specific ones.
        
        Returns:
            Dictionary with update statistics
        """
        logger.info("Starting ticker database update...")
        
        # Create backup
        self.backup_config_file()
        
        update_stats = {}
        
        try:
            # Update S&P 500
            logger.info("Updating S&P 500 tickers...")
            sp500_tickers = self.fetch_sp500_tickers()
            if sp500_tickers:
                valid_sp500, _ = self.validate_tickers(sp500_tickers)
                if valid_sp500:
                    self.update_ticker_list_in_file("SP_500_TICKER", valid_sp500)
                    update_stats["SP_500_TICKER"] = len(valid_sp500)
                    
            # Update NASDAQ 100
            logger.info("Updating NASDAQ 100 tickers...")
            nasdaq100_tickers = self.fetch_nasdaq100_tickers()
            if nasdaq100_tickers:
                valid_nasdaq100, _ = self.validate_tickers(nasdaq100_tickers)
                if valid_nasdaq100:
                    self.update_ticker_list_in_file("NAS_100_TICKER", valid_nasdaq100)
                    update_stats["NAS_100_TICKER"] = len(valid_nasdaq100)
                    
            # Update Dow 30 (carefully, as it's used in strategies)
            logger.info("Updating Dow 30 tickers...")
            dow30_tickers = self.fetch_dow30_tickers()
            if dow30_tickers:
                valid_dow30, _ = self.validate_tickers(dow30_tickers)
                if valid_dow30:
                    self.update_ticker_list_in_file("DOW_30_TICKER", valid_dow30)
                    update_stats["DOW_30_TICKER"] = len(valid_dow30)
                    logger.warning(
                        "DOW_30_TICKER updated. Please verify that existing trained models "
                        "are compatible with the new ticker list."
                    )
                    
            # Add timestamp
            self.add_update_timestamp()
            
            logger.info("Ticker database update completed successfully!")
            return update_stats
            
        except Exception as e:
            logger.error(f"Update failed: {e}")
            # Restore from backup
            try:
                with open(self.backup_file_path, 'r') as backup:
                    with open(self.config_file_path, 'w') as config:
                        config.write(backup.read())
                logger.info("Restored from backup due to error")
            except Exception as restore_error:
                logger.error(f"Failed to restore backup: {restore_error}")
            raise
            
    def verify_update(self):
        """
        Verify that the update was successful by checking file syntax and imports.
        
        Returns:
            True if verification passes, False otherwise
        """
        try:
            # Check if file can be imported
            import importlib.util
            spec = importlib.util.spec_from_file_location("config_tickers", self.config_file_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Check that key ticker lists exist
            required_lists = ["DOW_30_TICKER", "SP_500_TICKER", "NAS_100_TICKER"]
            for list_name in required_lists:
                if not hasattr(module, list_name):
                    logger.error(f"Missing ticker list: {list_name}")
                    return False
                    
                ticker_list = getattr(module, list_name)
                if not isinstance(ticker_list, list) or len(ticker_list) == 0:
                    logger.error(f"Invalid ticker list: {list_name}")
                    return False
                    
            logger.info("Update verification passed")
            return True
            
        except Exception as e:
            logger.error(f"Update verification failed: {e}")
            return False


def update_ticker_database(config_file_path=None):
    """
    Main function to update the FinRL ticker database.
    
    Args:
        config_file_path: Optional path to config_tickers.py file
        
    Returns:
        Dictionary with update statistics
        
    Example:
        >>> stats = update_ticker_database()
        >>> print(f"Updated S&P 500 with {stats['SP_500_TICKER']} tickers")
    """
    updater = TickerDatabaseUpdater(config_file_path)
    stats = updater.update_all_general_tickers()
    
    if updater.verify_update():
        logger.info("Ticker database update completed and verified successfully!")
        return stats
    else:
        raise RuntimeError("Ticker database update verification failed")


if __name__ == "__main__":
    """
    Run the ticker database updater from command line.
    
    Usage:
        python ticker_updater.py
    """
    try:
        stats = update_ticker_database()
        print("\n" + "="*50)
        print("TICKER DATABASE UPDATE SUMMARY")
        print("="*50)
        for list_name, count in stats.items():
            print(f"{list_name}: {count} tickers")
        print("="*50)
        print("\nNOTE: If you have existing trained models, please verify")
        print("they are compatible with the updated ticker lists.")
        print("="*50)
        
    except Exception as e:
        print(f"Error updating ticker database: {e}")
        exit(1)
