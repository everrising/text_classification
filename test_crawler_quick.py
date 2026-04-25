# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, '.')

from crawler import XinhuaCrawler

crawler = XinhuaCrawler()

print("="*60)
print("  测试URL验证")
print("="*60)

test_urls = [
    'https://www.news.cn/politics/20260424/75b59a7808d249b297cb4d5df8853fc3/c.html',
    'https://www.news.cn/tech/20260425/63fd408ee9a048e4956d6cd65dc8ca12/c.html',
    'https://www.news.cn/fortune/20260425/fd25b95fae6e42e39688b07abbcf4ddc/c.html',
    'https://www.xinhuanet.com/politics/2026-04-25/c_123456789.htm',
]

for url in test_urls:
    result = crawler._is_valid_article_url(url)
    status = "[OK]" if result else "[FAIL]"
    print(f"  {status} {url[:60]}...")

print()
print("="*60)
print("  测试URL标准化")
print("="*60)

test_hrefs = [
    ('//www.news.cn/politics/index.html', 'https://www.xinhuanet.com'),
    ('/politics/20260425/xxx/c.html', 'https://www.news.cn'),
]

for href, base in test_hrefs:
    normalized = crawler._normalize_url(href, base)
    print(f"  原始: {href[:50]}...")
    print(f"  标准化: {normalized}")
    print()

print("="*60)
print("  测试完成")
print("="*60)
