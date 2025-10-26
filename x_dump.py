import asyncio
import json
import random
from datetime import datetime

from playwright.async_api import async_playwright


async def scrape_all_user_tweets(username, auth_file: str, max_retry=10):
    """
    Args:
        :param username:
        :param save_interval:
        :param max_retry:
        :param auth_file:
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(storage_state=auth_file)
        page = await context.new_page()

        url = f"https://x.com/{username}"
        print(f"正在访问: {url}")
        await page.goto(url, wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)

        tweets = []
        seen_ids = set()
        retry_count = 0

        while retry_count < max_retry:
            previous_count = len(tweets)

            # 获取当前页面的所有推文
            tweet_elements = await page.locator('article[data-testid="tweet"]').all()

            for tweet_elem in tweet_elements:
                try:
                    # 提取推文链接作为唯一标识
                    link_elem = tweet_elem.locator('a[href*="/status/"]').first
                    tweet_link = await link_elem.get_attribute('href') if await link_elem.count() > 0 else ""

                    if not tweet_link:
                        continue

                    # 提取推文ID
                    tweet_id = tweet_link.split('/status/')[-1].split('?')[0] if '/status/' in tweet_link else None
                    if not tweet_id or tweet_id in seen_ids:
                        continue
                    seen_ids.add(tweet_id)

                    # 提取推文数据
                    text_elem = tweet_elem.locator('[data-testid="tweetText"]')
                    text = await text_elem.inner_text() if await text_elem.count() > 0 else ""

                    time_elem = tweet_elem.locator('time')
                    tweet_time = await time_elem.get_attribute('datetime') if await time_elem.count() > 0 else ""

                    reply_count = await get_stat_count(tweet_elem, 'reply')
                    retweet_count = await get_stat_count(tweet_elem, 'retweet')
                    like_count = await get_stat_count(tweet_elem, 'like')

                    if not tweet_link.startswith('http'):
                        tweet_link = f"https://x.com{tweet_link}"

                    tweet_data = {
                        'id': tweet_id,
                        'text': text,
                        'time': tweet_time,
                        'link': tweet_link,
                        'replies': reply_count,
                        'retweets': retweet_count,
                        'likes': like_count,
                    }

                    tweets.append(tweet_data)

                except Exception as e:
                    print(f"提取推文时出错: {e}")
                    continue

            new_tweets = len(tweets) - previous_count
            if new_tweets == 0:
                retry_count += 1
            else:
                retry_count = 0

            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")

            wait_time = random.SystemRandom().uniform(8, 12)
            await page.wait_for_timeout(wait_time * 1000)

            # 每爬取一定数量后暂停更久
            if len(tweets) % 100 == 0 and len(tweets) > 0:
                await page.wait_for_timeout(30000)

        await browser.close()

        return tweets


async def get_stat_count(tweet_elem, stat_type):
    """提取互动统计数据"""
    try:
        selector = f'[data-testid="{stat_type}"]'
        elem = tweet_elem.locator(selector)
        if await elem.count() > 0:
            text = await elem.inner_text()
            text = text.strip()
            if 'K' in text:
                return int(float(text.replace('K', '')) * 1000)
            elif 'M' in text:
                return int(float(text.replace('M', '')) * 1000000)
            elif text.isdigit():
                return int(text)
        return 0
    except:
        return 0


def save_tweets(tweets, filename):
    """保存推文到JSON文件"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(tweets, f, ensure_ascii=False, indent=2)
    print(f"已保存到 {filename}")


async def main():
    USERNAME = "sirin_8_8"  # 替换为目标用户名

    print(f"开始爬取 @{USERNAME} 的所有推文...")
    print("提示：这可能需要很长时间，可随时按 Ctrl+C 停止")

    try:
        tweets = await scrape_all_user_tweets(USERNAME, "cache/auth/auth.json")

        # 保存最终结果
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"tweets_{USERNAME}_complete_{timestamp}.json"
        save_tweets(tweets, filename)

        # 统计信息
        print(f"\n=== 爬取统计 ===")
        print(f"总推文数: {len(tweets)}")
        if tweets:
            print(f"最早推文: {tweets[-1]['time']}")
            print(f"最新推文: {tweets[0]['time']}")

    except KeyboardInterrupt:
        print("\n用户中断，保存已爬取的数据...")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"tweets_{USERNAME}_partial_{timestamp}.json"
        save_tweets(tweets, filename)


if __name__ == "__main__":
    asyncio.run(main())
