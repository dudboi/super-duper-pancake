# IBKR Ensemble Trading Integration

## 🚀 Overview

This document provides comprehensive guidance for integrating **FinRL Ensemble Strategy** with **Interactive Brokers (IBKR) Paper Trading**. The integration enables automated deployment of multiple DRL agents with intelligent selection based on market performance.

## 🎯 Key Features

- ✅ **Multi-Agent Ensemble Strategy** - A2C, PPO, DDPG, SAC, TD3
- ✅ **Dynamic Agent Selection** - Performance-based agent switching
- ✅ **IBKR Paper Trading Integration** - Live execution with ib_insync
- ✅ **Comprehensive Logging** - Full audit trail of decisions and trades
- ✅ **Risk Management** - Position limits and fail-safes
- ✅ **Real-time Monitoring** - Portfolio and performance tracking

---

## 📋 Prerequisites

### 1. IBKR Account Setup
- **Paper Trading Account** with Interactive Brokers
- **TWS (Trader Workstation)** or **IB Gateway** installed
- **API Access Enabled** in account settings

### 2. Python Environment
```bash
pip install ib_insync pandas numpy
pip install stable-baselines3 gymnasium
pip install matplotlib seaborn plotly
pip install finrl
```

### 3. Trained Models
Ensure you have trained ensemble models in the following structure:
```
./trained_models/
├── a2c_model.zip
├── ppo_model.zip
├── ddpg_model.zip
├── sac_model.zip
└── td3_model.zip
```

---

## 🔧 Configuration

### IBKR Connection Settings

```python
# IBKR Configuration for Paper Trading
IBKR_CONFIG = {
    'host': '127.0.0.1',      # Local TWS/Gateway
    'port': 7497,             # Paper trading port (7496 for live)
    'client_id': 999          # Unique client identifier
}
```

### Trading Parameters

```python
# Trading Configuration
TRADING_CONFIG = {
    'models_path': './trained_models',    # Path to trained models
    'lookback_window': 20,                # Performance evaluation window
    'trading_interval': 300,              # Trading interval (5 minutes)
    'max_position_size': 1000,            # Maximum shares per position
    'risk_threshold': 0.02                # Maximum daily loss (2%)
}
```

---

## 🏗️ Architecture

### Core Components

1. **EnsembleStrategySelector** - Chooses optimal agent based on Sharpe ratio
2. **IBKRPaperTradingConnector** - Executes trades via IBKR API
3. **EnsembleIBKRTrader** - Main orchestrator coordinating all components

### Flow Diagram

```
Market Data → Ensemble Selector → Agent Selection → Signal Generation → IBKR Execution
     ↓               ↓                    ↓              ↓              ↓
Performance ← Performance Update ← Trade Confirmation ← Order Status ← Trade Log
```

---

## 🚀 Quick Start

### Step 1: Start IBKR Gateway/TWS

1. **Launch TWS or IB Gateway**
2. **Login to Paper Trading Account**
3. **Enable API Access:**
   - Go to `Global Configuration > API > Settings`
   - Check "Enable ActiveX and Socket Clients"
   - Set Socket Port to `7497` (paper trading)
   - Add `127.0.0.1` to trusted IPs

### Step 2: Initialize the Trading System

```python
from ensemble_ibkr_trader import EnsembleIBKRTrader

# Initialize the trading system
trader = EnsembleIBKRTrader(
    trained_models_path='./trained_models',
    ticker_list=['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA'],
    ibkr_host='127.0.0.1',
    ibkr_port=7497,
    client_id=999
)

# Start trading
if trader.start_trading():
    print("✅ Trading system started successfully!")
else:
    print("❌ Failed to start trading system")
```

### Step 3: Execute Trading Cycles

```python
import numpy as np

# Simulate market state (replace with real market data)
market_state = np.random.random(100)  # Your market state array

# Execute a trading cycle
results = trader.execute_trading_cycle(market_state)

print(f"Selected Agent: {results['selected_agent']}")
print(f"Trades Executed: {results['trades_executed']}")
print(f"Status: {results['status']}")
```

---

## 📊 Implementation Example

### Complete Trading Session

```python
import time
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)

# Initialize trader
trader = EnsembleIBKRTrader(
    trained_models_path='./trained_models',
    ticker_list=['AAPL', 'MSFT', 'GOOGL'],
    lookback_window=20
)

try:
    # Start the system
    trader.start_trading()
    
    # Trading loop (run for 1 hour)
    end_time = datetime.now() + timedelta(hours=1)
    
    while datetime.now() < end_time:
        # Get current market state (implement your data source)
        market_state = get_current_market_state()
        
        # Execute trading cycle
        results = trader.execute_trading_cycle(market_state)
        
        # Log results
        logging.info(f"Cycle complete: {results}")
        
        # Wait for next interval (5 minutes)
        time.sleep(300)
        
finally:
    # Clean shutdown
    trader.stop_trading()
    print("Trading session completed")
```

---

## 🔍 Monitoring and Logging

### Real-time Status

```python
# Get comprehensive status
status = trader.get_status_report()

print(f"System Running: {status['is_running']}")
print(f"Current Agent: {status['current_agent']}")
print(f"Portfolio Value: ${status['portfolio_value']:,.2f}")
print(f"Active Positions: {status['positions']}")
print(f"Total Trades: {status['trade_count']}")
```

### Log Files

The system generates detailed logs:

- **`ensemble_ibkr_trading.log`** - Complete execution log
- **Performance metrics** - Agent performance tracking
- **Trade confirmations** - All executed trades with timestamps

### Sample Log Output

