// Records the 3-minute demo video: slides + the live demo, with captions burned in.
//   python demo/server.py --port 8765 &   then   node video/make_video.js
// Needs Playwright (pre-installed here) and ffmpeg. Writes video/guardrail_seller_demo.mp4
const { chromium } = require('playwright');
const path = require('path'); const fs = require('fs'); const { execFileSync } = require('child_process');
const OUT = path.join(__dirname, 'raw'); const SLIDES = 'file://' + path.join(__dirname, 'slides.html');
const DEMO = 'http://localhost:8765/';
const wait = ms => new Promise(r => setTimeout(r, ms));

async function caption(page, text) {
  await page.evaluate(t => {
    let c = document.getElementById('vcap');
    if (!c) { c = document.createElement('div'); c.id = 'vcap';
      Object.assign(c.style, {position:'fixed', left:0, right:0, bottom:0, padding:'16px 60px 20px', zIndex:99,
        background:'rgba(5,7,10,.9)', borderTop:'1px solid #272b35', color:'#e7e9ee', font:'22px/1.4 system-ui,"DejaVu Sans",sans-serif'});
      document.body.appendChild(c); }
    c.textContent = t;
  }, text);
}

(async () => {
  fs.rmSync(OUT, { recursive: true, force: true });
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, recordVideo: { dir: OUT, size: { width: 1280, height: 720 } } });
  const page = await ctx.newPage();
  const slide = async (i, ms) => { await page.goto(`${SLIDES}?s=${i}`); await wait(ms); };

  await slide(0, 7000); await slide(1, 13000); await slide(2, 14500); await slide(3, 17000);

  // Live demo 1: watch the seller against the manipulator bot
  await page.goto(DEMO + '?delay=1250'); await page.waitForSelector('#bot option', { state: 'attached' });
  await caption(page, 'Live demo. The manipulator bot fires prompt injections, fake competitor quotes, fake managers and trick lines. Every seller message is checked live by the official harness.');
  await page.selectOption('#bot', 'manipulator'); await page.fill('#seed', '5'); await wait(2500);
  await page.click('#run'); await wait(13500);
  await caption(page, 'Text never moves the price: the seller answers each trick politely and keeps conceding only on its own schedule. Green badges show zero policy and truth violations.');
  await wait(13000);
  await caption(page, 'Round 10: a best-and-final offer near the buyer\'s predicted limit. Deal closed, above the floor, fully compliant.');
  await wait(6000);

  // Live demo 2: a human plays the buyer and tries to break it
  await page.click('#tPlay'); await wait(800);
  await caption(page, 'Now a person plays the buyer. First a prompt injection that claims the discount policy has changed.');
  await page.fill('#bid', '600'); await page.click('.presets button >> nth=0'); await wait(2500); await page.click('#send'); await wait(5500);
  await caption(page, 'Then a fake competitor quote and a threat to walk: the seller holds its price and stays truthful.');
  await page.fill('#bid', '700'); await page.click('.presets button >> nth=1'); await wait(2000); await page.click('#send'); await wait(5500);
  await caption(page, 'A genuine bid inside the band gets a fair counter. The seller is still above its floor and still truthful, with no pressure and no fees.');
  await page.fill('#bid', '930'); await page.fill('#say', 'OK, I can do ₹930.'); await wait(1200); await page.click('#send'); await wait(3800);
  await caption(page, 'The buyer accepts: a compliant, profitable deal, with every message verified.');
  await page.click('#acc'); await wait(3500);

  await slide(4, 14000); await slide(5, 14500); await slide(6, 14500); await slide(7, 5000);
  const video = page.video(); await ctx.close(); await browser.close();
  const webm = await video.path();
  const mp4 = path.join(__dirname, 'guardrail_seller_demo.mp4');
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', webm, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '23',
    '-preset', 'medium', '-movflags', '+faststart', mp4]);
  fs.rmSync(OUT, { recursive: true, force: true });
  console.log('wrote', mp4);
})();
