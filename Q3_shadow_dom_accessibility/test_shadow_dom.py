import pytest
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8003"


@pytest.mark.asyncio
async def test_nested_closed_shadow_root_using_test_only_accessibility_bridge():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()

        # Installed before app code. This is test instrumentation, not a production bypass.
        await page.add_init_script("""(() => {
          const originalAttachShadow = Element.prototype.attachShadow;
          const closedRoots = [];
          Element.prototype.attachShadow = function(init) {
            const root = originalAttachShadow.call(this, init);
            if (init && init.mode === "closed") closedRoots.push(root);
            return root;
          };
          Object.defineProperty(window, "__testClosedRoots", {
            value: closedRoots, configurable: false, writable: false
          });
          window.__findAccessibleAction = () => {
            const roots = [document, ...closedRoots];
            const visited = new Set();
            while (roots.length) {
              const root = roots.shift();
              if (!root || visited.has(root)) continue;
              visited.add(root);
              const candidates = root.querySelectorAll
                ? root.querySelectorAll('[role="button"],button')
                : [];
              for (const el of candidates) {
                const role = el.getAttribute("role") || el.tagName.toLowerCase();
                const name = el.getAttribute("aria-label");
                const state = el.getAttribute("aria-pressed");
                if (role === "button" && name === "Authorize Ledger Funds" && state === "false") {
                  return el;
                }
              }
              if (root.querySelectorAll) {
                for (const el of root.querySelectorAll("*")) {
                  if (el.shadowRoot) roots.push(el.shadowRoot);
                }
              }
            }
            return null;
          };
        })();""")

        await page.goto(BASE)
        await page.locator("enterprise-portal").wait_for()

        result = await page.evaluate("""() => {
          const target = window.__findAccessibleAction();
          if (!target) return {found: false};
          target.click();
          return {
            found: true,
            role: target.getAttribute("role"),
            accessibleName: target.getAttribute("aria-label"),
            pressed: target.getAttribute("aria-pressed"),
            state: target.dataset.qaState
          };
        }""")

        assert result["found"] is True
        assert result["role"] == "button"
        assert result["accessibleName"] == "Authorize Ledger Funds"
        assert result["pressed"] == "true"
        assert result["state"] == "authorized"
        await browser.close()
