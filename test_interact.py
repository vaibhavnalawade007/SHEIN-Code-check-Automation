from playwright.sync_api import sync_playwright
import time

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp('http://localhost:9222')
    context = browser.contexts[0]
    page = context.pages[0]
    
    # Refresh to clean state
    page.goto("https://www.sheinindia.in/cart")
    page.wait_for_timeout(3000)
    
    # Try to find the apply coupon entry point
    print("Finding readonly input...")
    # It might be "Enter coupon code" or "Apply Coupon"
    # Actually, shein cart often has an "Apply Coupon" section you have to expand.
    
    entry_point = page.locator("text=Apply Coupon")
    if entry_point.count() > 0:
        print("Clicking Apply Coupon text")
        entry_point.first.click(force=True)
        page.wait_for_timeout(1000)
    
    # Now check visibility of the actual input
    real_input = page.locator("input.coupon-code-input-vhr-not-apld, input#couponCodeInput:not([readonly])")
    print("Real input count:", real_input.count())
    for i, el in enumerate(real_input.all()):
        print(f"Input {i} visible: {el.is_visible()}")
        if el.is_visible():
            el.fill("TESTCODE")
            
    apply_btn = page.locator("button.apply-button")
    print("Apply button count:", apply_btn.count())
    if apply_btn.count() > 0:
        print("Apply button visible:", apply_btn.first.is_visible())
        if apply_btn.first.is_visible():
            apply_btn.first.click()
            print("Clicked apply button")
            
    page.wait_for_timeout(2000)
    error_msg = page.locator(".voucher-error")
    if error_msg.count() > 0:
        print("Error message:", error_msg.first.inner_text())
