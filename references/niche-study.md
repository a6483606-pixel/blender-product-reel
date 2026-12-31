# Studying a page

Goal: know which *problem* gets views on this page, and what the best video leaves out. About 15 minutes of work.

Contents: 1 the reel, 2 the whole page, 3 reading the numbers, 4 comments, 5 the product, 6 what to tell the user

Look only at what is public in the browser. If a sign-in wall appears, close the pop-up if the page allows it, or ask the user to sign in themselves; never type their password. If the site refuses, ask for screenshots or a screen recording. The snippets below were written for Instagram's page in late 2026; the idea survives when the markup changes, so adapt the selectors.

## 1. The reel, frame by frame

A reel can't be judged from its cover. Draw frames onto a canvas over the page, then take a screenshot:

```js
const v=document.querySelector('video'); v.pause(); const n=18,W=270,H=480;
const c=document.createElement('canvas'); c.width=W*6; c.height=H*Math.ceil(n/6); const g=c.getContext('2d');
for(let i=0;i<n;i++){const t=.05+i*(v.duration-.2)/(n-1); v.currentTime=t;
  await new Promise(r=>{v.addEventListener('seeked',r,{once:true});setTimeout(r,2000)}); await new Promise(r=>setTimeout(r,80));
  g.drawImage(v,(i%6)*W,Math.floor(i/6)*H,W,H); g.fillStyle='lime'; g.font='22px sans-serif'; g.fillText(t.toFixed(2),(i%6)*W+6,Math.floor(i/6)*H+24);}
c.style='position:fixed;left:0;top:0;width:100vw;z-index:2147483647;background:#000'; document.body.append(c); v.duration
```

Then crop close-ups of the product at the sharpest moments (`drawImage` with a source rectangle); you'll model from these. Write down:

- second by second, what happens and which text is on screen
- the hook: who is addressed in the first 1.5 seconds?
- where it ends. **Is there proof, or does it stop just before?**

## 2. The whole page

Open the reels tab, scroll to the end and collect link, views and cover:

```js
window.__m=new Map(); let still=0,last=0;
for(let i=0;i<40&&still<3;i++){document.querySelectorAll('a[href*="/reel/"]').forEach(a=>{const bg=[...a.querySelectorAll('*')].map(e=>getComputedStyle(e).backgroundImage).find(b=>b&&b.includes('url'));
  __m.set(a.getAttribute('href').split('/reel/')[1],{v:a.innerText.replace(/\n/g,'|'),bg})}); scrollTo(0,document.documentElement.scrollHeight);
  await new Promise(r=>setTimeout(r,1200)); still=__m.size===last?still+1:0; last=__m.size}
[...__m].map(([k,x])=>k+' '+x.v)
```

Show covers and counts side by side, so you can name each video's topic:

```js
const o=document.createElement('div'); o.style='position:fixed;inset:0;z-index:2147483647;background:#000;display:grid;grid-template-columns:repeat(8,1fr);grid-auto-rows:25%;gap:2px'; let i=0;
for(const [k,x] of __m){const d=document.createElement('div'); d.style.cssText='background-size:cover;background-position:center;position:relative'; d.style.backgroundImage=x.bg;
  const s=document.createElement('b'); s.textContent=(++i)+': '+x.v; s.style='position:absolute;left:0;top:0;background:#000;color:#0f0;font:bold 20px sans-serif'; d.append(s); o.append(d)} document.documentElement.append(o)
```

For the top five and a few flops, open the reel and read its caption.

## 3. Reading the numbers

- Compare **medians**, not averages. One viral reel drags an average anywhere.
- Group by the *problem* the video solves, not by object. A page's "car videos" may really be one fix for one annoying car feature, while another car video flops.
- Newer reels have had less time. Don't call a three-day-old video a failure.
- Check style too: do polished studio clips beat phone clips here? If they flop, make the CGI feel like a real place first and an advert second.
- Say how many reels you could see and that older ones may be missing.

Table for the user: topic, number of reels, median views, best.

## 4. Comments

On the best two or three: what do people ask (how to order, does it fit model X, is it safe)? Each repeated question is a caption, a shot or a pinned comment. Doubts matter most, because the reel can answer them.

## 5. The product

Open the shop page. Many shops run on Shopify, where `fetch('/products/<name>.js')` returns title, price, variants and all photos. Note price, pack size, exact name, material, finish and which models it fits. Work out proportions from photos by comparing with something of known size next to it. Real measurements beat estimates, so ask for them, but don't stop work for them.

If the shop and the reel disagree (two sizes on the site, one in the video), tell the user.

## 6. What to tell the user

Under a page: the finding in one sentence, the table, why the winner works, what it leaves out, your concept (`story.md`) and the open questions. Correct the user's theory gently and with numbers.
