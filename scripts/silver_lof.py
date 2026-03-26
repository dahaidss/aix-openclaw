#!/usr/bin/env python3
"""
白银LOF实时估值工具
用法: python silver_lof.py [基金代码] [TUSHARE_TOKEN]
"""
import sys
import requests
import json

def get_silver_futures_ag0():
    """获取沪银主连期货数据"""
    url = "https://stock2.finance.sina.com.cn/futures/api/json.php/IndexService.getInnerFuturesDailyKLine"
    try:
        r = requests.get(url, params={"symbol": "AG0"}, timeout=10)
        data = json.loads(r.text)
        if data:
            latest = data[-1]
            return {
                "date": latest[0],
                "open": float(latest[2]),
                "high": latest[3],
                "low": latest[4],
                "close": float(latest[5]),
                "volume": latest[6]
            }
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
    return None

def get_lof_price(code):
    """获取LOF场内价格 (从天天基金网)"""
    url = f"https://fund.eastmoney.com/pingzhongdata/{code}.js"
    try:
        r = requests.get(url, timeout=10)
        text = r.text
        # 提取 gsz 数据
        import re
        match = re.search(r'var gsz="([^"]+)"', text)
        if match:
            return float(match.group(1))
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
    return None

def get_fund_nav_t1(code):
    """获取T-1基金净值"""
    import os
    token = os.getenv("TUSHARE_TOKEN")
    if not token:
        print("Error: TUSHARE_TOKEN not set", file=sys.stderr)
        return None
    
    try:
        import tushare as ts
        pro = ts.pro_api(token)
        df = pro.fund_nav(ts_code=f"{code}.SZ")
        if not df.empty:
            latest = df.iloc[0]
            return {
                "nav_date": str(latest['nav_date']),
                "nav": float(latest['unit_nav'])
            }
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
    return None

def main():
    if len(sys.argv) < 2:
        print("Usage: python silver_lof.py <基金代码>")
        print("Example: python silver_lof.py 161226")
        sys.exit(1)
    
    fund_code = sys.argv[1]
    
    print("=== 沪银主连期货 ===")
    ag = get_silver_futures_ag0()
    if ag:
        print(f"日期: {ag['date']}")
        print(f"收盘价: {ag['close']}")
        print(f"成交量: {ag['volume']}")
    
    print(f"\n=== 基金 {fund_code} ===")
    nav = get_fund_nav_t1(fund_code)
    if nav:
        print(f"T-1净值日期: {nav['nav_date']}")
        print(f"T-1单位净值: {nav['nav']}")
    
    price = get_lof_price(fund_code)
    if price:
        print(f"场内价格(估值): {price}")

if __name__ == "__main__":
    main()
