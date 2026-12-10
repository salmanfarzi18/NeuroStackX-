const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require(process.env.NEUROSTACK_PLAYWRIGHT_MODULE || 'playwright');

const baseURL = process.env.NEUROSTACK_TEST_URL || 'http://127.0.0.1:3000';
const output = path.resolve(process.env.NEUROSTACK_SCREENSHOTS || 'artifacts');

async function observeLoad(page) {
  await page.addInitScript(() => {
    window.neuroLoadMetrics = { lcpMs: 0, cls: 0 };
    new PerformanceObserver(list => {
      for (const entry of list.getEntries()) window.neuroLoadMetrics.lcpMs = Math.round(entry.startTime);
    }).observe({ type: 'largest-contentful-paint', buffered: true });
    new PerformanceObserver(list => {
      for (const entry of list.getEntries()) if (!entry.hadRecentInput) window.neuroLoadMetrics.cls += entry.value;
    }).observe({ type: 'layout-shift', buffered: true });
  });
}

async function main() {
  await fs.mkdir(output, { recursive: true });
  const browser = await chromium.launch({ headless: true, channel: process.env.NEUROSTACK_BROWSER_CHANNEL });
  try {
    const desktop = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    await observeLoad(desktop);
    const pageErrors = [];
    desktop.on('pageerror', error => pageErrors.push(error.message));
    await desktop.goto(baseURL);
    await desktop.getByRole('heading', { name: /See the whole\s*warehouse\./ }).waitFor();
    await desktop.locator('.ns-home-poster').evaluate(img => img.decode());
    await desktop.screenshot({ path: path.join(output, 'homepage-desktop.png'), fullPage: true, animations: 'disabled' });
    const desktopLoad = await desktop.evaluate(() => window.neuroLoadMetrics);
    await desktop.keyboard.press('Tab');
    assert.equal(await desktop.evaluate(() => document.activeElement.textContent.trim()), 'Skip to content');
    await desktop.getByRole('link', { name: 'Explore the warehouse' }).click();
    await desktop.waitForURL('**/#warehouse-model');
    await desktop.getByRole('group', { name: 'Warehouse views' }).getByRole('button', { name: 'Planning' }).click();
    assert.equal(await desktop.getByRole('button', { name: 'Planning' }).getAttribute('aria-pressed'), 'true');
    await desktop.getByRole('heading', { name: 'Plan for the next shift.' }).waitFor();

    for (const route of ['/platform', '/solutions', '/technology', '/ai-agents', '/about', '/research', '/privacy', '/terms', '/contact', '/request-demo', '/forgot-password', '/reset-password']) {
      const response = await desktop.request.get(baseURL + route);
      assert.equal(response.status(), 200, route);
      assert.match(await response.text(), /class="ns-detail-core"/, route + ' has the shared hero effect');
    }
    const missing = await desktop.goto(baseURL + '/audit-missing-page');
    assert.equal(missing.status(), 404);
    await desktop.getByRole('heading', { name: 'This page moved or no longer exists.' }).waitFor();
    await desktop.locator('.ns-detail-core .ns-core').waitFor();

    await desktop.goto(baseURL + '/platform');
    await desktop.screenshot({ path: path.join(output, 'platform-desktop.png'), animations: 'disabled' });

    await desktop.goto(baseURL + '/request-demo');
    await desktop.getByLabel('Full name').fill('NeuroStack browser audit');
    await desktop.getByLabel('Work email').fill('audit@example.com');
    await desktop.getByLabel('What would you like to explore?').fill('Local isolated browser smoke test for the demo form.');
    await desktop.getByRole('checkbox').check();
    await desktop.getByRole('button', { name: 'Request a demo' }).click();
    await desktop.getByRole('status').filter({ hasText: 'Your request was received.' }).waitFor();
    await desktop.goto(baseURL + '/contact');
    await desktop.getByLabel('Full name').fill('NeuroStack browser audit');
    await desktop.getByLabel('Work email').fill('audit@example.com');
    await desktop.getByLabel('How can we help?').fill('Local isolated browser smoke test for the contact form.');
    await desktop.getByRole('checkbox').check();
    await desktop.getByRole('button', { name: 'Send message' }).click();
    await desktop.getByRole('status').filter({ hasText: 'Your request was received.' }).waitFor();
    console.log('Contact and demo receipts confirmed by browser.');

    await desktop.goto(baseURL + '/dashboard');
    await desktop.waitForURL('**/login');
    assert.equal(await desktop.locator('.ns-access-core .ns-core').count(), 1);
    await desktop.screenshot({ path: path.join(output, 'signin-desktop.png'), animations: 'disabled' });

    if (process.env.NEUROSTACK_TEST_USER && process.env.NEUROSTACK_TEST_PASSWORD) {
      await desktop.getByLabel('Email or username').fill(process.env.NEUROSTACK_TEST_USER);
      await desktop.getByLabel('Password', { exact: true }).fill('invalid-password-audit');
      await desktop.getByRole('button', { name: 'Sign in', exact: true }).click();
      await desktop.getByRole('alert').filter({ hasText: 'details were not accepted' }).waitFor();
      await desktop.getByLabel('Password', { exact: true }).fill(process.env.NEUROSTACK_TEST_PASSWORD);
      await desktop.getByRole('button', { name: 'Sign in', exact: true }).click();
      await desktop.waitForURL('**/dashboard');
      const summary = await desktop.request.get(baseURL + '/service/dashboard/summary');
      assert.equal(summary.status(), 200, 'authenticated dashboard data request');
      for (const collection of ['products', 'inventory', 'sales', 'expenses']) {
        const response = await desktop.request.get(baseURL + '/service/' + collection, { maxRedirects: 0 });
        assert.equal(response.status(), 200, collection + ' loads without a backend redirect');
      }
      const cookies = await desktop.context().cookies();
      assert.equal(cookies.find(cookie => cookie.name === 'neurostack_session')?.httpOnly, true);
      assert.equal(await desktop.evaluate(() => localStorage.getItem('token')), null);
      await desktop.getByRole('heading', { name: 'Operational overview' }).waitFor();
      await desktop.getByRole('status').filter({ hasText: 'Loading warehouse records' }).first().waitFor({ state: 'hidden' });
      const workspace = desktop.locator('.ns-workspace');
      const themeButton = desktop.getByRole('button', { name: 'Toggle theme' });
      await themeButton.waitFor();
      assert.match(await themeButton.getAttribute('title'), /DARK \(dark\)/);
      assert.equal(await workspace.evaluate(shell => getComputedStyle(shell).backgroundColor), 'rgb(9, 11, 17)');
      assert.equal(await desktop.locator('.ns-workspace-header .ns-core').count(), 1);
      assert.equal(await desktop.locator('.ns-workspace-main .ns-enter').evaluate(el => getComputedStyle(el).animationName), 'ns-content-in');
      const cdp = await desktop.context().newCDPSession(desktop);
      const screenshot = await cdp.send('Page.captureScreenshot', { format: 'png' });
      await fs.writeFile(path.join(output, 'workspace-desktop.png'), Buffer.from(screenshot.data, 'base64'));

      await themeButton.click();
      await desktop.getByRole('button', { name: 'Light', exact: true }).click();
      assert.equal(await workspace.evaluate(shell => getComputedStyle(shell).backgroundColor), 'rgb(243, 246, 253)');
      await desktop.screenshot({ path: path.join(output, 'workspace-light.png'), animations: 'disabled' });
      await desktop.reload();
      await themeButton.waitFor();
      assert.match(await themeButton.getAttribute('title'), /LIGHT \(light\)/);
      await themeButton.click();
      await desktop.getByRole('button', { name: 'System', exact: true }).click();
      await desktop.emulateMedia({ colorScheme: 'dark' });
      await desktop.waitForFunction(() => document.documentElement.classList.contains('dark'));

      await desktop.getByRole('link', { name: 'Products', exact: true }).click();
      await desktop.waitForURL('**/products');
      assert.equal(await desktop.locator('.ns-workspace-main .ns-enter').evaluate(el => getComputedStyle(el).animationName), 'ns-content-in');

      await desktop.setViewportSize({ width: 390, height: 844 });
      await desktop.emulateMedia({ reducedMotion: 'reduce' });
      assert.equal(await desktop.locator('.ns-workspace-main .ns-enter').evaluate(el => getComputedStyle(el).animationName), 'none');
      await desktop.locator('.ns-workspace-header .ns-core').waitFor();
      const mobileWorkspace = await workspace.evaluate(shell => {
        const main = shell.querySelector('main');
        return { viewport: innerWidth, width: shell.clientWidth, content: main.scrollWidth, main: main.clientWidth };
      });
      assert.equal(mobileWorkspace.width, mobileWorkspace.viewport);
      assert.equal(mobileWorkspace.content, mobileWorkspace.main);
      await desktop.getByRole('button', { name: 'Open workspace navigation' }).click();
      await desktop.getByRole('link', { name: 'Website inquiries', exact: true }).click();
      await desktop.waitForURL('**/inquiries');
      await desktop.getByText('Local isolated browser smoke test for the demo form.', { exact: true }).first().waitFor();
      await desktop.getByText('Local isolated browser smoke test for the contact form.', { exact: true }).first().waitFor();
      await desktop.screenshot({ path: path.join(output, 'workspace-mobile.png'), animations: 'disabled' });
      await desktop.setViewportSize({ width: 1440, height: 1000 });
      const websocket = await desktop.evaluate(() => new Promise(resolve => {
        const url = new URL('/service/iot/ws', window.location.origin);
        url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
        const socket = new WebSocket(url);
        const deadline = setTimeout(() => { socket.close(); resolve(false); }, 4000);
        socket.addEventListener('open', () => socket.send('ping'), { once: true });
        socket.addEventListener('message', function receive(event) {
          if (event.data !== 'pong') return;
          clearTimeout(deadline);
          socket.close();
          resolve(true);
        });
        socket.addEventListener('error', () => { clearTimeout(deadline); resolve(false); }, { once: true });
      }));
      assert.equal(websocket, true, 'authenticated IoT socket returned pong');
      await desktop.getByRole('button', { name: 'Sign out', exact: true }).click();
      await desktop.waitForURL('**/login');
      const denied = await desktop.request.get(baseURL + '/service/dashboard/summary');
      assert.equal(denied.status(), 401, 'expired sign-out must block protected data');
      console.log('Valid and invalid sign-in, authenticated dashboard and IoT ping, and sign-out verified.');
    }

    const mobile = await browser.newPage({
      viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true,
      deviceScaleFactor: 1, reducedMotion: 'reduce',
    });
    await observeLoad(mobile);
    await mobile.goto(baseURL);
    await mobile.locator('.ns-home-poster').evaluate(img => img.decode());
    const metrics = await mobile.evaluate(() => ({
      width: innerWidth,
      pageWidth: document.documentElement.scrollWidth,
      scrollBehavior: getComputedStyle(document.documentElement).scrollBehavior,
    }));
    assert.equal(metrics.pageWidth, metrics.width);
    assert.equal(metrics.scrollBehavior, 'auto');
    await mobile.screenshot({ path: path.join(output, 'homepage-mobile.png'), fullPage: true });
    const mobileLoad = await mobile.evaluate(() => window.neuroLoadMetrics);
    await mobile.locator('.ns-mobile-nav summary').click();
    await mobile.getByRole('navigation', { name: 'Mobile navigation' }).getByRole('link', { name: 'Technology' }).click();
    await mobile.waitForURL('**/technology');
    assert.equal(await mobile.locator('.ns-detail-hero .ns-enter').evaluate(el => getComputedStyle(el).animationName), 'none');
    assert.equal(await mobile.evaluate(() => document.documentElement.scrollWidth), 390);
    assert.deepEqual(pageErrors, []);
    console.log('Local homepage load sample:', JSON.stringify({ desktop: desktopLoad, mobile: mobileLoad }));
    console.log('Public pages, mobile navigation, reduced motion, no horizontal overflow, and custom 404 verified.');
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
