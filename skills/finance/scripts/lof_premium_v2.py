#!/usr/bin/env python3
"""
国投白银LOF (161226) 溢价率计算
- 基金数据: Tushare
- 期货数据: 东方财富 (待爬虫) / Tushare (备用)
"""
import os
import sys
import datetime
import json
import requests
import tushare as ts

# ============== 配置 ==============
FUND_CODE = '161226.SZ'  # 国投白银LOF
# TOKEN = os.getenv('TUSHARE_TOKEN', 'ed0e03267cffbec1de68a2afbd6f7bb823a3b037d4f4a8f335c5cf07')

# ============== 东方财富爬虫 ==============
def get_silver_futures_ef():
    """从东方财富爬取沪银主连数据"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://quote.eastmoney.com/'
    }
    
    # 尝试获取沪银主连期货数据
    # 东方财富期货主连代码: AG0 表示沪银主连
    urls = [
        # 实时行情API
        "https://push2.eastmoney.com/api/qt/stock/get?secid=0.AG0&fields=f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f57,f58,f59,f60,f116,f117,f118,f162,f163,f164,f165,f166,f167,f168,f169,f170,f171,f172,f173,f174,f175,f176",
        # 期货日K线API
        "https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=0.AG0&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61&klt=101&fqt=0&beg=20260301&end=20260320"
    ]
    
    for url in urls:
        try:
            resp = requests.get(url, headers=headers, timeout=5)
            data = resp.json()
            if data.get('data'):
                return data['data']
        except Exception as e:
            print(f"尝试失败: {e}")
            continue
    
    return None

def get_silver_from_zhongjin():
    """从金十数据获取期货数据"""
    try:
        # 金十数据 - 期货实时数据
        url = "https://flashapi.jrj.com.cn/futures/AG0/daily"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }
        resp = requests.get(url, headers=headers, timeout=5)
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        print(f"金十数据获取失败: {e}")
    return None

# ============== Tushare数据 ==============
def get_fund_data_tushare(pro, fund_code, trade_date):
    """从Tushare获取基金数据"""
    results = {}
    
    # 1. 获取T-1交易日
    target = datetime.datetime.strptime(trade_date, '%Y%m%d')
    t_minus_1 = None
    for i in range(1, 10):
        d = (target - datetime.timedelta(days=i)).strftime('%Y%m%d')
        cal = pro.trade_cal(exch='SSE', start_date=d, end_date=d)
        if len(cal) > 0 and cal.iloc[0]['is_open'] == 1:
            t_minus_1 = d
            break
    
    results['trade_date'] = trade_date
    results['t_minus_1'] = t_minus_1
    
    # 2. 获取T-1净值
    try:
        nav = pro.fund_nav(ts_code=fund_code)
        nav = nav.sort_values('nav_date', ascending=False)
        
        # 找T-1的净值
        target_nav = nav[nav['nav_date'] == t_minus_1]
        if len(target_nav) > 0:
            results['nav'] = float(target_nav.iloc[0]['unit_nav'])
            results['nav_date'] = t_minus_1
        else:
            # 取最新的
            results['nav'] = float(nav.iloc[0]['unit_nav'])
            results['nav_date'] = nav.iloc[0]['nav_date']
    except Exception as e:
        print(f"获取净值失败: {e}")
        results['nav'] = None
    
    # 3. 获取场内价格
    try:
        # 场内基金 daily 接口
        price_df = pro.fund_daily(ts_code=fund_code, start_date=trade_date, end_date=trade_date)
        if len(price_df) > 0:
            results['price'] = float(price_df.iloc[0]['close'])
    except Exception as e:
        print(f"获取价格失败: {e}")
        results['price'] = None
    
    return results

def get_futures_tushare(pro, trade_date):
    """从Tushare获取白银期货数据"""
    results = {}
    
    # 获取T-1交易日
    target = datetime.datetime.strptime(trade_date, '%Y%m%d')
    t_minus_1 = None
    for i in range(1, 10):
        d = (target - datetime.timedelta(days=i)).strftime('%Y%m%d')
        cal = pro.trade_cal(exch='SHFE', start_date=d, end_date=d)
        if len(cal) > 0 and cal.iloc[0]['is_open'] == 1:
            t_minus_1 = d
            break
    
    # 昨日结算 (T-1)
    try:
        df = pro.fut_daily(trade_date=t_minus_1, fut_code='AG')
        if len(df) > 0:
            results['settlement'] = float(df.iloc[0]['pre_settle'])
            results['settlement_date'] = t_minus_1
    except:
        results['settlement'] = None
    
    # 今日均价 (T) - 使用日内均价
    try:
        df = pro.fut_daily(trade_date=trade_date, fut_code='AG')
        if len(df) > 0:
            high = float(df.iloc[0]['high'])
            low = float(df.iloc[0]['low'])
            results['avg_price'] = (high + low) / 2
            results['high'] = high
            results['low'] = low
    except:
        results['avg_price'] = None
    
    return results

# ============== 计算 ==============
def calculate(fund_data, futures_data):
    """计算溢价率"""
    nav = fund_data['nav']
    price = fund_data['price']
    settlement = futures_data['settlement']
    avg_price = futures_data['avg_price']
    
    if not all([nav, price, settlement, avg_price]):
        return None
    
    # 白银期货涨幅 = (今日均价 - 昨日结算) / 昨日结算
    change_pct = (avg_price - settlement) / settlement * 100
    
    # T日估值 = T-1净值 × (1 + 白银涨幅)
    est_value = nav * (1 + change_pct/100)
    
    # 溢价率 = (场内价格 - 估值) / 估值
    premium = (price - est_value) / est_value * 100
    
    return {
        'nav': nav,
        'price': price,
        'settlement': settlement,
        'avg_price': avg_price,
        'change_pct': change_pct,
        'est_value': est_value,
        'premium': premium
    }

# ============== 主函数 ==============
def main():
    pro = ts.pro_api()
    
    trade_date = datetime.datetime.now().strftime('%Y%m%d')
    if len(sys.argv) > 1:
        trade_date = sys.argv[1]
    
    print("="*60)
    print(f"  国投白银LOF (161226) 溢价率计算")
    print(f"  日期: {trade_date}")
    print("="*60)
    
    # 获取基金数据
    print("\n📊 获取基金数据 (Tushare)...")
    fund_data = get_fund_data_tushare(pro, FUND_CODE, trade_date)
    print(f"   T-1净值: {fund_data.get('nav')} ({fund_data.get('nav_date')})")
    print(f"   场内价格: {fund_data.get('price')}")
    
    # 获取期货数据 (先尝试东方财富，再尝试Tushare)
    print("\n🥈 获取期货数据...")
    
    # 尝试东方财富
    ef_data = get_silver_futures_ef()
    if ef_data:
        print("   ✓ 东方财富数据获取成功")
    else:
        print("   ✗ 东方财富无法访问，使用Tushare备用")
        ef_data = None
    
    if ef_data:
        # 解析东方财富数据
        # 这里需要根据实际返回格式解析
        pass
    
    # 使用Tushare获取期货数据作为备用/主要数据源
    futures_data = get_futures_tushare(pro, trade_date)
    print(f"   昨日结算: {futures_data.get('settlement')}")
    print(f"   今日均价: {futures_data.get('avg_price')}")
    
    # 计算
    result = calculate(fund_data, futures_data)
    
    if result:
        print("\n" + "="*60)
        print("📊 计算结果")
        print("="*60)
        print(f"📈 白银涨幅: {result['change_pct']:.2f}%")
        print(f"📊 T日估值: {result['est_value']:.4f}")
        print(f"\n💰 场内价格: {result['price']}")
        print(f"⚡ 溢价率: {result['premium']:.2f}%")
        if result['premium'] > 0:
            print("📈 溢价 (场内 > 估值)")
        else:
            print("📉 折价 (场内 < 估值)")
        print("="*60)
    else:
        print("\n⚠️ 数据不足，无法计算")

if __name__ == "__main__":
    main()
