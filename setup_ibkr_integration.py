#!/usr/bin/env python3
"""
IBKR INTEGRATION SETUP SCRIPT
=============================

Sets up Interactive Brokers API integration for live market data.
Installs dependencies and provides connection testing.

Author: Senior Quant Infrastructure Engineer
Date: 2025-08-04
"""

import subprocess
import sys
import os
from typing import List, Dict

def install_package(package: str) -> bool:
    """
    Install a Python package using pip.
    
    Args:
        package: Package name to install
        
    Returns:
        True if successful, False otherwise
    """
    try:
        print(f"📦 Installing {package}...")
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", package],
            capture_output=True,
            text=True,
            check=True
        )
        print(f"✅ {package} installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install {package}: {e}")
        return False

def check_package(package: str) -> bool:
    """
    Check if a package is already installed.
    
    Args:
        package: Package name to check
        
    Returns:
        True if installed, False otherwise
    """
    try:
        __import__(package.replace('-', '_'))
        return True
    except ImportError:
        return False

def setup_ibkr_dependencies() -> bool:
    """
    Install all required IBKR dependencies.
    
    Returns:
        True if all dependencies installed successfully
    """
    print("🔧 SETTING UP IBKR INTEGRATION DEPENDENCIES")
    print("=" * 60)
    
    required_packages = [
        "ib_insync",
        "nest_asyncio",
        "eventkit"
    ]
    
    all_success = True
    
    for package in required_packages:
        if check_package(package):
            print(f"✅ {package} already installed")
        else:
            success = install_package(package)
            if not success:
                all_success = False
    
    return all_success

def test_ibkr_connection() -> bool:
    """
    Test IBKR connection with common configurations.
    
    Returns:
        True if connection successful, False otherwise
    """
    print("\n🔌 TESTING IBKR CONNECTION")
    print("=" * 40)
    
    try:
        from ib_insync import IB
        
        # Common IBKR configurations
        configs = [
            ("127.0.0.1", 7497, "IB Gateway"),
            ("127.0.0.1", 7496, "TWS"),
            ("127.0.0.1", 4001, "IB Gateway (Alt)"),
            ("127.0.0.1", 4002, "TWS (Alt)")
        ]
        
        ib = IB()
        
        for host, port, name in configs:
            try:
                print(f"🔍 Trying {name} at {host}:{port}...")
                ib.connect(host, port, clientId=999, timeout=5)
                print(f"✅ SUCCESS: Connected to {name}")
                ib.disconnect()
                return True
                
            except Exception as e:
                print(f"   ❌ {name} failed: {e}")
                continue
        
        print("\n⚠️  No IBKR connections successful")
        return False
        
    except ImportError:
        print("❌ ib_insync not available for testing")
        return False

def create_ibkr_config_file():
    """Create IBKR configuration template."""
    config_content = """# IBKR CONNECTION CONFIGURATION
# ============================

# IBKR Gateway Configuration (Recommended)
IBKR_HOST = "127.0.0.1"
IBKR_PORT = 7497  # IB Gateway default
IBKR_CLIENT_ID = 1

# Alternative TWS Configuration
# IBKR_PORT = 7496  # TWS default

# Connection Settings
IBKR_TIMEOUT = 10  # seconds
IBKR_MAX_STOCKS = 500  # maximum stocks to fetch

# Rate Limiting
IBKR_REQUEST_DELAY = 0.05  # 50ms between requests
IBKR_BATCH_DELAY = 2.0     # 2s between batches
IBKR_BATCH_SIZE = 50       # stocks per batch

# Setup Instructions:
# 1. Install IB Gateway or TWS
# 2. Enable API connections in settings
# 3. Set socket port to 7497 (Gateway) or 7496 (TWS)
# 4. Run this universe generator
"""
    
    config_file = "ibkr_config.py"
    with open(config_file, 'w') as f:
        f.write(config_content)
    
    print(f"📄 IBKR config template created: {config_file}")

def print_setup_instructions():
    """Print detailed setup instructions."""
    print("\n📋 IBKR SETUP INSTRUCTIONS")
    print("=" * 50)
    print("""
🔧 STEP 1: INSTALL IBKR SOFTWARE
   Download and install ONE of the following:
   • IB Gateway (Recommended for API usage)
   • Trader Workstation (TWS)
   
   Download from: https://www.interactivebrokers.com/en/trading/tws.php

🔧 STEP 2: CONFIGURE API ACCESS
   1. Open IB Gateway or TWS
   2. Login with your IBKR account
   3. Go to Settings > API Settings
   4. Check "Enable ActiveX and Socket Clients"
   5. Set Socket Port to 7497 (Gateway) or 7496 (TWS)
   6. Add IP address 127.0.0.1 to trusted IPs
   7. Disable "Read-Only API" if you want full access

🔧 STEP 3: TEST CONNECTION
   1. Keep IB Gateway/TWS running
   2. Run: python ibkr_universe_fetcher.py
   3. Verify connection success

🔧 STEP 4: RUN UNIVERSE GENERATOR
   1. Run: python dynamic_universe_generator.py
   2. System will automatically use IBKR as primary source
   3. Check universe_exports/ for results

⚠️  IMPORTANT NOTES:
   • IBKR account must be funded and approved for API access
   • Market data subscriptions may be required for full functionality
   • System will fallback to manual/Wikipedia sources if IBKR fails
   • Keep IB Gateway/TWS running during universe generation
""")

def main():
    """Main setup function."""
    print("🚀 IBKR LIVE DATA INTEGRATION SETUP")
    print("=" * 60)
    
    # Step 1: Install dependencies
    deps_success = setup_ibkr_dependencies()
    
    if not deps_success:
        print("\n❌ Dependency installation failed!")
        print("   Try manual installation: pip install ib_insync")
        return False
    
    # Step 2: Create config file
    create_ibkr_config_file()
    
    # Step 3: Test connection
    connection_success = test_ibkr_connection()
    
    # Step 4: Print instructions
    print_setup_instructions()
    
    if connection_success:
        print("\n🎉 IBKR INTEGRATION SETUP COMPLETE!")
        print("   ✅ Dependencies installed")
        print("   ✅ Connection successful")
        print("   ✅ Ready to use IBKR live data")
        print("\n🎯 Next: Run python dynamic_universe_generator.py")
        return True
    else:
        print("\n⚠️  IBKR SETUP PARTIALLY COMPLETE")
        print("   ✅ Dependencies installed")
        print("   ❌ Connection not established")
        print("   📋 Follow setup instructions above")
        print("\n🎯 After IBKR setup: Run python dynamic_universe_generator.py")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
