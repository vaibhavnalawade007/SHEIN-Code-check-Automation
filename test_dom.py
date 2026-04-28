from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp('http://localhost:9222')
    context = browser.contexts[0]
    page = context.pages[0]
    
    header = page.locator("text=Apply Coupon")
    if header.count() > 0:
        html = header.first.evaluate("el => el.parentElement.parentElement.outerHTML")
        print(html)
    else:
        print("Header not found")
