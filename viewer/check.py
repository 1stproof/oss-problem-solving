#!/usr/bin/env python3
"""Exercise every offline viewer tab and graph link with local Playwright/Chrome.

Copyright (c) 2026 First Proof Foundation, Inc.  AGPL-3.0; see ../LICENSE.
Exit 0: passed; 1: viewer failure; 2: browser tooling unavailable or cannot start.
No packages or browsers are downloaded by this check.
"""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CHROME = Path('/Applications') / 'Google Chrome.app/Contents/MacOS/Google Chrome'

GUARDS = r"""
for (const name of ['fetch', 'XMLHttpRequest', 'WebSocket', 'EventSource']) {
  Object.defineProperty(window, name, {value: function() {throw Error('Forbidden network API: ' + name);}});
}
for (const name of ['pushState', 'replaceState']) {
  history[name] = function() {throw Error('Forbidden history API: ' + name);};
}
for (const name of ['localStorage', 'sessionStorage', 'indexedDB', 'caches']) {
  Object.defineProperty(window, name, {get() {throw Error('Forbidden browser storage: ' + name);}});
}
navigator.sendBeacon = function() {throw Error('Forbidden network beacon');};
"""


def check_file(browser, path):
    context = browser.new_context(viewport={'width': 390, 'height': 844}, offline=True,
                                  service_workers='block')
    context.add_init_script(GUARDS)
    page = context.new_page()
    errors, requests, navigations = [], [], []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('console', lambda message: errors.append(message.type + ': ' + message.text)
            if message.type in ('error', 'warning') else None)
    page.on('request', lambda request: requests.append(request.url))
    page.on('framenavigated', lambda frame: navigations.append(frame.url)
            if frame == page.main_frame else None)
    url = path.resolve().as_uri()
    try:
        page.goto(url, wait_until='load', timeout=30000)
        page.wait_for_selector('html[data-ready="true"]', timeout=15000)
        original_history = page.evaluate('history.length')
        ids = page.locator('[role=tab]').evaluate_all('(elements) => elements.map(e => e.dataset.index)')
        count = 0
        rendered = 0

        def math_layout():
            nonlocal rendered
            rendered += page.locator('#content .katex').count()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Phone page overflow'
            assert page.locator('.katex-display').evaluate_all(
                "(elements) => elements.every(e => getComputedStyle(e).overflowX === 'auto')"
            ), 'Display math cannot scroll horizontally'

        def stable():
            assert page.url == url, f'Address changed: {page.url}'
            assert page.evaluate('history.length') == original_history, 'History changed'
            assert navigations == [url], f'Unexpected navigation: {navigations}'

        for index in ids:
            tab = page.locator(f'[role=tab][data-index="{index}"]')
            tab.click()
            assert tab.get_attribute('aria-selected') == 'true', 'Tab did not select'
            stable()
            math_layout()
            node_ids = page.locator('aside [data-node]').evaluate_all(
                '(elements) => elements.map(e => e.dataset.node)')
            for node_id in node_ids:
                selector = f'aside [data-node="{node_id}"]'
                # Dispatch the same button click for every node, including nodes
                # outside the phone viewport's scroll area.
                page.locator(selector).evaluate('(e) => e.click()')
                count += 1
                assert page.locator('#node-content').get_attribute('data-node') == node_id
                targets = page.locator('#node-content .node-link').evaluate_all(
                    '(elements) => elements.map(e => e.dataset.node)')
                for target in targets:
                    page.locator(f'#node-content .node-link[data-node="{target}"]').evaluate('(e) => e.click()')
                    count += 1
                    assert page.locator('#node-content').get_attribute('data-node') == target
                    stable()
                    page.locator(selector).evaluate('(e) => e.click()')
                stable()
                math_layout()
            # Expand the attribution and packet disclosures too.
            page.locator('details').evaluate_all('(elements) => elements.forEach(e => e.open = true)')
            math_layout()
            if not node_ids:
                text = page.locator('main').inner_text()
                for title in ('Original statement', 'Revised statement', 'Reference proof',
                              'Repair record', 'Checker verdicts and judge verdict', 'Attribution'):
                    assert title in text, f'Missing problem section: {title}'
        assert rendered > 0, 'No typeset math after content switches'
        # A deliberately wide formula must stay inside the phone page and scroll
        # within its display box. Invalid TeX must remain visible in red.
        page.evaluate(r'''() => {
            const probe = document.createElement('div');
            probe.id = 'math-probe';
            document.querySelector('article').appendChild(probe);
            probe.textContent = '$$' + Array(80).fill('x_i').join('+') + '$$ $\\frac{1}$';
            typeset(probe);
        }''')
        math_layout()
        display = page.locator('#math-probe .katex-display')
        assert display.evaluate('(e) => e.scrollWidth > e.clientWidth'), 'Wide formula did not overflow its scroll box'
        assert display.evaluate('(e) => {e.scrollLeft = 80; return e.scrollLeft > 0;}'), 'Wide formula cannot scroll'
        assert page.locator('#math-probe .katex-error').count() == 1, 'Missing invalid-formula fallback'
        assert page.locator('#math-probe .katex-error').evaluate(
            "(e) => getComputedStyle(e).color === 'rgb(176, 0, 32)'"), 'Formula fallback is not red'
        page.locator('#math-probe').evaluate('(e) => e.remove()')
        assert page.evaluate("async () => { await document.fonts.ready; return document.fonts.check('16px KaTeX_Main'); }"), 'Bundled math font unavailable'
        assert requests == [url], f'Unexpected resource requests: {requests}'
        assert not errors, 'Browser errors: ' + json.dumps(errors)
        stable()
        print(f'PASS {path.name}: {len(ids)} tabs; {count} node/dependency clicks; '
              'typeset math, phone display scrolling and red error fallback; '
              'zero console errors/warnings; no additional requests, navigation, history or storage use.')
    except Exception:
        print(f'Browser console for {path.name}: {json.dumps(errors)}', file=sys.stderr)
        raise
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', type=Path, help='Optional local Chrome/Chromium executable')
    args = parser.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print('UNVERIFIED: Playwright is not installed. Run with local Playwright and Chrome.', file=sys.stderr)
        return 2
    with sync_playwright() as runtime:
        executable = args.browser or (CHROME if CHROME.exists() else None)
        try:
            browser = runtime.chromium.launch(headless=True,
                                              **({'executable_path': str(executable)} if executable else {}))
        except Exception as error:
            print(f'UNVERIFIED: local browser could not start: {error}', file=sys.stderr)
            return 2
        try:
            for name in ('papers.html', 'problems.html'):
                check_file(browser, HERE / name)
        except Exception as error:
            print(f'FAIL: {error}', file=sys.stderr)
            return 1
        finally:
            browser.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