```
2025-08-07 10:30:00 - INFO - 🎯 Step 1: Ensemble Agent Selection
2025-08-07 10:30:00 - INFO - 📊 Agent Performance Scores: {'ppo': 0.1250, 'ddpg': 0.0980, 'sac': 0.1100}
2025-08-07 10:30:00 - INFO - 🎯 Selected Agent: PPO (Sharpe: 0.1250)
2025-08-07 10:30:01 - INFO - 📊 Step 2: Signal Generation
2025-08-07 10:30:01 - INFO - 📈 Generated 3 trading signals
2025-08-07 10:30:01 - INFO - 💼 Step 3: Trade Execution
2025-08-07 10:30:02 - INFO - ✅ Trade Executed: BUY 150 AAPL via IBKR Paper Trading
2025-08-07 10:30:02 - INFO - 📋 Order ID: 1001 | Agent: ppo
```

---

## 🛡️ Risk Management

### Built-in Safety Features

1. **Signal Validation** - All signals validated before execution
2. **Position Limits** - Maximum position sizes enforced
3. **Connection Monitoring** - Automatic reconnection handling
4. **Error Handling** - Graceful degradation on failures
5. **Performance Thresholds** - Stop trading on excessive losses

### Risk Configuration

```python
# Risk management settings
RISK_CONFIG = {
    'max_daily_loss': 0.02,           # 2% daily loss limit
    'max_position_size': 1000,        # Maximum shares per stock
    'min_account_balance': 10000,     # Minimum account balance
    'max_trades_per_hour': 100,       # Rate limiting
    'volatility_threshold': 0.05      # High volatility protection
}
```

---

## 🚨 Troubleshooting

### Common Issues

#### 1. Connection Failed
```
❌ Failed to connect to IBKR: ConnectionRefusedError
```
**Solution:**
- Verify TWS/Gateway is running
- Check port 7497 is open
- Confirm API access is enabled

#### 2. No Models Found
```
⚠️ Failed to load ppo model: FileNotFoundError
```
**Solution:**
- Verify models directory exists
- Check model file naming (e.g., `ppo_model.zip`)
- Ensure models are properly trained

#### 3. Invalid Signals
```
⚠️ Invalid or empty signal - no action taken
```
**Solution:**
- Check market state dimensions
- Verify model compatibility
- Review signal generation logic

### Debug Mode

Enable detailed debugging:

```python
import logging
logging.getLogger().setLevel(logging.DEBUG)
```

---

## 📈 Performance Optimization

### Best Practices

1. **Model Selection**
   - Use diverse algorithms (A2C, PPO, DDPG, SAC, TD3)
   - Regular retraining on recent data
   - Performance-based model weighting

2. **Data Quality**
   - High-frequency market data
   - Technical indicators inclusion
   - Real-time data feeds

3. **Execution Speed**
   - Optimize signal generation
   - Parallel trade execution
   - Efficient market state processing

### Monitoring Metrics

- **Sharpe Ratio** - Risk-adjusted returns
- **Maximum Drawdown** - Worst peak-to-trough decline
- **Win Rate** - Percentage of profitable trades
- **Average Trade Duration** - Holding period analysis

---

## 🔄 Advanced Configuration

### Custom Agent Selection

```python
class CustomEnsembleSelector(EnsembleStrategySelector):
    def decide_agent(self, market_state):
        # Implement custom selection logic
        volatility = self.calculate_volatility(market_state)
        
        if volatility > 0.02:
            return 'ddpg', self.models['ddpg']  # Use DDPG for high volatility
        else:
            return super().decide_agent(market_state)  # Use default logic
```

### Custom Signal Processing

```python
def custom_signal_processor(raw_signal, market_conditions):
    """Process raw agent signals with market-specific adjustments"""
    
    # Adjust for market hours
    if not is_market_open():
        return None
    
    # Scale positions based on volatility
    volatility_factor = calculate_volatility_factor(market_conditions)
    raw_signal['quantity'] *= volatility_factor
    
    return raw_signal
```

---

## 📚 API Reference

### EnsembleStrategySelector

```python
class EnsembleStrategySelector:
    def __init__(self, trained_models_path, lookback_window=20)
    def decide_agent(self, market_state) -> Tuple[str, Any]
    def update_performance(self, agent_name, return_value)
    def get_current_agent(self) -> str
```

### IBKRPaperTradingConnector

```python
class IBKRPaperTradingConnector:
    def __init__(self, host='127.0.0.1', port=7497, client_id=999)
    def connect(self) -> bool
    def execute_trade(self, signal) -> bool
    def get_portfolio_value(self) -> float
    def get_positions(self) -> Dict[str, int]
```

### EnsembleIBKRTrader

```python
class EnsembleIBKRTrader:
    def __init__(self, trained_models_path, ticker_list, **kwargs)
    def start_trading(self) -> bool
    def stop_trading(self)
    def execute_trading_cycle(self, market_state) -> Dict[str, Any]
    def get_status_report(self) -> Dict[str, Any]
```

---

## 🤝 Contributing

### Development Setup

1. Fork the repository
2. Create feature branch: `git checkout -b feature/ensemble-improvements`
3. Make changes and test thoroughly
4. Submit pull request with detailed description

### Testing

```bash
# Run unit tests
python -m pytest tests/

# Run integration tests with paper trading
python tests/test_ibkr_integration.py

# Performance benchmarking
python benchmarks/ensemble_performance.py
```

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🆘 Support

- **GitHub Issues:** Report bugs and feature requests
- **Discussions:** Community Q&A and best practices
- **Documentation:** Additional examples and tutorials

---

## 🏆 Acknowledgments

- **FinRL Team** - Core reinforcement learning framework
- **Interactive Brokers** - Trading platform and API
- **ib_insync** - Python IBKR API wrapper
- **Stable-Baselines3** - DRL algorithm implementations

---

*Last Updated: August 7, 2025*
*Version: 1.0.0*
