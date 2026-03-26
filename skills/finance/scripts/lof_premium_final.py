#!/usr/bin/env python3
"""
国投白银LOF (161226) 溢价率计算
====================================
【重要】2026-03-24 更新
涨幅: 用 (high+low)/2 (原逻辑)
溢价率: 用集思录逻辑
====================================
"""
import os
import sys
import datetime
import tushare as ts

# ============== 配置 ==============
FUND_CODE = '161226.SZ'  # 国投白银LOF
FUT_CODE = 'AG2606.SHF'  # 沪银2606
TUSHARE_TOKEN = os.getenv('TUSHARE_TOKEN', 'ed0e03267cffbec1de68a2afbd6f7bb823a3b037d4f4a8f335c5cf07')

# ============== 获取交易日 ==============
def get_t_minus_1(pro, trade_date):
    """获取T-1交易日"""
    target = datetime.datetime.strptime(trade_date, '%Y%m%d')
    for i in range(1, 10):
        d = (target - datetime.timedelta(days=i)).strftime('%Y%m%d')
        cal = pro.trade_cal(exch='SSE', start_date=d, end_date=d)
        if len(cal) > 0 and cal.iloc[0]['is_open'] == 1:
            return d
    return None

# ============== 基金数据 ==============
def get_fund_data(pro, fund_code, trade_date):
    """获取基金净值和场内价格"""
    results = {}
    
    # 获取T-1
    t_minus_1 = get_t_minus_1(pro, trade_date)
    results['t_minus_1'] = t_minus_1
    
    # 获取T-1净值
    try:
        nav = pro.fund_nav(ts_code=fund_code)
        nav = nav.sort_values('nav_date', ascending=False)
        target_nav = nav[nav['nav_date'] == t_minus_1]
        if len(target_nav) > 0:
            results['nav'] = float(target_nav.iloc[0]['unit_nav'])
            results['nav_date'] = t_minus_1
        else:
            results['nav'] = float(nav.iloc[0]['unit_nav'])
            results['nav_date'] = nav.iloc[0]['nav_date']
    except Exception as e:
        print(f"   获取净值失败: {e}")
        results['nav'] = None
    
    # 获取场内价格
    try:
        price_df = pro.fund_daily(ts_code=fund_code, start_date=trade_date, end_date=trade_date)
        if len(price_df) > 0:
            results['price'] = float(price_df.iloc[0]['close'])
    except Exception as e:
        print(f"   获取价格失败: {e}")
        results['price'] = None
    
    return results

# ============== 期货数据 ==============
def get_futures_data(pro, trade_date):
    """
    获取沪银2606期货数据
    【涨幅】用 (high+low)/2
    """
    results = {}
    
    try:
        df = pro.fut_daily(trade_date=trade_date)
        ag = df[df['ts_code'] == FUT_CODE]
        
        if len(ag) > 0:
            r = ag.iloc[0]
            results['pre_settle'] = float(r['pre_settle'])  # 昨日结算
            results['high'] = float(r['high'])
            results['low'] = float(r['low'])
            results['close'] = float(r['close'])
            results['ts_code'] = FUT_CODE
            
            # 涨幅 = ((high+low)/2 - 昨日结算) / 昨日结算
            avg_price = (results['high'] + results['low']) / 2
            results['avg_price'] = avg_price
            change_pct = (avg_price - results['pre_settle']) / results['pre_settle'] * 100
            results['change_pct'] = change_pct
    except Exception as e:
        print(f"   获取期货数据失败: {e}")
    
    return results

# ============== 计算溢价率 ==============
def calculate(fund_data, futures_data):
    """
    计算溢价率
    公式：
    - 涨幅 = ((high+low)/2 - 昨日结算) / 昨日结算
    - T日估值 = T-1净值 × (1 + 涨幅)
    - 溢价率 = (场内价格 - T日估值) / T日估值
    """
    nav = fund_data['nav']
    price = fund_data['price']
    pre_settle = futures_data.get('pre_settle')
    avg_price = futures_data.get('avg_price')
    change_pct = futures_data.get('change_pct')
    
    if not all([nav, price, pre_settle, avg_price]):
        return None
    
    # T日估值 = T-1净值 × (1 + 涨幅)
    est_value = nav * (1 + change_pct/100)
    
    # 溢价率 = (场内价格 - T日估值) / T日估值
    premium = (price - est_value) / est_value * 100
    
    return {
        'nav': nav,
        'price': price,
        'pre_settle': pre_settle,
        'avg_price': avg_price,
        'change_pct': change_pct,
        'est_value': est_value,
        'premium': premium
    }

# ============== 主函数 ==============
def main():
    pro = ts.pro_api(TUSHARE_TOKEN)
    
    trade_date = datetime.datetime.now().strftime('%Y%m%d')
    if len(sys.argv) > 1:
        trade_date = sys.argv[1]
    
    print("="*65)
    print(f"  国投白银LOF (161226) 溢价率计算")
    print(f"  日期: {trade_date}")
    print("="*65)
    
    # 获取基金数据
    print("\n📊 获取基金数据...")
    fund_data = get_fund_data(pro, FUND_CODE, trade_date)
    print(f"   T-1净值: {fund_data.get('nav')} ({fund_data.get('nav_date')})")
    print(f"   场内价格: {fund_data.get('price')}")
    
    # 获取期货数据
    print(f"\n🥈 获取期货数据 ({FUT_CODE})...")
    futures_data = get_futures_data(pro, trade_date)
    
    if futures_data.get('pre_settle'):
        print(f"   昨日结算(pre_settle): {futures_data.get('pre_settle')}")
        print(f"   (high+low)/2: {futures_data.get('avg_price')}")
        print(f"   涨幅: {futures_data.get('change_pct'):+.2f}%")
    else:
        print("   ⚠️ 无法获取期货数据")
    
    # 计算
    result = calculate(fund_data, futures_data)
    
    if result:
        print("\n" + "="*65)
        print("📊 计算结果")
        print("="*65)
        print(f"📈 涨幅: {result['change_pct']:+.2f}%")
        print(f"📊 T日估值: {result['est_value']:.4f}")
        print(f"\n💰 场内价格: {result['price']}")
        print(f"⚡ 溢价率: {result['premium']:.2f}%")
        if result['premium'] > 0:
            print("📈 溢价 (场内 > 估值)")
        else:
            print("📉 折价 (场内 < 估值)")
        print("="*65)
    else:
        print("\n⚠️ 数据不足，无法计算")
        print(f"基金数据: {fund_data}")
        print(f"期货数据: {futures_data}")

if __name__ == "__main__":
    main()
