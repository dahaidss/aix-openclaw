#!/usr/bin/env python3
"""
白银LOF估值工具 v2
需要手动输入: 场内价格、昨结、均价
自动获取: T-1净值
"""
import os
import sys

def get_fund_nav(code):
    """获取T-1基金净值"""
    token = os.getenv("TUSHARE_TOKEN")
    if not token:
        print("错误: 请设置 TUSHARE_TOKEN 环境变量")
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
        print(f"获取净值失败: {e}")
    return None

def calculate(基金代码, T1净值, 场内价格, 昨结, 今日均价):
    """计算估值"""
    if not all([T1净值, 场内价格, 昨结, 今日均价]):
        print("错误: 所有参数都需要提供")
        return
    
    # T日涨幅预估 = (今日均价 - 昨结) / 昨结
    涨幅 = (今日均价 - 昨结) / 昨结 * 100
    
    # T日估值 = T-1净值 × (1 + 涨幅)
    估值 = T1净值 * (1 + 涨幅/100)
    
    # 溢价率 = (场内价格 - 估值) / 估值 × 100
    溢价 = (场内价格 - 估值) / 估值 * 100
    
    print(f"\n{'='*50}")
    print(f"基金代码: {基金代码}")
    print(f"T-1净值: {T1净值}")
    print(f"昨结: {昨结}")
    print(f"今日均价: {今日均价}")
    print(f"场内价格: {场内价格}")
    print(f"\n{'='*50}")
    print(f"📈 白银期货涨幅: {涨幅:.2f}%")
    print(f"📊 T日估值: {估值:.4f}")
    print(f"💰 场内价格: {场内价格:.4f}")
    print(f"⚡ 溢价率: {溢价:.2f}%")
    print(f"{'='*50}")

def main():
    code = "161226"
    print("="*50)
    print("   白银LOF实时估值计算器")
    print("="*50)
    
    # 自动获取T-1净值
    print("\n正在获取T-1净值...")
    nav = get_fund_nav(code)
    if nav:
        print(f"✅ T-1净值: {nav['nav']} (日期: {nav['nav_date']})")
        T1净值 = nav['nav']
    else:
        print("❌ 无法获取T-1净值，请手动输入:")
        T1净值 = float(input("T-1净值: "))
    
    print("\n请手动查看东方财富→沪银主连:")
    昨结 = float(input("昨日结算价(昨结): "))
    今日均价 = float(input("今日均价(黄色均线): "))
    
    print("\n请查看集思录 https://www.jisilu.cn/data/lof/detail/161226")
    场内价格 = float(input("场内价格(现价): "))
    
    calculate(code, T1净值, 场内价格, 昨结, 今日均价)

if __name__ == "__main__":
    main()
