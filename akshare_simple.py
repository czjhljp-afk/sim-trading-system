#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AkShare 获取单只股票实时数据 简化版本
不需要每次拉全部A股，减少反爬
"""

import akshare as ak
from datetime import datetime


def get_stock_realtime(code):
    """
    获取单只股票最新价格
    :param code: 纯数字代码 如 600519
    :return:
    """
    # 从实时行情中筛选，只返回当前一只
    df = ak.stock_zh_a_spot()
    # 匹配带后缀的代码，比如 sh600519
    stock = df[df['代码'].str.endswith(code)]
    if stock.empty:
        print(f"未找到股票 {code}")
        return None

    stock = stock.iloc[0]
    print(f"\n===== {stock['名称']}({code}) =====")
    print(f"当前价格: {stock['最新价']:.2f}")
    print(f"涨跌幅: {stock['涨跌幅']:.2f}%")
    print(f"涨跌额: {stock['涨跌额']:.2f}")
    # 根据实际列名修正
    if '开盘' in stock:
        print(f"开盘价: {stock['开盘']:.2f}")
    if '最高' in stock:
        print(f"最高价: {stock['最高']:.2f}")
    if '最低' in stock:
        print(f"最低价: {stock['最低']:.2f}")
    print(f"更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    return stock


def get_stock_history(code, start_date, end_date=None):
    """获取历史行情"""
    if end_date is None:
        end_date = datetime.now().strftime("%Y%m%d")

    # 直接获取，AkShare 会自动处理交易所代码
    df = ak.stock_zh_a_hist(symbol=code, period="daily", start_date=start_date, end_date=end_date, adjust="qfq")
    print(f"\n获取到 {code} 历史数据 {len(df)} 个交易日")
    print(df.tail())
    return df


def main():
    # 测试几只股票
    test_codes = ["600519", "000001", "002594"]
    
    for code in test_codes:
        try:
            get_stock_realtime(code)
        except Exception as e:
            print(f"获取 {code} 出错: {str(e)}")

    # 获取贵州茅台今年以来历史数据
    print("\n----- 贵州茅台历史数据 (2025年至今) -----")
    try:
        get_stock_history("600519", "20250101")
    except Exception as e:
        print(f"获取历史出错: {str(e)}")


if __name__ == "__main__":
    main()
