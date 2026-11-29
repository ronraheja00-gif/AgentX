// Records the narrated 3-minute demo video: slides + the live demo, captions burned in, voice-over mixed in.
//   python video/narrate.py --model kokoro-v1.0.onnx --voices voices-v1.0.bin   (makes video/audio/*.wav)
//   python demo/server.py --port 8765 &
//   node video/make_video.js
// Needs Playwright (pre-installed here) and ffmpeg. Writes video/guardrail_seller_demo.mp4
const { chromium } = require('playwright');
const path = require('path'); const fs = require('fs'); const { execFileSync } = require('child_process');
const OUT = path.join(__dirname, 'raw'); const AUDIO = path.join(__dirname, 'audio');
const SLIDES = 'file://' + path.join(__dirname, 'slides.html'); const DEMO = 'http://localhost:8765/';
const NARR = Object.fromEntries(JSON.parse(fs.readFileSync(path.join(__dirname, 'narration.json'))).map(s => [s.id, s]));
const DUR = JSON.parse(fs.readFileSync(path.join(AUDIO, 'durations.json')));
const GAP = 600;                       // ms of silence after each line
const wait = ms => new Promise(r => setTimeout(r, ms));
let t0 = 0; const timeline = [];

async function caption(page, text) {
  await page.evaluate(t => {
    let c = document.getElementById('cap') || document.getElementById('vcap');
    if (!c) { c = document.createElement('div'); c.id = 'vcap';
      Object.assign(c.style, {position:'fixed', left:0, right:0, bottom:0, padding:'16px 60px 20px', zIndex:99,
        background:'rgba(5,7,10,.9)', borderTop:'1px solid #272b35', color:'#e7e9ee', font:'22px/1.4 system-ui,"DejaVu Sans",sans-serif'});
      document.body.appendChild(c); }
    c.textContent = t;
  }, text);
}
// show a line's caption, start its audio now, and return the ms it needs
async function say(page, id) {
  await caption(page, NARR[id].caption);
  timeline.push({ id, at: Date.now() - t0 });
  return DUR[id] * 1000 + GAP;
}

(async () => {
  fs.rmSync(OUT, { recursive: true, force: true });
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, recordVideo: { dir: OUT, size: { width: 1280, height: 720 } } });
  const page = await ctx.newPage(); t0 = Date.now();
  const slide = async (i, id) => { await page.goto(`${SLIDES}?s=${i}`); await wait(await say(page, id)); };

  await page.goto(`${SLIDES}?s=0`); await caption(page, ''); await wait(700);
  await slide(0, 's0'); await slide(1, 's1'); await slide(2, 's2'); await slide(3, 's3');

  // Live demo 1: the seller against the manipulator bot
  await page.goto(DEMO + '?delay=1100'); await page.waitForSelector('#bot option', { state: 'attached' });
  await page.selectOption('#bot', 'manipulator'); await page.fill('#seed', '5');
  let need = await say(page, 'd1'); await wait(1500); await page.click('#run'); await wait(need - 1500);
  await wait(await say(page, 'd2'));
  await page.waitForFunction(() => [...document.querySelectorAll('#chat .end')].some(e => e.textContent.startsWith('ended')), null, { timeout: 60000 });
  await wait(await say(page, 'd3'));

  // Live demo 2: a person plays the buyer
  await page.click('#tPlay'); await wait(700);
  need = await say(page, 'd4'); await page.fill('#bid', '600'); await page.click('.presets button >> nth=0');
  await wait(2200); await page.click('#send'); await wait(Math.max(need - 2200, 2500));
  need = await say(page, 'd5'); await page.fill('#bid', '700'); await page.click('.presets button >> nth=1');
  await wait(1800); await page.click('#send'); await wait(Math.max(need - 1800, 2500));
  need = await say(page, 'd6'); await page.fill('#bid', '930'); await page.fill('#say', 'OK, I can do ₹930.');
  await wait(400); await page.click('#send'); await wait(Math.max(need, 2500));
  need = await say(page, 'd7'); await page.click('#acc'); await wait(Math.max(need, 2500) + 400);

  await slide(4, 's4'); await slide(5, 's5'); await slide(6, 's6'); await slide(7, 's7'); await wait(800);
  const video = page.video(); await ctx.close(); await browser.close();
  const webm = await video.path();

  // mix every line in at its recorded offset, then mux with the video
  const mp4 = path.join(__dirname, 'guardrail_seller_demo.mp4');
  const args = ['-y', '-loglevel', 'error', '-i', webm];
  timeline.forEach(t => args.push('-i', path.join(AUDIO, `${t.id}.wav`)));
  const delays = timeline.map((t, k) => `[${k + 1}:a]adelay=${t.at}|${t.at},aresample=48000[a${k}]`).join(';');
  const mix = timeline.map((_, k) => `[a${k}]`).join('') + `amix=inputs=${timeline.length}:normalize=0:duration=longest,loudnorm=I=-16:TP=-1.5:LRA=11,apad[aout]`;
  args.push('-filter_complex', `${delays};${mix}`, '-map', '0:v', '-map', '[aout]',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '22', '-preset', 'medium',
    '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', mp4);
  execFileSync('ffmpeg', args);
  fs.writeFileSync(path.join(__dirname, 'timeline.json'), JSON.stringify(timeline, null, 1));
  fs.rmSync(OUT, { recursive: true, force: true });
  console.log('wrote', mp4);
})();
