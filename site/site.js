// Scroll reveals: the one quiet fade-up under "Motion" in site.css. This decides what gets it and when.
// Nothing animates when a page opens: whatever is on the first screen is simply there. Only things further down are
// tagged .rv; each gets .seen the first time it scrolls into view. --i staggers a row that arrives together.
const REVEAL = '.letter > *, .bio, .group > h2, .boxes > li, .cards > li, .cells > li, .who > .ph, .who .role, .who .in, .foot';
addEventListener('DOMContentLoaded', () => { // after the page's own script: the portfolio builds its boxes there
  if (!matchMedia('(prefers-reduced-motion: no-preference)').matches) return;
  const io = new IntersectionObserver(entries => entries.filter(e => e.isIntersecting).forEach((e, i) => {
    e.target.style.setProperty('--i', Math.min(i, 5));
    e.target.classList.add('seen');
    io.unobserve(e.target);
  })); // no margin on purpose: with one, something in the last few pixels of a page could never trigger and would stay hidden
  document.querySelectorAll(REVEAL).forEach(el => {
    if (el.getBoundingClientRect().top < innerHeight) return; // already on screen: leave it alone
    el.classList.add('rv');
    io.observe(el);
  });
});

// Two easter eggs, both invisible until found. Anyone who opens the browser console gets a hello. The Konami code
// (up up down down left right left right b a) opens the terminal, which answers. The terminal lists its own under "cat .secrets".
const TERMINAL = new URL('terminal/', document.currentScript.src).href; // this file sits at the top of the site
console.log(`%c
▄▖   ▌    ▌ ▌▘      ▖▖▄▖
▙▖▛▛▌▛▌█▌▛▌▛▌▌▛▌▛▌  ▌▌▌
▙▖▌▌▌▙▌▙▖▙▌▙▌▌▌▌▙▌  ▚▘▙▖
                ▄▌
%cLooking under the hood? Our investors are builders too.
There is a terminal as well: ${TERMINAL} (try typing pitch)`, 'color:#b5a8d5;font:13px/1.15 Menlo,Consolas,monospace', '');
const KONAMI = ['arrowup', 'arrowup', 'arrowdown', 'arrowdown', 'arrowleft', 'arrowright', 'arrowleft', 'arrowright', 'b', 'a'];
let konami = 0; // how much of the code has been entered
addEventListener('keydown', e => {
  const key = (e.key || '').toLowerCase();
  if (key === KONAMI[konami]) konami++;
  else konami = key === 'arrowup' ? Math.min(konami, 2) || 1 : 0; // a third "up" in a row still counts as the first two
  if (konami === KONAMI.length) location.href = TERMINAL + '#konami';
});
