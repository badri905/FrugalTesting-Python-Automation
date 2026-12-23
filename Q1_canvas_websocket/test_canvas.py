
import asyncio
import httpx
import pytest

from playwright.async_api import async_playwright


BASE_URL = "http://127.0.0.1:8001"


def fibonacci_delay_seconds(step: int, scale: float = 0.01) -> float:
    """Calculate Fibonacci-based network jitter."""
    a, b = 1, 1

    for _ in range(max(0, step - 1)):
        a, b = b, a + b

    return min(8.0, a * scale)


@pytest.mark.asyncio
async def test_canvas_stream_jitter_race_and_corruption():

    # Test 1: Verify Fibonacci jitter calculation
    assert fibonacci_delay_seconds(1) == 0.01
    assert fibonacci_delay_seconds(2) == 0.01
    assert fibonacci_delay_seconds(3) == 0.02
    assert fibonacci_delay_seconds(4) == 0.03

    async with async_playwright() as playwright:

        browser = await playwright.chromium.launch()

        try:
            page = await browser.new_page()

            # Test 2: Open the application
            await page.goto(BASE_URL)

            # Wait for the initial WebSocket state
            await page.locator("#balance").get_by_text(
                "Balance: 125.50"
            ).wait_for(timeout=10000)

            # Test 3: Activate canvas using the API
            async with httpx.AsyncClient() as client:

                response = await client.post(
                    f"{BASE_URL}/api/activate"
                )

                assert response.status_code == 200
                assert response.json()["ok"] is True

            # Wait for the active WebSocket update
            await page.wait_for_function(
                """() => document.querySelector("#status")
                .textContent.includes("Stream state: active")""",
                timeout=10000
            )

            # Test 4: Verify actual canvas pixel state
            sample = await page.evaluate(
                "() => window.__canvasTest.sampleTarget()"
            )

            assert sample["active"] is True, (
                f"Canvas target is not active: {sample}"
            )

            x = sample["x"]
            y = sample["y"]

            # Test 5: Perform mouse interaction
            await page.mouse.move(x, y)

            await page.mouse.move(
                x + 15,
                y,
                steps=3
            )

            await page.mouse.click(
                x + 15,
                y
            )

            # Test 6: Verify canvas remains active
            sample_after = await page.evaluate(
                "() => window.__canvasTest.sampleTarget()"
            )

            assert sample_after["active"] is True

            # Test 7: Send malformed balance data
            async with httpx.AsyncClient() as client:

                response = await client.post(
                    f"{BASE_URL}/api/corrupt"
                )

                assert response.status_code == 200
                assert response.json()["sent"] is True

            # Test 8: Verify malformed data is rejected
            await page.locator("#alert").wait_for(
                state="visible",
                timeout=5000
            )

            alert_text = await page.locator(
                "#alert"
            ).inner_text()

            assert (
                alert_text ==
                "Structured boundary error: invalid balance format rejected."
            )

            status_text = await page.locator(
                "#status"
            ).inner_text()

            assert "rejected" in status_text.lower()

            print("\n====================================")
            print("Q1 CANVAS AUTOMATION RESULTS")
            print("====================================")
            print("PASS: Fibonacci jitter calculation")
            print("PASS: WebSocket initial state")
            print("PASS: Canvas activation")
            print("PASS: Pixel state detection")
            print("PASS: Mouse interaction")
            print("PASS: Invalid balance rejection")
            print("====================================")

        finally:
            await browser.close()
