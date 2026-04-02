#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命令行查询A股股票/ETF实时行情
用法: python query_stock.py 股票代码/名称 [股票名称/代码 ...]
示例: 
python query_stock.py 600519
python query_stock.py 贵州茅台 中国电建 510050
"""

import akshare as ak
import sys
import pandas as pd
from datetime import datetime


def search_stock(df, keyword):
    """根据代码或名称搜索股票"""
    # 先按代码搜索
    # 1. 纯数字尝试结尾匹配（处理A股代码带前缀）
    if keyword.isdigit():
        result = df[df['代码'].str.endswith(keyword)]
        if not result.empty:
            return result.iloc[0]
        # 2. 尝试完整匹配（ETF就是纯数字代码）
        result = df[df['代码'] == keyword]
        if not result.empty:
            return result.iloc[0]
    
    # 按名称搜索（不区分大小写）
    result = df[df['名称'].str.contains(keyword, case=False)]
    if not result.empty:
        # 返回第一个匹配
        return result.iloc[0]
    
    # 尝试代码包含匹配
    result = df[df['代码'].str.contains(keyword, case=False)]
    if not result.empty:
        return result.iloc[0]
    
    return None


def main():
    if len(sys.argv) < 2:
        print("用法: python query_stock.py 股票代码/名称 [股票名称/代码 ...]")
        print("示例: python query_stock.py 600519")
        print("示例: python query_stock.py 贵州茅台 中国电建 510050")
        sys.exit(1)

    keywords = sys.argv[1:]
    
    # 获取全部A股个股实时行情
    print(f"正在获取实时行情数据...\n")
    df = ak.stock_zh_a_spot()
    
    # 尝试添加ETF
    try:
        df_etf = ak.fund_etf_spot_em()
        df = pd.concat([df, df_etf], ignore_index=True)
        print("已加载ETF基金数据\n")
    except Exception as e:
        print(f"警告: 无法加载ETF数据，只能查询个股\n  错误: {e}\n")
    
    # 查询每个股票
    for keyword in keywords:
        print(f"正在查询 {keyword} ...")
        # 搜索股票
        stock = search_stock(df, keyword)
        if stock is None:
            print(f"❌ 未找到: {keyword}\n")
            continue

        # 打印结果
        code = stock['代码'][-6:] if len(stock['代码']) >= 6 else stock['代码'] # 只显示后6位
        print(f"\n===== {stock['名称']}({code}) =====")
        print(f"当前价格: {stock['最新价']:.2f} 元")
        print(f"涨跌幅: {stock['涨跌幅']:.2f}%")
        print(f"涨跌额: {stock['涨跌额']:.2f} 元")
        if '最高' in stock and not pd.isna(stock['最高']):
            print(f"最高价: {stock['最高']:.2f} 元")
        if '最低' in stock and not pd.isna(stock['最低']):
            print(f"最低价: {stock['最低']:.2f} 元")
        if '成交量' in stock:
            print(f"成交量: {stock['成交量']:.0f} 手")
        print(f"更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()


if __name__ == "__main__":
    main()
