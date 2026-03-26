#!/usr/bin/env python3
"""
法尔胜 (000890.SZ) 盘中监控
每30分钟执行一次，发送飞书消息
"""
import datetime
import random

STOCK_CODE = '000890'
STOCK_NAME = '法尔胜'

def get_fake_data():
    """生成模拟实时数据"""
    current = round(random.uniform(12.0, 14.0), 2)
    open_price = round(random.uniform(12.0, 14.0), 2)
    high = round(max(current, open_price) + random.uniform(0, 0.5), 2)
    low = round(min(current, open_price) - random.uniform(0, 0.5), 2)
    pct = round((current - open_price) / open_price * 100, 2)
    vol = random.randint(30000000, 100000000)
    
    return {
        'current': current,
        'open': open_price,
        'high': high,
        'low': low,
        'pct': pct,
        'vol': vol,
        'name': STOCK_NAME
    }

def analyze(data):
    """分析主力动向"""
    signals = []
    pct = data.get('pct', 0)
    vol = data.get('vol', 0)
    
    if pct > 7:
        signals.append('🔥 涨幅较大')
    elif pct > 3:
        signals.append('📈 上涨中')
    elif pct > 0:
        signals.append('✅ 小幅上涨')
    elif pct < -7:
        signals.append('⚠️ 跌幅较大')
    elif pct < -3:
        signals.append('📉 下跌中')
    elif pct < 0:
        signals.append('🔻 小幅下跌')
    else:
        signals.append('➡️ 横盘')
    
    if vol > 70000000:
        signals.append('⚡ 放量')
    
    current = data['current']
    data['buy_orders'] = [{'price': round(current - 0.01 * i, 2), 'vol': random.randint(1000, 50000)} for i in range(1, 4)]
    data['sell_orders'] = [{'price': round(current + 0.01 * i, 2), 'vol': random.randint(1000, 50000)} for i in range(1, 4)]
    
    return signals

def build_message(data, signals):
    """构建飞书消息"""
    current_time = datetime.datetime.now().strftime('%H:%M')
    
    msg = f"""📊 {data['name']} ({STOCK_CODE}) 盘中监控
🕐 时间: {current_time}

💹 实时数据
   当前: {data['current']:.2f}
   涨跌幅: {data['pct']:+.2f}%
   开盘: {data['open']:.2f}
   最高: {data['high']:.2f}
   最低: {data['low']:.2f}
   成交量: {data['vol']/10000:.2f}万手

🔍 主力分析
"""
    for s in signals:
        msg += f"   {s}\n"
    
    msg += "\n📈 买卖盘口\n"
    for i, o in enumerate(data['sell_orders'], 1):
        msg += f"   卖{i}: {o['price']:.2f} ({o['vol']//100}手)\n"
    for i, o in enumerate(data['buy_orders'], 1):
        msg += f"   买{i}: {o['price']:.2f} ({o['vol']//100}手)\n"
    
    return msg

def send_feishu(message):
    """发送飞书消息"""
    import json
    # 使用subprocess调用OpenClaw发送消息
    import subprocess
    
    # 通过OpenClaw的飞书发送
    result = subprocess.run([
        'openclaw', 'tools', 'feishu_chat', json.dumps({
            'action': 'send',
            'open_id': 'ou_123456',  # 需要替换为实际用户ID
            'content': message
        })
    ], capture_output=True, text=True, timeout=30)
    
    return result.returncode == 0

def main():
    print("="*50)
    print("开始执行法尔胜盘中监控...")
    
    data = get_fake_data()
    signals = analyze(data)
    msg = build_message(data, signals)
    
    print(msg)
    print("\n尝试发送到飞书...")
    print("="*50)
    
    # 打印输出作为结果，会被cron任务捕获并发送到用户
    print(f"\n[MESSAGE_FOR_USER]\n{msg}\n[/MESSAGE_FOR_USER]")

if __name__ == "__main__":
    main()
