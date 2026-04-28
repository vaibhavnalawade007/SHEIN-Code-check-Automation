from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp('http://localhost:9222')
    context = browser.contexts[0]
    page = context.pages[0]
    
    inputs = page.locator("xpath=//h3[contains(text(), 'Apply Coupon')]/ancestor::div[1]//input | //input[@type='text']").all()
    with open("dom_output.txt", "w", encoding="utf-8") as f:
        for i, el in enumerate(inputs):
            if el.is_visible():
                html = el.evaluate("el => el.parentElement.parentElement.parentElement.outerHTML")
                f.write(f"--- Input {i} Parent HTML ---\n")
                f.write(html + "\n")
