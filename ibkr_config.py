# IBKR CONNECTION CONFIGURATION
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
