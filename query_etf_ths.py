#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
用同花顺接口查询ETF实时行情，换个数据源试试
用法: python query_etf_ths.py 代码/名称 [代码/名称 ...]
"""

import akshare as ak
import sys
import pandas as pd
from datetime import datetime


def search_etf(df, keyword):
    """根据代码或名称搜索ETF"""
    # 先按代码搜索（纯数字完整匹配）
    if keyword.isdigit():
        result = df[df['基金代码'] == keyword]
        if not result.empty:
            return result.iloc[0]
        # 尝试结尾匹配
        result = df[df['基金代码'].str.endswith(keyword)]
        if not result.empty:
            return result.iloc[0]
    
    # 按名称搜索（不区分大小写）
    result = df[df['基金名称'].str.contains(keyword, case=False)]
    if not result.empty:
        return result.iloc[0]
    
    return None


def main():
    if len(sys.argv) < 2:
        print("用法: python query_etf_ths.py ETF代码/名称 [ETF代码/名称 ...]")
        print("示例: python query_etf_ths.py 510050")
        sys.exit(1)

    keywords = sys.argv[1:]
    
    print(f"正在获取ETF实时行情数据(同花顺数据源)...\n")
    try:
        # 使用同花顺接口
        df = ak.fund_etf_spot_ths()
        print(f"共加载 {len(df)} 只ETF\n")
    except Exception as e:
        print(f"获取失败: {e}")
        sys.exit(1)
    
    # 查询每个ETF
    for keyword in keywords:
        print(f"正在查询 {keyword} ...")
        etf = search_etf(df, keyword)
        if etf is None:
            print(f"❌ 未找到ETF: {keyword}\n")
            continue

        # 计算涨跌
        latest = etf['最新-单位净值']
        prev = etf['前一日-单位净值']
        change = round(latest - prev, 4)
        change_pct = round((change / prev) * 100, 2)
        
        print(f"\n===== {etf['基金名称']}({etf['基金代码']}) =====")
        print(f"当前净值: {latest:.4f} 元")
        print(f"涨跌幅: {change_pct:.2f}%")
        print(f"涨跌额: {change:.4f} 元")
        print(f"前一交易日: {prev:.4f} 元")
        print(f"交易日期: {etf['最新-交易日']}")
        print(f"更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()


if __name__ == "__main__":
    main()
