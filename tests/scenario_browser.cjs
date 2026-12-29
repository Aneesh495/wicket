"use strict";
const assert = require("node:assert/strict");
const path = require("node:path");
const { createRequire } = require("node:module");
const { chromium } = process.env.PLAYWRIGHT_ROOT
  ? createRequire(path.resolve(process.env.PLAYWRIGHT_ROOT, "package.json"))("playwright")
  : require("playwright");

async function main() {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined });
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(process.env.WICKET_SITE_URL || "http://127.0.0.1:8765/docs/");
    await page.locator("#scenarioRuns").waitFor({ state: "visible" });
    await page.waitForFunction(() => !document.querySelector("#scenarioControls").disabled);
    const runs = page.locator("#scenarioRuns"), wicket = page.locator("#scenarioWicket");
    const choice = page.locator("#scenarioChoice"), projected = page.locator("#scenarioProjected");
    assert.equal(await runs.inputValue(), "4");
    assert.equal(await wicket.inputValue(), "0");
    await runs.focus();
    await runs.press("End");
    assert.equal(await runs.inputValue(), "6");
    assert.match(await choice.textContent(), /6 runs/);
    await page.keyboard.press("Tab");
    assert.equal(await wicket.evaluate(el => document.activeElement === el), true);
    await wicket.press("End");
    assert.equal(await wicket.inputValue(), "1");
    assert.match(await choice.textContent(), /6 runs.*wicket/);
    assert.match(await projected.textContent(), /^\d+(\.\d+)?%$/);
    assert.match(await page.locator("#scenarioAnnouncement").textContent(), /6 runs.*projected win chance/);
    const bounds = await page.locator("#scenarioControls").boundingBox();
    assert.ok(bounds.x >= 0 && bounds.x + bounds.width <= 390.5);
    const slider = page.locator("#ballSlider");
    await slider.focus();
    await slider.press("End");
    assert.equal(await runs.isDisabled(), true);
    assert.equal(await wicket.isDisabled(), true);
    assert.equal(await projected.textContent(), "—");
    await slider.press("Home");
    assert.equal(await runs.isEnabled(), true);
    assert.equal(await wicket.isEnabled(), true);
    assert.equal(await runs.inputValue(), "6");
    assert.equal(await wicket.inputValue(), "1");
    assert.deepEqual(errors, []);
    console.log("Actual keyboard scenario controls: 390px viewport, selection, forecast, terminal disable and recovery passed.");
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
