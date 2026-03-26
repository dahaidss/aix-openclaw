#!/usr/bin/env python3
"""
国投白银LOF (161226) 溢价率计算 - 增强版
从东方财富获取沪银主连数据
"""
import os
import sys
import datetime
import json
import requests
import tushare as ts

# ============== 配置 ==============
FUND_CODE = '161226.SZ'  # 国投白银LOF
TUSHARE_TOKEN = os.getenv('TUSHARE_TOKEN', 'ed0e03267cffbec1de68a2afbd6f7bb823a3b037d4f4a8f335c5cf07')

# ============== 东方财富爬虫 ==============
def get_silver_main_ef():
    """
    从东方财富获取沪银主连agm数据
    页面: https://quote.eastmoney.com/qihuo/agm.html
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://quote.eastmoney.com/',
        'Accept': '*/*',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    }
    
    # 方法1: 获取实时行情 (沪银主连 AGM)
    try:
        # 东方财富期货主连的实时数据API
        url = "https://push2.eastmoney.com/api/qt/stock/get"
        params = {
            "secid": "0.AGM",  # 沪银主连
            "fields": "f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f57,f58,f59,f60,f116,f117,f118,f162,f163,f164,f165,f166,f167,f168,f169,f170,f171,f172,f173,f174,f175,f176"
        }
        resp = requests.get(url, params=params, headers=headers, timeout=8)
        data = resp.json()
        if data.get('data'):
            print("   ✓ 方法1成功: push2 API")
            return parse_ef_data(data['data'])
    except Exception as e:
        print(f"   ✗ 方法1失败: {e}")
    
    # 方法2: 使用期货主力连续合约代码 AG0
    try:
        # 先获取AG0的期货代码映射
        url = "https://push2.eastmoney.com/api/qt/ulist.np/get"
        params = {
            "fltt": "2",
            "secids": "0.AG0",
            "fields": "f2,f3,f4,f12,f13,f14"
        }
        resp = requests.get(url, params=params, headers=headers, timeout=8)
        data = resp.json()
        if data.get('data') and len(data['data']) > 0:
            print("   ✓ 方法2成功: 期货列表API")
            # 需要进一步获取详情
    except Exception as e:
        print(f"   ✗ 方法2失败: {e}")
    
    # 方法3: 获取期货历史K线 (包含昨结和均价)
    try:
        # 获取最近几天的K线数据
        end_date = datetime.datetime.now().strftime('%Y%m%d')
        start_date = (datetime.datetime.now() - datetime.timedelta(days=10)).strftime('%Y%m%d')
        
        url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
        params = {
            "secid": "0.AG0",
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
            "klt": "101",  # 日K
            "fqt": "0",    # 不复权
            "beg": start_date,
            "end": end_date,
            "_": str(int(datetime.datetime.now().timestamp() * 1000))
        }
        resp = requests.get(url, params=params, headers=headers, timeout=8)
        data = resp.json()
        if data.get('data') and data['data'].get('klines'):
            print("   ✓ 方法3成功: K线API")
            return parse_klines(data['data']['klines'])
    except Exception as e:
        print(f"   ✗ 方法3失败: {e}")
    
    return None

def parse_ef_data(data):
    """解析东方财富实时行情数据"""
    # f43=最新价, f44=涨跌幅, f45=涨跌额, f46=成交量, f47=成交额
    # f57=昨结, f58=今开, f59=最高, f60=最低
    # f169=均价, f170=前结, f171=结算, f172=持仓
    result = {}
    
    if data.get('f57'):  # 昨结
        result['yesterday_settlement'] = float(data['f57'])
    if data.get('f171'):  # 结算(今日)
        result['settlement'] = float(data['f171'])
    if data.get('f169'):  # 均价
        result['avg_price'] = float(data['f169'])
    if data.get('f43'):  # 最新价
        result['latest_price'] = float(data['f43'])
    if data.get('f59'):  # 最高
        result['high'] = float(data['f59'])
    if data.get('f60'):  # 最低
        result['low'] = float(data['f60'])
        
    return result

def parse_klines(klines):
    """解析K线数据"""
    # K线格式: "日期,开盘,收盘,最高,最低,成交量,成交额,振幅,涨跌幅,涨跌额,换手率"
    if not klines or len(klines) < 2:
        return None
    
    # 取最后一条(最新)和倒数第二条(昨日)
    latest = klines[-1].split(',')
    yesterday = klines[-2].split(',')
    
    result = {}
    
    # 昨日数据
    result['yesterday_date'] = yesterday[0]
    result['yesterday_settlement'] = float(yesterday[1])  # 昨收=昨结
    result['yesterday_close'] = float(yesterday[2])
    
    # 今日数据(最新)
    result['latest_date'] = latest[0]
    result['latest_price'] = float(latest[2])  # 收盘价
    result['high'] = float(latest[3])
    result['low'] = float(latest[4])
    
    # 计算均价 (简单用high+low)/2
    result['avg_price'] = (result['high'] + result['low']) / 2
    
    return result

# ============== Tushare备用 ==============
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
            results['yesterday_settlement'] = float(df.iloc[0]['pre_settle'])
            results['settlement_date'] = t_minus_1
    except Exception as e:
        print(f"   Tushare获取结算价失败: {e}")
    
    # 今日均价
    try:
        df = pro.fut_daily(trade_date=trade_date, fut_code='AG')
        if len(df) > 0:
            high = float(df.iloc[0]['high'])
            low = float(df.iloc[0]['low'])
            results['avg_price'] = (high + low) / 2
            results['high'] = high
            results['low'] = low
            results['latest_price'] = float(df.iloc[0]['close'])
    except Exception as e:
        print(f"   Tushare获取均价失败: {e}")
    
    return results

def get_fund_data_tushare(pro, fund_code, trade_date):
    """从Tushare获取基金数据"""
    results = {}
    
    # 获取T-1交易日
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

# ============== 计算 ==============
def calculate(fund_data, futures_data):
    """计算溢价率"""
    nav = fund_data['nav']
    price = fund_data['price']
    settlement = futures_data.get('yesterday_settlement') or futures_data.get('settlement')
    avg_price = futures_data.get('avg_price')
    
    if not all([nav, price, settlement, avg_price]):
        return None
    
    # 白银涨幅 = (今日均价 - 昨日结算) / 昨日结算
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
    pro = ts.pro_api(TUSHARE_TOKEN)
    
    trade_date = datetime.datetime.now().strftime('%Y%m%d')
    if len(sys.argv) > 1:
        trade_date = sys.argv[1]
    
    print("="*65)
    print(f"  国投白银LOF (161226) 溢价率计算")
    print(f"  日期: {trade_date}")
    print("="*65)
    
    # 获取基金数据
    print("\n📊 获取基金数据 (Tushare)...")
    fund_data = get_fund_data_tushare(pro, FUND_CODE, trade_date)
    print(f"   T-1净值: {fund_data.get('nav')} ({fund_data.get('nav_date')})")
    print(f"   场内价格: {fund_data.get('price')}")
    
    # 获取期货数据 (东方财富优先)
    print("\n🥈 获取期货数据...")
    print("   尝试从东方财富获取沪银主连(AGM)...")
    futures_data = get_silver_main_ef()
    
    if not futures_data or not futures_data.get('avg_price'):
        print("\n   东方财富不可用，使用Tushare备用...")
        futures_data = get_futures_tushare(pro, trade_date)
    
    print(f"   昨日结算: {futures_data.get('yesterday_settlement') or futures_data.get('settlement')}")
    print(f"   今日均价: {futures_data.get('avg_price')}")
    if futures_data.get('high') and futures_data.get('low'):
        print(f"   最高/最低: {futures_data.get('high')}/{futures_data.get('low')}")
    
    # 计算
    result = calculate(fund_data, futures_data)
    
    if result:
        print("\n" + "="*65)
        print("📊 计算结果")
        print("="*65)
        print(f"📈 白银涨幅: {result['change_pct']:.2f}%")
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
