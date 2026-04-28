from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp('http://localhost:9222')
    context = browser.contexts[0]
    page = context.pages[0]
    print("Title:", page.title())
    print("URL:", page.url)
    print("Apply Coupon Headers:", page.locator('text=Apply Coupon').count())
    print("Coupon Inputs:", page.locator("xpath=//h3[contains(text(), 'Apply Coupon')]/ancestor::div[1]//input | //input[@type='text']").count())
    # Try finding any input
    print("All inputs:", page.locator("input").count())
