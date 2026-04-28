import pandas as pd
from playwright.sync_api import sync_playwright, Page

# --- Configuration ---
INPUT_FILE      = "input_coupons.xlsx"
OUTPUT_FILE     = "coupon_results.xlsx"
CART_URL        = "https://www.sheinindia.in/cart"
WAIT_AFTER_TYPE = 3000  # ms to wait after typing before clicking Apply
WAIT_FOR_RESULT = 3500  # ms to wait for success/error message


# ─── JS helpers ───────────────────────────────────────────────────────────────

# Selectors for the coupon input field (tries each in order)
COUPON_INPUT_SELECTORS = [
    'input#couponCodeInput',
    'input.coupon-code-input-vhr-not-apld',
    'input.coupon-code-input',
    'input[placeholder*="coupon" i]',
    'input[placeholder*="Enter" i]',
]

JS_CLICK_APPLY = """
(() => {
    const btns = document.querySelectorAll('button.apply-button, button[aria-label="Apply"]');
    for (const btn of btns) {
        btn.style.display    = 'inline-block';
        btn.style.visibility = 'visible';
        btn.removeAttribute('disabled');
        btn.click();
        return true;
    }
    return false;
})()
"""

JS_CHECK_RESULT = """
(() => {
    const bodyText = document.body.innerText || '';

    // SUCCESS
    if (bodyText.includes('Coupon applied')) {
        const els = document.querySelectorAll('*');
        for (const el of els) {
            if (el.children.length === 0 && el.textContent.trim().startsWith('Coupon applied')) {
                return 'SUCCESS: ' + el.textContent.trim();
            }
        }
        return 'SUCCESS: Coupon applied';
    }

    // FAILURE via .voucher-error span
    const errEl = document.querySelector('.voucher-error');
    if (errEl && errEl.textContent.trim()) {
        return 'FAILURE: ' + errEl.textContent.trim();
    }

    // FAILURE: inline error messages
    if (bodyText.includes('Please enter a valid coupon code')) {
        return 'FAILURE: Please enter a valid coupon code';
    }
    if (bodyText.includes('not applicable')) {
        return 'FAILURE: Coupon not applicable for this order';
    }
    if (bodyText.includes('something went wrong')) {
        return 'FAILURE: Something went wrong. Try after sometime.';
    }

    return 'UNKNOWN';
})()
"""

JS_CLEAR_INPUT = """
(() => {
    // Try clicking the delete icon first
    const del = document.querySelector('.ic-delete, .delete-voucher');
    if (del) { del.click(); return 'delete_icon'; }

    // Fallback: clear the input value
    const inputs = document.querySelectorAll(
        'input[id="couponCodeInput"], input.coupon-code-input-vhr-not-apld, input.coupon-code-input'
    );
    const nativeSetter = Object.getOwnPropertyDescriptor(
        window.HTMLInputElement.prototype, 'value'
    ).set;
    inputs.forEach(inp => {
        inp.removeAttribute('readonly');
        nativeSetter.call(inp, '');
        inp.dispatchEvent(new Event('input',  { bubbles: true }));
        inp.dispatchEvent(new Event('change', { bubbles: true }));
    });
    return 'input_cleared';
})()
"""


# ─── Coupon functions ─────────────────────────────────────────────────────────

