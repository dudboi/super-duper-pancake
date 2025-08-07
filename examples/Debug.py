# DIAGNOSTIC CELL 1: Environment Check
print("🔍 ENVIRONMENT DIAGNOSTICS")
print("=" * 40)

import sys
import os
import platform

print(f"Python version: {sys.version}")
print(f"Platform: {platform.platform()}")
print(f"Working directory: {os.getcwd()}")
print(f"File exists: {os.path.exists('Savanah.ipynb')}")

# Check imports
try:
    import finrl
    print(f"✅ FinRL version: {finrl.__version__ if hasattr(finrl, '__version__') else 'Available'}")
except ImportError:
    print("❌ FinRL not available")

try:
    import pandas as pd
    print(f"✅ Pandas version: {pd.__version__}")
except ImportError:
    print("❌ Pandas not available")

# DIAGNOSTIC CELL 2: Variable State Check
print("🔍 VARIABLE STATE DIAGNOSTICS")
print("=" * 40)

# Check key variables
key_vars = ['universe_tickers', 'df', 'processed_full', 'train', 'trade']
for var_name in key_vars:
    if var_name in globals():
        var = globals()[var_name]
        if hasattr(var, '__len__'):
            print(f"✅ {var_name}: {type(var).__name__} (length: {len(var)})")
        else:
            print(f"✅ {var_name}: {type(var).__name__}")
    else:
        print(f"❌ {var_name}: Not defined")