#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命令行查询美股实时行情 - 真正快速版本
直接查询单个股票，不需要拉取全部8000+只
用法: python query_us_stock_fast.py AAPL [MSFT ...]
"""

import akshare as ak
import sys
import pandas as pd
from datetime import datetime


def get_us_stock_hist(ticker):
    """获取美股最新一天数据"""
    # ticker 就是 AAPL 这种代码
    try:
        # 获取最近一天数据
        hist = ak.stock_us_daily(symbol=ticker, adjust="")
        if hist is None or hist.empty:
            return None
        
        # 最新一天
        latest = hist.iloc[-1]
        
        # 获取基本信息
        info = {
            'code': ticker.upper(),
            'name': ticker.upper(),
            'price': round(latest['close'], 2),
            'open': round(latest['open'], 2),
            'high': round(latest['high'], 2),
            'low': round(latest['low'], 2),
            'volume': int(latest['volume'] / 100),  # 转换为手
        }
        
        # 计算涨跌幅（需要前一天）
        if len(hist) >= 2:
            prev_close = hist.iloc[-2]['close']
            change = info['price'] - prev_close
            change_pct = (change / prev_close) * 100
            info['change'] = round(change, 2)
            info['change_pct'] = round(change_pct, 2)
        else:
            info['change'] = None
            info['change_pct'] = None
        
        return info
        
    except Exception as e:
        print(f"错误: {e}")
        return None


def main():
    if len(sys.argv) < 2:
        print("用法: python query_us_stock_fast.py 股票代码 [股票代码 ...]")
        print("示例: python query_us_stock_fast.py AAPL")
        print("示例: python query_us_stock_fast.py AAPL MSFT TSLA")
        sys.exit(1)

    tickers = sys.argv[1:]
    
    for ticker in tickers:
        print(f"正在查询 {ticker} ...")
        result = get_us_stock_hist(ticker)
        if result is None:
            print(f"❌ 未找到股票: {ticker}\n")
            continue

        print(f"\n===== {result['name']}({result['code']}) =====")
        print(f"当前价格: {result['price']:.2f} 美元")
        if result['change_pct'] is not None:
            print(f"涨跌幅: {result['change_pct']:.2f}%")
            print(f"涨跌额: {result['change']:.2f} 美元")
        print(f"开盘价: {result['open']:.2f} 美元")
        print(f"最高价: {result['high']:.2f} 美元")
        print(f"最低价: {result['low']:.2f} 美元")
        print(f"成交量: {result['volume']:,} 手")
        print(f"更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()


if __name__ == "__main__":
    main()
