#!/usr/bin/env python3
"""
财源滚滚 - LOF基金溢价率计算工具
支持计算任意LOF基金的溢价率
"""
import os
import sys
import datetime
import tushare as ts

# Tushare Token
TOKEN = os.getenv('TUSHARE_TOKEN', 'ed0e03267cffbec1de68a2afbd6f7bb823a3b037d4f4a8f335c5cf07')

def get_latest_trading_day(pro, days_ago=1):
    """获取最近交易日的白银期货数据"""
    for i in range(1, days_ago + 10):
        d = (datetime.datetime.now() - datetime.timedelta(days=i)).strftime('%Y%m%d')
        cal = pro.trade_cal(exch='SHFE', start_date=d, end_date=d)
        if len(cal) > 0 and cal.iloc[0]['is_open'] == 1:
            return d
    return None

def get_t_minus_1(pro, target_date):
    """获取T-1交易日"""
    target = datetime.datetime.strptime(target_date, '%Y%m%d')
    for i in range(1, 10):
        d = (target - datetime.timedelta(days=i)).strftime('%Y%m%d')
        cal = pro.trade_cal(exch='SHFE', start_date=d, end_date=d)
        if len(cal) > 0 and cal.iloc[0]['is_open'] == 1:
            return d
    return None

def get_fund_nav(pro, fund_code, nav_date):
    """获取基金净值"""
    try:
        nav = pro.fund_nav(ts_code=fund_code)
        nav = nav.sort_values('nav_date', ascending=False)
        target_nav = nav[nav['nav_date'] == nav_date]
        if len(target_nav) > 0:
            return {
                'nav_date': nav_date,
                'nav': float(target_nav.iloc[0]['unit_nav'])
            }
        else:
            # Get latest nav before target date
            nav_before = nav[nav['nav_date'] < nav_date]
            if len(nav_before) > 0:
                return {
                    'nav_date': nav_before.iloc[0]['nav_date'],
                    'nav': float(nav_before.iloc[0]['unit_nav'])
                }
    except Exception as e:
        print(f"获取净值失败: {e}")
    return None

def get_fund_price(pro, fund_code, trade_date):
    """获取场内价格"""
    try:
        price = pro.fund_daily(ts_code=fund_code, start_date=trade_date, end_date=trade_date)
        if len(price) > 0:
            return {
                'trade_date': trade_date,
                'price': float(price.iloc[0]['close'])
            }
    except Exception as e:
        print(f"获取价格失败: {e}")
    return None

def get_silver_futures(pro, trade_date):
    """获取白银期货数据"""
    try:
        df = pro.fut_daily(trade_date=trade_date, fut_code='AG')
        if len(df) > 0:
            return {
                'settlement': float(df.iloc[0]['pre_settle']),
                'close': float(df.iloc[0]['close']),
                'high': float(df.iloc[0]['high']),
                'low': float(df.iloc[0]['low']),
                'avg_price': (float(df.iloc[0]['high']) + float(df.iloc[0]['low'])) / 2
            }
    except Exception as e:
        print(f"获取期货数据失败: {e}")
    return None

def calculate_premium(nav_yesterday, site_price, settlement, today_avg):
    """计算溢价率"""
    change_pct = (today_avg - settlement) / settlement * 100
    est_value = nav_yesterday * (1 + change_pct/100)
    premium = (site_price - est_value) / est_value * 100
    
    return {
        'change_pct': change_pct,
        'est_value': est_value,
        'premium': premium
    }

def calculate_lof_premium(fund_code='161226.SZ', trade_date=None):
    """计算LOF溢价率"""
    # 初始化
    pro = ts.pro_api(TOKEN)
    
    # 处理日期
    if trade_date is None:
        trade_date = datetime.datetime.now().strftime('%Y%m%d')
    
    # 获取T-1
    t_minus_1 = get_t_minus_1(pro, trade_date)
    
    print("="*60)
    print(f"  LOF溢价率计算 - {fund_code} - {trade_date}")
    print("="*60)
    print(f"交易日: {trade_date}, T-1: {t_minus_1}\n")
    
    # 1. 获取T-1净值
    print("📊 获取T-1净值...")
    nav_info = get_fund_nav(pro, fund_code, t_minus_1)
    if nav_info:
        print(f"   T-1净值: {nav_info['nav']} ({nav_info['nav_date']})")
        nav_yesterday = nav_info['nav']
    else:
        print("   ❌ 无法获取净值")
        return None
    
    # 2. 获取场内价格
    print("\n💰 获取场内价格...")
    price_info = get_fund_price(pro, fund_code, trade_date)
    if price_info:
        print(f"   场内价格: {price_info['price']} ({price_info['trade_date']})")
        site_price = price_info['price']
    else:
        print("   ❌ 无法获取场内价格")
        site_price = None
    
    # 3. 获取白银期货数据
    print("\n🥈 获取白银期货数据...")
    silver_t1 = get_silver_futures(pro, t_minus_1)
    silver_t = get_silver_futures(pro, trade_date)
    
    if silver_t1:
        settlement = silver_t1['settlement']
        print(f"   昨日结算({t_minus_1}): {settlement}")
    else:
        settlement = None
        
    if silver_t:
        today_avg = silver_t['avg_price']
        high = silver_t['high']
        low = silver_t['low']
        print(f"   今日均价({trade_date}): {today_avg} (high:{high} low:{low})")
    else:
        today_avg = None
    
    # 4. 计算
    if nav_yesterday and settlement and today_avg:
        result = calculate_premium(nav_yesterday, site_price, settlement, today_avg)
        
        print("\n" + "="*60)
        print("📊 计算结果")
        print("="*60)
        print(f"📈 白银涨幅: {result['change_pct']:.2f}%")
        print(f"📊 T日估值: {result['est_value']:.4f}")
        
        if site_price:
            print(f"\n💰 场内价格: {site_price}")
            print(f"⚡ 溢价率: {result['premium']:.2f}%")
            if result['premium'] > 0:
                print("📈 溢价 (场内 > 估值)")
            else:
                print("📉 折价 (场内 < 估值)")
        else:
            print("\n⚠️ 缺少场内价格，无法计算溢价率")
        
        print("="*60)
        return result
    else:
        print("\n⚠️ 数据不足，无法计算")
        return None

def main():
    fund_code = '161226.SZ'
    trade_date = None
    
    # 命令行参数
    if len(sys.argv) > 1:
        fund_code = sys.argv[1]
        if not fund_code.endswith(('.SZ', '.SH', '.OF')):
            fund_code = fund_code + ".SZ"
    
    if len(sys.argv) > 2:
        trade_date = sys.argv[2]
    
    calculate_lof_premium(fund_code, trade_date)

if __name__ == "__main__":
    main()
