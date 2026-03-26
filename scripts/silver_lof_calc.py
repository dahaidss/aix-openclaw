#!/usr/bin/env python3
"""
白银LOF实时估值计算器
自动获取: T-1净值, 白银昨结
手动输入: 今日均价, 场内价格
"""
import os
import sys
import datetime
import tushare as ts

# Tushare Token
TOKEN = os.getenv('TUSHARE_TOKEN', 'ed0e03267cffbec1de68a2afbd6f7bb823a3b037d4f4a8f335c5cf07')

def get_latest_trading_day(pro):
    """获取最近交易日的白银期货数据"""
    for i in range(1, 10):
        d = (datetime.datetime.now() - datetime.timedelta(days=i)).strftime('%Y%m%d')
        cal = pro.trade_cal(exch='SHFE', start_date=d, end_date=d)
        if len(cal) > 0 and cal.iloc[0]['is_open'] == 1:
            return d
    return None

def get_fund_nav(pro, fund_code):
    """获取基金净值"""
    try:
        nav = pro.fund_nav(ts_code=fund_code)
        if len(nav) > 0:
            return {
                'nav_date': nav.iloc[0]['nav_date'],
                'nav': float(nav.iloc[0]['unit_nav'])
            }
    except Exception as e:
        print(f"获取净值失败: {e}")
    return None

def get_silver_futures(pro, trade_date):
    """获取白银期货数据"""
    try:
        df = pro.fut_daily(trade_date=trade_date, fut_code='AG')
        if len(df) > 0:
            return {
                'settlement': float(df.iloc[0]['pre_settle']),
                'close': float(df.iloc[0]['close'])
            }
    except Exception as e:
        print(f"获取期货数据失败: {e}")
    return None

def calculate(T1_nav, site_price, settlement, today_avg):
    """计算溢价率"""
    change_pct = (today_avg - settlement) / settlement * 100
    est_value = T1_nav * (1 + change_pct/100)
    premium = (site_price - est_value) / est_value * 100
    
    return {
        'change_pct': change_pct,
        'est_value': est_value,
        'premium': premium
    }

def main():
    # 初始化
    pro = ts.pro_api(TOKEN)
    
    # 获取参数
    fund_code = input("基金代码 (默认161226): ").strip() or "161226.SZ"
    if not fund_code.endswith(('.SZ', '.SH', '.OF')):
        fund_code = fund_code + ".SZ"
    
    # 获取交易日
    yesterday = get_latest_trading_day(pro)
    today = datetime.datetime.now().strftime('%Y%m%d')
    
    print(f"\n交易日: {yesterday}, 今日: {today}")
    
    # 获取T-1净值
    print("\n📥 正在获取T-1净值...")
    nav_info = get_fund_nav(pro, fund_code)
    if nav_info:
        print(f"✅ T-1净值: {nav_info['nav']} ({nav_info['nav_date']})")
        T1_nav = nav_info['nav']
    else:
        print("❌ 无法获取净值，请手动输入:")
        T1_nav = float(input("T-1净值: "))
    
    # 获取白银期货昨结
    print("\n📥 正在获取白银期货数据...")
    silver = get_silver_futures(pro, yesterday)
    if silver:
        print(f"✅ 白银昨结: {silver['settlement']}")
        settlement = silver['settlement']
    else:
        print("❌ 无法获取昨结，请手动输入:")
        settlement = float(input("昨日结算价(昨结): "))
    
    # 手动输入
    print("\n" + "="*50)
    print("请手动查看数据:")
    print("  1. 东方财富 → 沪银主连 → 今日均价(黄色均线)")
    print("  2. 集思录/券商app → 基金161226 → 场内价格")
    print("="*50)
    
    today_avg = float(input("\n今日白银期货均价: "))
    site_price = float(input("场内价格(现价): "))
    
    # 计算
    result = calculate(T1_nav, site_price, settlement, today_avg)
    
    # 输出
    print("\n" + "="*60)
    print("📊 计算结果")
    print("="*60)
    print(f"基金代码: {fund_code}")
    print(f"T-1净值:   {T1_nav}")
    print(f"昨日结算:  {settlement}")
    print(f"今日均价:  {today_avg}")
    print(f"场内价格:  {site_price}")
    print("-"*60)
    print(f"📈 白银涨幅: {result['change_pct']:.2f}%")
    print(f"📊 T日估值: {result['est_value']:.4f}")
    print(f"⚡ 溢价率:  {result['premium']:.2f}%")
    if result['premium'] > 0:
        print("📈 溢价 (场内 > 估值)")
    else:
        print("📉 折价 (场内 < 估值)")
    print("="*60)

if __name__ == "__main__":
    main()
