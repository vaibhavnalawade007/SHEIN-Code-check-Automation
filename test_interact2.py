from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp('http://localhost:9222')
    context = browser.contexts[0]
    page = context.pages[0]
    
    # Click readonly input
    readonly_input = page.locator("input.coupon-code-input[readonly]")
    if readonly_input.count() > 0:
        print("Clicking readonly input...")
        readonly_input.first.click(force=True)
        page.wait_for_timeout(1000)
        
    real_input = page.locator("input.coupon-code-input-vhr-not-apld, input#couponCodeInput:not([readonly])")
    print("Real input visible:", real_input.first.is_visible())
    
    apply_btn = page.locator("button.apply-button")
    print("Apply button visible:", apply_btn.first.is_visible())
