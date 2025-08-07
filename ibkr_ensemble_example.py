#!/usr/bin/env python3
"""
IBKR Ensemble Trading - Implementation Example

This script demonstrates how to use the ensemble strategy integration
with IBKR paper trading for automated trading execution.

Author: FinRL Team
Date: August 7, 2025
Version: 1.0.0
"""

import time
import logging
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ensemble_trading_example.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def get_current_market_state(ticker_list: List[str]) -> np.ndarray:
    """
    Get current market state for the ensemble agent
    
    This is a placeholder function - replace with your actual market data source
    (e.g., Yahoo Finance, Alpha Vantage, IBKR market data, etc.)
    """
    # Placeholder: Generate random market state
    # In practice, this should fetch real market data including:
    # - Current prices
    # - Technical indicators
    # - Volume data
    # - Market sentiment indicators
    
    state_dim = len(ticker_list) * 10  # Example: 10 features per stock
    market_state = np.random.random(state_dim)
    
    logger.debug(f"Generated market state with dimension: {state_dim}")
    return market_state

def run_ensemble_trading_session():
    """
    Run a complete ensemble trading session
    """
    logger.info("🚀 Starting IBKR Ensemble Trading Session")
    
    # Configuration
    config = {
        'trained_models_path': './trained_models',
        'ticker_list': ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA'],
        'ibkr_host': '127.0.0.1',
        'ibkr_port': 7497,
        'client_id': 999,
        'trading_duration_hours': 1,
        'trading_interval_seconds': 300  # 5 minutes
    }
    
    # Import the ensemble trader (assuming it's available)
    try:
        from ensemble_ibkr_trader import EnsembleIBKRTrader
    except ImportError:
        logger.error("❌ EnsembleIBKRTrader not found. Please ensure the module is available.")
        return False
    
    # Initialize the trader
    trader = EnsembleIBKRTrader(
        trained_models_path=config['trained_models_path'],
        ticker_list=config['ticker_list'],
        ibkr_host=config['ibkr_host'],
        ibkr_port=config['ibkr_port'],
        client_id=config['client_id']
    )
    
    # Trading session variables
    session_stats = {
        'start_time': datetime.now(),
        'cycles_completed': 0,
        'trades_executed': 0,
        'errors_encountered': 0,
        'agents_used': set()
    }
    
    try:
        # Start the trading system
        if not trader.start_trading():
            logger.error("❌ Failed to start trading system")
            return False
        
        # Get initial portfolio value
        initial_value = trader.ibkr_connector.get_portfolio_value()
        logger.info(f"💰 Initial Portfolio Value: ${initial_value:,.2f}")
        
        # Calculate session end time
        end_time = datetime.now() + timedelta(hours=config['trading_duration_hours'])
        logger.info(f"⏰ Trading until: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Main trading loop
        while datetime.now() < end_time:
            cycle_start = datetime.now()
            
            try:
                # Get current market state
                market_state = get_current_market_state(config['ticker_list'])
                
                # Execute trading cycle
                results = trader.execute_trading_cycle(market_state)
                
                # Update session statistics
                session_stats['cycles_completed'] += 1
                session_stats['trades_executed'] += results.get('trades_executed', 0)
                
                if results.get('selected_agent'):
                    session_stats['agents_used'].add(results['selected_agent'])
                
                if results.get('errors'):
                    session_stats['errors_encountered'] += len(results['errors'])
                
                # Log cycle results
                logger.info(f"🔄 Cycle {session_stats['cycles_completed']} completed:")
                logger.info(f"   Agent: {results.get('selected_agent', 'N/A')}")
                logger.info(f"   Signals: {results.get('signals_generated', 0)}")
                logger.info(f"   Trades: {results.get('trades_executed', 0)}")
                logger.info(f"   Status: {results.get('status', 'unknown')}")
                
                if results.get('errors'):
                    logger.warning(f"   Errors: {results['errors']}")
                
                # Get updated status
                status = trader.get_status_report()
                current_value = status['portfolio_value']
                pnl = current_value - initial_value
                pnl_pct = (pnl / initial_value) * 100 if initial_value > 0 else 0
                
                logger.info(f"📊 Portfolio: ${current_value:,.2f} | P&L: ${pnl:,.2f} ({pnl_pct:+.2f}%)")
                
                # Sleep until next trading interval
                cycle_duration = (datetime.now() - cycle_start).total_seconds()
                sleep_time = max(0, config['trading_interval_seconds'] - cycle_duration)
                
                if sleep_time > 0:
                    logger.debug(f"💤 Sleeping for {sleep_time:.1f} seconds until next cycle")
                    time.sleep(sleep_time)
                
            except KeyboardInterrupt:
                logger.info("⚠️ Manual interruption detected")
                break
                
            except Exception as e:
                logger.error(f"❌ Error in trading cycle: {e}")
                session_stats['errors_encountered'] += 1
                time.sleep(30)  # Brief pause before retrying
                
    finally:
        # Clean shutdown
        logger.info("🔴 Shutting down trading system...")
        trader.stop_trading()
        
        # Final session summary
        session_duration = datetime.now() - session_stats['start_time']
        final_value = trader.ibkr_connector.get_portfolio_value()
        total_pnl = final_value - initial_value
        total_pnl_pct = (total_pnl / initial_value) * 100 if initial_value > 0 else 0
        
        logger.info("📈 SESSION SUMMARY")
        logger.info("=" * 50)
        logger.info(f"Duration: {session_duration}")
        logger.info(f"Cycles Completed: {session_stats['cycles_completed']}")
        logger.info(f"Total Trades: {session_stats['trades_executed']}")
        logger.info(f"Errors Encountered: {session_stats['errors_encountered']}")
        logger.info(f"Agents Used: {', '.join(session_stats['agents_used'])}")
        logger.info(f"Initial Value: ${initial_value:,.2f}")
        logger.info(f"Final Value: ${final_value:,.2f}")
        logger.info(f"Total P&L: ${total_pnl:,.2f} ({total_pnl_pct:+.2f}%)")
        logger.info("=" * 50)
        
        return True

def check_prerequisites():
    """
    Check if all prerequisites are met before starting trading
    """
    logger.info("🔍 Checking prerequisites...")
    
    prerequisites = {
        'models_directory': './trained_models',
        'required_models': ['a2c_model.zip', 'ppo_model.zip', 'ddpg_model.zip'],
        'ibkr_connection': {'host': '127.0.0.1', 'port': 7497}
    }
    
    # Check models directory
    import os
    if not os.path.exists(prerequisites['models_directory']):
        logger.error(f"❌ Models directory not found: {prerequisites['models_directory']}")
        return False
    
    # Check for trained models
    missing_models = []
    for model_file in prerequisites['required_models']:
        model_path = os.path.join(prerequisites['models_directory'], model_file)
        if not os.path.exists(model_path):
            missing_models.append(model_file)
    
    if missing_models:
        logger.error(f"❌ Missing model files: {missing_models}")
        return False
    
    # Check IBKR connection (basic socket test)
    import socket
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex((
            prerequisites['ibkr_connection']['host'],
            prerequisites['ibkr_connection']['port']
        ))
        sock.close()
        
        if result != 0:
            logger.warning("⚠️ Cannot connect to IBKR Gateway/TWS. Please ensure it's running.")
            logger.warning("   This is normal if you're just testing the setup.")
    except Exception as e:
        logger.warning(f"⚠️ IBKR connection test failed: {e}")
    
    logger.info("✅ Prerequisites check completed")
    return True

def main():
    """
    Main function to run the ensemble trading example
    """
    print("🤖 IBKR Ensemble Trading - Implementation Example")
    print("=" * 60)
    
    # Check prerequisites
    if not check_prerequisites():
        print("❌ Prerequisites not met. Please check the requirements.")
        return 1
    
    # Ask for user confirmation
    response = input("\\n🔶 Start ensemble trading session? (y/N): ")
    if response.lower() not in ['y', 'yes']:
        print("👋 Session cancelled by user")
        return 0
    
    # Run the trading session
    try:
        success = run_ensemble_trading_session()
        return 0 if success else 1
    except KeyboardInterrupt:
        print("\\n⚠️ Session interrupted by user")
        return 0
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        return 1

if __name__ == "__main__":
    exit(main())