def apply_coupon(page: Page, code: str) -> bool:
    print(f"  -> Typing coupon: {code}")
    try:
        # Find the coupon input using multiple selectors
        inp = None
        for sel in COUPON_INPUT_SELECTORS:
            try:
                el = page.locator(sel).first
                el.wait_for(state="visible", timeout=3000)
                inp = el
                break
            except Exception:
                continue

        if inp is None:
            print("  [!] Input not found via locators, falling back to JS injection...")
            # Fallback: JS injection (silent but works)
            page.evaluate("""
                (() => {{
                    const inputs = document.querySelectorAll(
                        'input[id="couponCodeInput"], input.coupon-code-input-vhr-not-apld, input.coupon-code-input'
                    );
                    const nativeSetter = Object.getOwnPropertyDescriptor(
                        window.HTMLInputElement.prototype, 'value'
                    ).set;
                    inputs.forEach(inp => {{
                        inp.removeAttribute('readonly');
                        inp.removeAttribute('disabled');
                        nativeSetter.call(inp, '{code}');
                        inp.dispatchEvent(new Event('input',  {{ bubbles: true }}));
                        inp.dispatchEvent(new Event('change', {{ bubbles: true }}));
                    }});
                }})();
            """.format(code=code))
        else:
            # VISIBLE: click, clear, then type character by character
            inp.scroll_into_view_if_needed()
            inp.click()
            inp.press("Control+a")      # select all existing text
            inp.press("Delete")         # clear it
            inp.type(code, delay=80)    # type each character visibly
            print(f"  [OK] Typed '{code}' into input field")

        print(f"  -> Waiting {WAIT_AFTER_TYPE // 1000}s before clicking Apply...")
        page.wait_for_timeout(WAIT_AFTER_TYPE)

        clicked = page.evaluate(JS_CLICK_APPLY)
        if clicked:
            print("  [OK] Apply button clicked!")
        else:
            print("  [!] Apply button not found - pressing Enter instead.")
            page.keyboard.press("Enter")
        return True
    except Exception as e:
        print(f"  [X] Failed to apply {code}: {e}")
        return False


def check_result(page: Page) -> str:
    print(f"  -> Waiting {WAIT_FOR_RESULT // 1000}s for result...")
    try:
        page.wait_for_timeout(WAIT_FOR_RESULT)
        return page.evaluate(JS_CHECK_RESULT)
    except Exception as e:
        if "closed" in str(e).lower():
            print("  [!] Browser was closed! Do NOT close Chrome while the script runs.")
            raise
        return f"ERROR: {e}"


def clear_coupon(page: Page):
    print("  -> Clearing coupon...")
    try:
        method = page.evaluate(JS_CLEAR_INPUT)
        page.wait_for_timeout(1500)
        print(f"  [OK] Cleared via: {method}")
    except Exception as e:
        print(f"  [!] Could not clear: {e}")


# ─── Entry point ──────────────────────────────────────────────────────────────

def run_tests():
    # 1. Load coupon codes
    try:
        df = pd.read_excel(INPUT_FILE)
        if 'Code' in df.columns:
            coupons = df['Code'].dropna().astype(str).tolist()
        else:
            df = pd.read_excel(INPUT_FILE, header=None)
            coupons = df[0].dropna().astype(str).tolist()
    except FileNotFoundError:
        print(f"[X] {INPUT_FILE} not found. Create it with a 'Code' column.")
        return

    print(f"Loaded {len(coupons)} coupons.")
    results = []

    # 2. Connect to Chrome (must be open with --remote-debugging-port=9222)
    with sync_playwright() as p:
        print("Connecting to Chrome on port 9222...")
        try:
            browser = p.chromium.connect_over_cdp("http://localhost:9222")
        except Exception as e:
            print(f"[X] Could not connect: {e}")
            print("    Run this to open Chrome:")
            print('    Start-Process "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" -ArgumentList "--remote-debugging-port=9222","--user-data-dir=C:\\chrome-debug"')
            return

        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()
        page.bring_to_front()

        # 3. Navigate to cart
        print(f"Navigating to {CART_URL}...")
        page.goto(CART_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(3000)

        # 4. Test each coupon
        for idx, code in enumerate(coupons, 1):
            print(f"\n[{idx}/{len(coupons)}] Testing: {code}")

            applied = apply_coupon(page, code)
            if not applied:
                results.append({"Code": code, "Result": "ERROR_APPLYING"})
                continue

            status = check_result(page)
            print(f"  => Result: {status}")
            results.append({"Code": code, "Result": status})

            clear_coupon(page)
            page.wait_for_timeout(500)

        print("\nAll coupons tested!")

    # 5. Save results
    output_df = pd.DataFrame(results)
    output_df.to_excel(OUTPUT_FILE, index=False)
    print(f"Results saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    run_tests()