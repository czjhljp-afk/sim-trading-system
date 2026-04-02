#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模拟炒股交易系统
用法:
  python sim_trade.py buy 股票代码 数量 [价格]
  python sim_trade.py sell 股票代码 数量 [价格]
  python sim_trade.py position
  python sim_trade.py history [股票代码]
  python sim_trade.py summary
  python sim_trade.py deposit 金额
  python sim_trade.py withdraw 金额
  
  # 美股交易
  python sim_trade.py buy AAPL 10 --us
  python sim_trade.py position --us
  
手续费标准 (A股):
  佣金: 万分之2.5 (0.025%), 最低5元
  印花税: 卖出时收取千分之1 (0.1%), 买入不收取
  过户费: 万分之0.1 (0.001%), 买卖都收取
"""

import json
import sys
import os
from datetime import datetime
import akshare as ak
import pandas as pd

# 手续费配置 (A股)
COMMISSION_RATE = 0.00025    # 佣金万分之2.5
COMMISSION_MIN = 5.0        # 佣金最低5元
STAMP_TAX_RATE = 0.001      # 印花税千分之1 (仅卖出)
TRANSFER_FEE_RATE = 0.00001 # 过户费万分之0.1 (买卖都收)

# 处理--us参数，提前移除
is_us_market = '--us' in sys.argv or '--美股' in sys.argv
sys.argv = [arg for arg in sys.argv if arg not in ('--us', '--美股')]

# 数据文件路径
if is_us_market:
    DATA_FILE = os.path.expanduser("~/.openclaw/workspace/sim_trade_data_us.json")
else:
    DATA_FILE = os.path.expanduser("~/.openclaw/workspace/sim_trade_data.json")


def load_data():
    """加载交易数据"""
    if not os.path.exists(DATA_FILE):
        return {"trades": [], "cash": 0}
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_data(data):
    """保存交易数据"""
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_current_price(code):
    """获取当前价格，支持A股/ETF/美股
    优先短代码(6位)判断为A股/ETF，否则判断为美股
    """
    # 如果是美股账户，直接查美股，跳过A股/ETF
    if not is_us_market:
        # A股账户，6位数字先查ETF再查A股
        if len(code) == 6 and code.isdigit():
            # 先查ETF - 同花顺数据源，一次获取完成
            try:
                df_etf = ak.fund_etf_spot_ths()
                etf = df_etf[df_etf['基金代码'] == code]
                if not etf.empty:
                    return round(float(etf.iloc[0]['最新-单位净值']), 4)
            except Exception as e:
                pass
            
            # 再查A股
            try:
                df_stock = ak.stock_zh_a_spot()
                stock = df_stock[df_stock['代码'].str.endswith(code)]
                if not stock.empty:
                    return round(float(stock.iloc[0]['最新价']), 2)
            except Exception as e:
                pass
    
    # 美股，字母或更长代码，用单个查询接口不需要拉全部
    try:
        price = ak.stock_us_spot_price(symbol=code)
        if price is not None and price > 0:
            return round(float(price), 2)
    except Exception as e:
        pass
    
    return None


def calculate_fees(total_amount, is_buy):
    """计算手续费
    对于A股:
    - 买入: 佣金 + 过户费
    - 卖出: 佣金 + 过户费 + 印花税
    """
    if is_us_market:
        # 美股简单处理，佣金固定$5每笔
        return 5.0 / 1 if is_us_market else 0  # 这里汇率简化处理
    
    commission = total_amount * COMMISSION_RATE
    if commission < COMMISSION_MIN:
        commission = COMMISSION_MIN
    
    transfer_fee = total_amount * TRANSFER_FEE_RATE
    
    if is_buy:
        total_fees = commission + transfer_fee
    else:
        stamp_tax = total_amount * STAMP_TAX_RATE
        total_fees = commission + transfer_fee + stamp_tax
    
    return round(total_fees, 4)


def calculate_position(trades):
    """计算当前持仓"""
    position = {}
    
    for trade in trades:
        code = trade['code']
        name = trade.get('name', code)
        qty = trade['quantity']
        price = trade['price']
        amount = qty * price
        # 买入总成本包含手续费，卖出总成本扣除手续费
        if trade['type'] == 'buy':
            total_cost = amount + trade.get('fees', 0)
        else:
            total_cost = -amount + trade.get('fees', 0)
        
        if trade['type'] == 'buy':
            if code not in position:
                position[code] = {
                    'name': name,
                    'quantity': 0,
                    'total_cost': 0,
                }
            position[code]['quantity'] += qty
            position[code]['total_cost'] += total_cost
        elif trade['type'] == 'sell':
            if code in position:
                # 平均成本法，卖出后剩余成本按比例减少
                sell_ratio = qty / position[code]['quantity']
                position[code]['total_cost'] += total_cost * sell_ratio
                position[code]['quantity'] -= qty
                if position[code]['quantity'] <= 0:
                    del position[code]
    
    # 计算平均成本
    for code in position:
        pos = position[code]
        pos['avg_cost'] = pos['total_cost'] / pos['quantity'] if pos['quantity'] > 0 else 0
    
    return position


def show_position():
    """显示当前持仓"""
    data = load_data()
    trades = data['trades']
    position = calculate_position(trades)
    
    if not position:
        print("当前没有持仓")
        return
    
    print("\n===== 当前持仓 =====\n")
    
    # 获取当前价格计算收益
    total_cost = 0
    total_value = 0
    
    result_lines = []
    for code, pos in position.items():
        current_price = get_current_price(code)
        if current_price is None:
            current_price = pos['avg_cost']
            pnl = 0
            pnl_pct = 0
        else:
            pnl = (current_price - pos['avg_cost']) * pos['quantity']
            pnl_pct = (current_price - pos['avg_cost']) / pos['avg_cost'] * 100
        
        market_value = current_price * pos['quantity']
        cost = pos['total_cost']
        
        total_cost += cost
        total_value += market_value
        
        result_lines.append({
            'name': pos['name'],
            'code': code,
            'quantity': pos['quantity'],
            'avg_cost': pos['avg_cost'],
            'current_price': current_price,
            'market_value': market_value,
            'pnl': pnl,
            'pnl_pct': pnl_pct
        })
    
    # 打印表格
    for line in result_lines:
        print(f"===== {line['name']}({line['code']}) =====")
        print(f"持仓数量: {line['quantity']} 股")
        print(f"平均成本: {line['avg_cost']:.4f} 元")
        print(f"当前价格: {line['current_price']:.4f} 元")
        print(f"当前市值: {line['market_value']:.2f} 元")
        pnl_sign = "+" if line['pnl'] >= 0 else ""
        print(f"浮动收益: {pnl_sign}{line['pnl']:.2f} 元 ({pnl_sign}{line['pnl_pct']:.2f}%)")
        print()
    
    if total_cost > 0:
        total_pnl = total_value - total_cost
        total_pnl_pct = (total_pnl / total_cost) * 100
        pnl_sign = "+" if total_pnl >= 0 else ""
        print(f"===== 合计 =====")
        print(f"总成本: {total_cost:.2f} 元")
        print(f"总市值: {total_value:.2f} 元")
        print(f"总收益: {pnl_sign}{total_pnl:.2f} 元 ({pnl_sign}{total_pnl_pct:.2f}%)")
        print()


def buy_stock(code, quantity, price=None, name=None):
    """买入股票"""
    if price is None:
        price = get_current_price(code)
        if price is None:
            print(f"❌ 无法获取 {code} 当前价格，请手动指定价格")
            return False
    
    quantity = int(quantity)
    price = float(price)
    total = price * quantity
    
    # 计算手续费
    fees = calculate_fees(total, is_buy=True)
    total_cost = total + fees
    
    # 获取名称
    if name is None:
        try:
            if not is_us_market:
                df_etf = ak.fund_etf_spot_ths()
                etf = df_etf[df_etf['基金代码'] == code]
                if not etf.empty:
                    name = etf.iloc[0]['基金名称']
                else:
                    df_stock = ak.stock_zh_a_spot()
                    stock = df_stock[df_stock['代码'].str.endswith(code)]
                    if not stock.empty:
                        name = stock.iloc[0]['名称']
        except:
            name = code
        if not name:
            name = code
    
    data = load_data()
    trade = {
        "id": len(data['trades']) + 1,
        "type": "buy",
        "code": code,
        "name": name,
        "quantity": quantity,
        "price": price,
        "total": total,
        "fees": fees,
        "datetime": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    data['trades'].append(trade)
    data['cash'] -= total_cost
    save_data(data)
    
    print(f"✅ 买入成功: {name}({code}) {quantity} 股 @ {price:.4f} 元")
    print(f"   成交金额: {total:.2f} 元")
    print(f"   手续费: {fees:.2f} 元")
    print(f"   总支出: {total_cost:.2f} 元")
    print(f"   时间: {trade['datetime']}")
    return True


def sell_stock(code, quantity, price=None):
    """卖出股票"""
    quantity = int(quantity)
    position = calculate_position(load_data()['trades'])
    
    if code not in position:
        print(f"❌ 你没有持有 {code}")
        return False
    
    if position[code]['quantity'] < quantity:
        print(f"❌ 持仓不足，当前持有 {position[code]['quantity']} 股，要卖出 {quantity} 股")
        return False
    
    if price is None:
        price = get_current_price(code)
        if price is None:
            print(f"❌ 无法获取 {code} 当前价格，请手动指定价格")
            return False
    
    price = float(price)
    total = price * quantity
    
    # 计算手续费 (卖出包含印花税)
    fees = calculate_fees(total, is_buy=False)
    total_received = total - fees
    
    data = load_data()
    # 获取名称
    name = position[code]['name']
    trade = {
        "id": len(data['trades']) + 1,
        "type": "sell",
        "code": code,
        "name": name,
        "quantity": quantity,
        "price": price,
        "total": total,
        "fees": fees,
        "datetime": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    data['trades'].append(trade)
    data['cash'] += total_received
    save_data(data)
    
    print(f"✅ 卖出成功: {name}({code}) {quantity} 股 @ {price:.4f} 元")
    print(f"   成交金额: {total:.2f} 元")
    print(f"   手续费+印花税: {fees:.2f} 元")
    print(f"   实际到账: {total_received:.2f} 元")
    print(f"   时间: {trade['datetime']}")
    return True


def show_history(code_filter=None):
    """显示交易历史"""
    data = load_data()
    trades = data['trades']
    
    if not trades:
        print("暂无交易记录")
        return
    
    print("\n===== 交易历史 =====\n")
    
    if code_filter:
        trades = [t for t in trades if t['code'] == code_filter]
        if not trades:
            print(f"没有找到 {code_filter} 的交易记录")
            return
    
    for trade in reversed(trades[-20:]):  # 显示最近20条
        type_name = "买入" if trade['type'] == 'buy' else "卖出"
        fees = trade.get('fees', 0)
        print(f"[{trade['datetime']}] {type_name} {trade['name']}({trade['code']}) {trade['quantity']} 股 @ {trade['price']:.4f}")
        print(f"   成交金额: {trade['total']:.2f} 元")
        if fees > 0:
            print(f"   手续费: {fees:.2f} 元")
    
    if len(trades) > 20:
        print(f"\n... 仅显示最近 20 条，共 {len(trades)} 条交易")


def show_summary():
    """显示总览"""
    data = load_data()
    trades = data['trades']
    position = calculate_position(trades)
    
    print("\n===== 账户总览 =====\n")
    
    # 当前现金
    print(f"可用现金: {data['cash']:.2f} 元")
    
    # 持仓市值
    total_market_value = 0
    for code, pos in position.items():
        current_price = get_current_price(code)
        if current_price is None:
            current_price = pos['avg_cost']
        total_market_value += current_price * pos['quantity']
    
    print(f"持仓市值: {total_market_value:.2f} 元")
    
    # 总资产
    total_asset = data['cash'] + total_market_value
    print(f"总资产: {total_asset:.2f} 元")
    
    # 持仓统计
    print(f"\n当前持仓: {len(position)} 只股票")
    if len(position) > 0:
        print("-" * 40)
        for code, pos in position.items():
            print(f"  {pos['name']}({code}): {pos['quantity']} 股")
    
    print()


def deposit(amount):
    """存款"""
    data = load_data()
    amount = float(amount)
    data['cash'] += amount
    save_data(data)
    print(f"✅ 存款成功: +{amount:.2f} 元")
    print(f"   当前可用现金: {data['cash']:.2f} 元")


def withdraw(amount):
    """取款"""
    data = load_data()
    amount = float(amount)
    if data['cash'] < amount:
        print(f"❌ 余额不足，当前可用现金: {data['cash']:.2f} 元，需要取出 {amount:.2f} 元")
        return False
    data['cash'] -= amount
    save_data(data)
    print(f"✅ 取款成功: -{amount:.2f} 元")
    print(f"   当前可用现金: {data['cash']:.2f} 元")
    return True


def scan_market():
    """扫描市场行情，获取大盘指数、涨跌幅排行、热门板块"""
    from datetime import datetime
    
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\n===== {now} 市场扫描 =====\n")
    print("正在获取数据，请稍候...")
    
    # 1. 大盘指数
    print("\n【大盘指数】")
    try:
        # 尝试获取上证指数等大盘指数
        indices = [
            ('000001', '上证指数'),
            ('399001', '深证成指'),
            ('399006', '创业板指'),
        ]
        for code, name in indices:
            try:
                # 尝试用不同接口获取
                df = ak.stock_zh_index_daily(symbol=f"sh{code}")
                if not df.empty:
                    latest = df.iloc[-1]
                    price = latest['close']
                    prev = df.iloc[-2]['close']
                    change = (price - prev) / prev * 100
                    sign = "+" if change >= 0 else ""
                    print(f"  {name}: {price:.2f} ({sign}{change:.2f}%)")
            except:
                pass
    except Exception as e:
        print(f"  获取失败: {e}")
    
    # 2. 涨跌幅排行
    print("\n【涨幅榜 Top 10】")
    try:
        df = ak.stock_zh_a_spot()
        df_up = df[df['涨跌幅'] > 0].sort_values('涨跌幅', ascending=False).head(10)
        for i, row in df_up.iterrows():
            name = row['名称']
            code = row['代码']
            change = row['涨跌幅']
            price = row['最新价']
            print(f"  {name}({code}): {price:.2f} (+{change:.2f}%)")
    except Exception as e:
        print(f"  获取失败: {e}")
    
    print("\n【跌幅榜 Top 10】")
    try:
        df = ak.stock_zh_a_spot()
        df_down = df[df['涨跌幅'] < 0].sort_values('涨跌幅', ascending=True).head(10)
        for i, row in df_down.iterrows():
            name = row['名称']
            code = row['代码']
            change = row['涨跌幅']
            price = row['最新价']
            print(f"  {name}({code}): {price:.2f} ({change:.2f}%)")
    except Exception as e:
        print(f"  获取失败: {e}")
    
    # 3. 热门板块 (尝试多个数据源)
    print("\n【热门板块】")
    success = False
    
    # 尝试同花顺行业板块
    try:
        df_industry = ak.stock_board_industry_name_ths()
        if not df_industry.empty:
            df_industry = df_industry.sort_values('涨跌幅', ascending=False).head(10)
            for i, row in df_industry.iterrows():
                name = row['板块名称']
                change = row['涨跌幅']
                sign = "+" if change >= 0 else ""
                print(f"  {name}: ({sign}{change:.2f}%)")
            success = True
    except Exception as e:
        pass
    
    if not success:
        try:
            # 尝试东方财富行业板块
            df_industry = ak.stock_board_industry_name_em()
            if not df_industry.empty:
                df_industry = df_industry.sort_values('涨跌幅', ascending=False).head(10)
                for i, row in df_industry.iterrows():
                    name = row['板块名称']
                    change = row['涨跌幅']
                    sign = "+" if change >= 0 else ""
                    print(f"  {name}: ({sign}{change:.2f}%)")
                success = True
        except Exception as e:
            pass
    
    if not success:
        print(f"  获取失败 (东方财富/同花顺反爬，请稍后再试)")
    
    print("\n" + "="*40)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == 'buy':
        if len(sys.argv) < 4:
            print("用法: python sim_trade.py buy 股票代码 数量 [价格]")
            print("如果不指定价格，使用当前实时价格")
            sys.exit(1)
        code = sys.argv[2]
        quantity = sys.argv[3]
        price = sys.argv[4] if len(sys.argv) >= 5 else None
        buy_stock(code, quantity, price)
    
    elif command == 'sell':
        if len(sys.argv) < 4:
            print("用法: python sim_trade.py sell 股票代码 数量 [价格]")
            print("如果不指定价格，使用当前实时价格")
            sys.exit(1)
        code = sys.argv[2]
        quantity = sys.argv[3]
        price = sys.argv[4] if len(sys.argv) >= 5 else None
        sell_stock(code, quantity, price)
    
    elif command == 'position':
        show_position()
    
    elif command == 'history':
        code_filter = sys.argv[2] if len(sys.argv) >= 3 else None
        show_history(code_filter)
    
    elif command == 'summary':
        show_summary()
    
    elif command == 'deposit' or command == 'in' or command == '存':
        if len(sys.argv) < 3:
            print("用法: python sim_trade.py deposit 金额")
            sys.exit(1)
        amount = sys.argv[2]
        deposit(amount)
    
    elif command == 'withdraw' or command == 'out' or command == '取':
        if len(sys.argv) < 3:
            print("用法: python sim_trade.py withdraw 金额")
            sys.exit(1)
        amount = sys.argv[2]
        withdraw(amount)
    
    elif command == 'scan' or command == '市场扫描':
        scan_market()
    
    else:
        print(f"未知命令: {command}")
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
