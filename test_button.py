from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp('http://localhost:9222')
    context = browser.contexts[0]
    page = context.pages[0]
    
    apply_btn = page.locator("xpath=//button[contains(text(), 'Apply') or contains(text(), 'APPLY') or contains(text(), 'apply')]")
    print("Apply Buttons Found:", apply_btn.count())
    for i, btn in enumerate(apply_btn.all()):
        print(f"Button {i} visible: {btn.is_visible()}, text: {btn.inner_text()}")
        
    # How about any button?
    buttons = page.locator("button").all()
    print("Total buttons:", len(buttons))
    for i, btn in enumerate(buttons):
        try:
            if btn.is_visible() and btn.inner_text().strip():
                print(f"Button {i} text: {btn.inner_text().strip()}")
        except Exception:
            pass
