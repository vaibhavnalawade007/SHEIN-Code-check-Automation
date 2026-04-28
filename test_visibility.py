from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp('http://localhost:9222')
    context = browser.contexts[0]
    page = context.pages[0]
    print("Title:", page.title())
    
    inputs = page.locator("xpath=//h3[contains(text(), 'Apply Coupon')]/ancestor::div[1]//input | //input[@type='text']").all()
    print("Found", len(inputs), "inputs")
    for i, el in enumerate(inputs):
        try:
            print(f"Input {i}: visible={el.is_visible()}, rect={el.bounding_box()}")
        except Exception as e:
            print(f"Input {i}: error: {e}")
