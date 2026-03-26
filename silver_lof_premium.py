import os
import sys
import datetime
import pandas as pd
import tushare as ts

# Set token
token = os.getenv('TUSHARE_TOKEN')
if not token:
    # Try to read from a config file or use built-in
    try:
        pro = ts.pro_api()
    except:
        print("No TUSHARE_TOKEN found, please set it")
        sys.exit(1)
else:
    pro = ts.pro_api(token)

# Today's date
today = datetime.datetime.now().strftime('%Y%m%d')
yesterday = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%Y%m%d')
# If yesterday is weekend, go back more
import pandas as pd
while True:
    cal = pro.trade_cal(exch='SSE', start_date=yesterday, end_date=yesterday)
    if len(cal) > 0 and cal.iloc[0]['is_open'] == 1:
        break
    yesterday = (datetime.datetime.datetime.strptime(yesterday, '%Y%m%d') - datetime.timedelta(days=1)).strftime('%Y%m%d')

print(f"Today: {today}, Yesterday (trading day): {yesterday}")

# 1. Get fund 161226 info
fund_code = '161226'
print(f"\n=== Fund {fund_code} Info ===")

# Get fund NAV (净值)
try:
    nav_df = pro.fund_nav(fund=fund_code, end_date=yesterday)
    if len(nav_df) > 0:
        nav_yesterday = nav_df.iloc[-1]['nav']
        nav_date = nav_df.iloc[-1]['nav_date']
        print(f"T-1 NAV ({nav_date}): {nav_yesterday}")
    else:
        # Try to get latest available
        nav_df = pro.fund_nav(fund=fund_code)
        nav_yesterday = nav_df.iloc[-1]['nav']
        nav_date = nav_df.iloc[-1]['nav_date']
        print(f"Latest NAV ({nav_date}): {nav_yesterday}")
except Exception as e:
    print(f"Error getting NAV: {e}")
    nav_yesterday = None

# Get fund basic info
try:
    fund_info = pro.fund_basic(fund=fund_code)
    print(f"Fund name: {fund_info.iloc[0]['name']}")
    print(f"Fund type: {fund_info.iloc[0]['type']}")
except Exception as e:
    print(f"Error getting fund info: {e}")

# 2. Get on-site price (场内价格) - need to get from market
# For LOF funds, we need the market price
# Try to get from daily data or use fund_daily
print(f"\n=== On-site Price (场内价格) ===")
try:
    # fund_daily might have close price
    fund_daily_df = pro.fund_daily(fund=fund_code, start_date=yesterday, end_date=today)
    if len(fund_daily_df) > 0:
        site_price = fund_daily_df.iloc[-1]['close']
        price_date = fund_daily_df.iloc[-1]['trade_date']
        print(f"On-site price ({price_date}): {site_price}")
    else:
        print("No daily price data available")
        site_price = None
except Exception as e:
    print(f"Error getting on-site price: {e}")
    site_price = None

# 3. Get silver futures data
print(f"\n=== Silver Futures (白银期货) ===")

# Try to get silver futures (AG is silver on SHFE)
# Main contract: AG (银)
try:
    # Get futures daily data
    # AG2106, AG2112, etc. - we need the main contract
    # Let's get the mapping first
    fut_map = pro.fut_mapping(fut_code='AG')
    print("Silver futures contracts:", fut_map)
except Exception as e:
    print(f"Error getting futures mapping: {e}")

# Try to get latest settlement for silver
try:
    # Get futures daily data - need to find the main contract
    # AG is the symbol for silver on SHFE
    # Try to get the most active contract
    fut_df = pro.fut_daily(trade_date=yesterday, fut_code='AG')
    if len(fut_df) > 0:
        # Get the main contract (usually the nearest month)
        main_contract = fut_df.iloc[0]
        print(f"Silver futures ({main_contract['ts_code']}) yesterday:")
        print(f"  昨结 (Settlement): {main_contract['pre_settle']}")
        print(f"  收盘: {main_contract['close']}")
        settlement_yesterday = main_contract['pre_settle']
    else:
        print("No silver futures data for yesterday")
        settlement_yesterday = None
except Exception as e:
    print(f"Error getting silver futures: {e}")
    settlement_yesterday = None

# Get today's average price (均价)
# We need minute data or calculate from today's data
# Let's try to get today's minute data for silver
today_avg = None
try:
    # Get today's silver futures data
    fut_today = pro.fut_daily(trade_date=today, fut_code='AG')
    if len(fut_today) > 0:
        # Calculate average from open, high, low, close or use pre_close as proxy
        today_avg = fut_today.iloc[0]['pre_close']  # This is yesterday's close = today's reference price
        print(f"Today's reference price: {today_avg}")
except Exception as e:
    print(f"Error getting today's silver: {e}")

# If we can't get today's data, we might need to scrape from web
print("\n=== Trying to get silver futures from web ===")

