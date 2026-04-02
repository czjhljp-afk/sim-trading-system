#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
豆包网页自动化聊天
复用已登录的浏览器，不需要API密钥，完全免费
依赖: playwright
安装: pip install playwright && playwright install chromium
"""

from playwright.sync_api import sync_playwright
import sys
import argparse


class DoubaoAutoChat:
    def __init__(self, headless=False):
        """
        初始化
        :param headless: 是否无头模式运行
        """
        self.headless = headless
        self.playwright = None
        self.browser = None
        self.page = None

    def start(self, url="https://www.doubao.com/chat"):
        """启动浏览器并打开豆包"""
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(
            headless=self.headless,
            slow_mo=50  # 放慢操作，更稳定
        )

        # 创建新页面
        self.page = self.browser.new_page()

        # 如果已经登录过，可以复用cookie，这里直接打开
        print(f"正在打开 {url}...")
        self.page.goto(url, wait_until="networkidle")

        # 等待页面加载完成
        self.page.wait_for_selector("textarea[placeholder*='发消息']", timeout=30000)
        print("页面加载完成，请确保你已经登录（如果没登录，请在浏览器完成登录后继续）")
        return True

    def chat(self, question):
        """发送问题并获取回答"""
        # 找到输入框
        textarea = self.page.locator("textarea[placeholder*='发消息']")
        textarea.click()

        # 输入问题
        textarea.fill("")
        textarea.type(question)

        # 按回车发送
        textarea.press("Enter")

        print(f"\n--- 回答 ---\n")

        # 等待生成开始 - 发送按钮会变灰
        self.page.wait_for_selector("button:disabled", timeout=10000)

        # 等待生成完成 - 发送按钮恢复可用
        try:
            self.page.wait_for_selector("button:not(:disabled)", timeout=120000)
        except:
            print("\n[等待超时，但回答可能已经生成]\n")

        # 获取所有回答内容
        # 豆包的回答在消息气泡里，找最后一个就是最新的
        messages = self.page.locator(".message-bubble").all_inner_texts()

        if messages:
            # 最后一条就是回复
            last_reply = messages[-1]
            print(last_reply)
            print("\n--- 回答结束 ---\n")
            return last_reply
        else:
            # 换个选择器试一下
            all_content = self.page.content()
            return "无法提取回答内容，请查看浏览器"

    def clear_context(self):
        """点击新建对话，清空上下文"""
        # 点击新建对话按钮
        try:
            self.page.click("text=新对话")
            print("已新建对话，清空上下文")
        except:
            print("新建对话失败，可能选择器变了")

    def close(self):
        """关闭浏览器"""
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()


def main():
    parser = argparse.ArgumentParser(description='豆包网页自动化聊天（免费，不需要API）')
    parser.add_argument('--headless', action='store_true', help='无头模式运行')
    args = parser.parse_args()

    chat = DoubaoAutoChat(headless=args.headless)

    try:
        chat.start()
        print("\n=== 豆包自动化聊天 ===")
        print("输入 quit 退出，new 新建对话")

        while True:
            try:
                prompt = input("\n你> ")
                if prompt.lower() in ['quit', 'exit', 'q']:
                    break
                if prompt.lower() == 'new':
                    chat.clear_context()
                    continue
                if not prompt.strip():
                    continue
                chat.chat(prompt)
            except KeyboardInterrupt:
                print("\n退出")
                break
    finally:
        chat.close()


if __name__ == "__main__":
    main()
