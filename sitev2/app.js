/* chhk — launch site behaviour, revision 2
   Reveal, menu, relay token, reservation stub.
   No dependencies, no network calls. */

(function () {
  'use strict';

  document.documentElement.classList.add('js');

  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));

  /* ---------- top bar ---------- */
  const bar = $('#topbar');
  if (bar) {
    const onScroll = () => bar.classList.toggle('scrolled', (window.scrollY || 0) > 10);
    onScroll();
    addEventListener('scroll', onScroll, { passive: true });
  }

  /* ---------- mobile menu ---------- */
  const menu = $('.menu');
  if (menu) {
    menu.addEventListener('click', (e) => {
      if (e.target.closest('a')) menu.open = false;
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && menu.open) {
        menu.open = false;
        const summary = $('summary', menu);
        if (summary) summary.focus();
      }
    });
  }

  /* ---------- current section in the nav ---------- */
  const navLinks = $$('.nav a');
  if (navLinks.length && 'IntersectionObserver' in window) {
    const spy = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        navLinks.forEach((l) => l.classList.toggle('on', l.getAttribute('href') === '#' + e.target.id));
      });
    }, { rootMargin: '-42% 0px -52% 0px', threshold: 0 });
    ['devices', 'mesh', 'voice', 'agents', 'specs', 'plans', 'brand'].forEach((id) => {
      const el = document.getElementById(id);
      if (el) spy.observe(el);
    });
  }

  /* ---------- reveal ---------- */
  const revealEls = $$('.reveal');
  if (reduce || !('IntersectionObserver' in window)) {
    revealEls.forEach((el) => el.classList.add('in'));
  } else {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) {
          e.target.classList.add('in');
          io.unobserve(e.target);
        }
      });
    }, { rootMargin: '0px 0px -6% 0px', threshold: 0.06 });
    revealEls.forEach((el) => io.observe(el));
    // Content must never stay hidden: reveal anything left after 1.5 s.
    setTimeout(() => {
      revealEls.forEach((el) => {
        if (!el.classList.contains('in')) {
          el.classList.add('in');
          io.unobserve(el);
        }
      });
    }, 1500);
  }

  /* ---------- ticker ---------- */
  const track = $('.band-track');
  if (track) {
    Array.from(track.children).forEach((child) => track.appendChild(child.cloneNode(true)));
  }

  /* ---------- relay token ---------- */
  const token = $('#hopToken');
  const halo = $('#hopHalo');
  const route = $('#route');
  const stage = $('#meshStage');

  if (token && halo && route && typeof route.getTotalLength === 'function') {
    const len = route.getTotalLength();
    const place = (d) => {
      const p = route.getPointAtLength(d);
      token.setAttribute('cx', p.x);
      token.setAttribute('cy', p.y);
      halo.setAttribute('cx', p.x);
      halo.setAttribute('cy', p.y);
    };

    if (reduce) {
      place(len);
    } else {
      const hop = 640, hold = 170, endHold = 1900;
      const cycle = hop * 3 + hold * 2 + endHold;
      let start = performance.now();
      let running = true;

      const frame = (now) => {
        if (!running) return;
        const t = (now - start) % cycle;
        let d;
        const travel = hop * 3 + hold * 2;
        if (t < travel) {
          const unit = hop + hold;
          const i = Math.floor(t / unit);
          const local = t - i * unit;
          const frac = Math.min(3, i + Math.min(1, local / hop));
          d = (frac / 3) * len;
        } else {
          d = len;
        }
        place(d);
        requestAnimationFrame(frame);
      };

      requestAnimationFrame(frame);

      if ('IntersectionObserver' in window && stage) {
        new IntersectionObserver((entries) => {
          entries.forEach((e) => {
            running = e.isIntersecting;
            if (running) {
              start = performance.now();
              requestAnimationFrame(frame);
            }
          });
        }, { threshold: 0.05 }).observe(stage);
      }
    }
  }


  /* ---------- parts list to clipboard ---------- */
  const copyButtons = $$('.copy-list');

  const copyText = (text) => {
    const legacy = () => new Promise((resolve, reject) => {
      const area = document.createElement('textarea');
      area.value = text;
      area.setAttribute('readonly', '');
      area.style.position = 'fixed';
      area.style.top = '-1000px';
      document.body.appendChild(area);
      area.select();
      let ok = false;
      try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      document.body.removeChild(area);
      ok ? resolve() : reject(new Error('copy blocked'));
    });
    if (navigator.clipboard && window.isSecureContext) {
      // The async Clipboard API can exist and still reject (permissions policy,
      // iframe, lost activation) — retry with the legacy path before failing.
      return navigator.clipboard.writeText(text).catch(legacy);
    }
    return legacy();
  };

  copyButtons.forEach((btn) => {
    const panel = btn.closest('.build');
    const card = btn.closest('.device-card');
    const state = $('.copy-state', panel);
    if (!panel || !card || !state) return;
    const label = btn.textContent;
    let reset = 0;

    btn.addEventListener('click', () => {
      const name = $('h3', card).textContent.trim();
      const total = $('.build-total', panel).textContent.trim();
      const lines = $$('.build-list li', panel).map((li) =>
        $('.bl-name', li).textContent.trim() + ' \u2014 ' + $('.bl-price', li).textContent.trim() +
        '\n' + $('.bl-add', li).href
      );
      const text = 'chhk ' + name + ' \u2014 full parts list (' + total + ' in parts)\n\n' +
        lines.join('\n') +
        '\n\nPrices are estimates. Each link is an Amazon search, not a cart.';

      copyText(text).then(() => {
        state.textContent = 'Parts list copied.';
        btn.textContent = 'Copied \u2713';
        clearTimeout(reset);
        reset = setTimeout(() => {
          btn.textContent = label;
          state.textContent = '';
        }, 2400);
      }).catch(() => {
        state.textContent = 'Copy blocked. Select the list instead.';
      });
    });
  });

  /* ---------- reservation (this browser only) ---------- */
  const form = $('#reserveForm');
  const note = $('#formNote');
  const email = $('#email');

  if (form && note && email) {
    try {
      const saved = localStorage.getItem('chhk-reserve');
      if (saved) {
        note.textContent = 'A place is held in this browser for ' + saved + '. Nothing was sent.';
        note.classList.add('ok');
      }
    } catch (e) { /* private mode */ }

    form.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const value = (email.value || '').trim();
      const valid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
      if (!valid) {
        note.textContent = 'That address does not look like it would survive a hop. Try again.';
        note.classList.remove('ok');
        email.setAttribute('aria-invalid', 'true');
        email.focus();
        return;
      }
      email.removeAttribute('aria-invalid');
      const btn = form.querySelector('button');
      if (btn) btn.disabled = true;
      note.textContent = 'Sending. One hop.';
      note.classList.remove('ok');
      try {
        const res = await fetch('/api/cohort', {
          method: 'POST',
          headers: { 'content-type': 'application/json' },
          body: JSON.stringify({ email: value })
        });
        const out = await res.json().catch(() => ({}));
        if (res.ok && out.ok) {
          try { localStorage.setItem('chhk-reserve', value); } catch (e) { /* private mode */ }
          note.textContent = 'You are on the list. Cookbook updates, firmware drops, a handle at first boot. Nothing else.';
          note.classList.add('ok');
          if (btn) {
            btn.textContent = 'On the list ✓';
            btn.style.background = 'var(--sand)';
          }
        } else {
          note.textContent = out.error || 'The relay dropped that one. Try again.';
          note.classList.remove('ok');
          if (btn) btn.disabled = false;
        }
      } catch (e) {
        note.textContent = 'No route to the list right now. Try again in a minute.';
        note.classList.remove('ok');
        if (btn) btn.disabled = false;
      }
    }););
  }

  /* ---------- quiet pointer parallax on the hero device ---------- */
  const device = $('.device-wrap');
  if (device && !reduce && matchMedia('(pointer:fine)').matches) {
    let tx = 0, ty = 0, cx = 0, cy = 0, raf = 0;
    const loop = () => {
      cx += (tx - cx) * 0.06;
      cy += (ty - cy) * 0.06;
      device.style.transform = 'translate3d(' + cx.toFixed(2) + 'px,' + cy.toFixed(2) + 'px,0)';
      raf = (Math.abs(tx - cx) > 0.05 || Math.abs(ty - cy) > 0.05) ? requestAnimationFrame(loop) : 0;
    };
    addEventListener('pointermove', (e) => {
      const r = device.getBoundingClientRect();
      const dx = (e.clientX - (r.left + r.width / 2)) / innerWidth;
      const dy = (e.clientY - (r.top + r.height / 2)) / innerHeight;
      tx = Math.max(-6, Math.min(6, dx * 12));
      ty = Math.max(-6, Math.min(6, dy * 12));
      if (!raf) raf = requestAnimationFrame(loop);
    }, { passive: true });
  }
})();

  /* ---------- copy buttons (agent quickstart) ---------- */
  document.querySelectorAll('.copy-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const text = btn.getAttribute('data-copy') || '';
      try { await navigator.clipboard.writeText(text); }
      catch (e) {
        const ta = document.createElement('textarea');
        ta.value = text; document.body.appendChild(ta); ta.select();
        try { document.execCommand('copy'); } catch (e2) {}
        ta.remove();
      }
      const was = btn.textContent;
      btn.textContent = 'copied'; btn.classList.add('copied');
      setTimeout(() => { btn.textContent = was; btn.classList.remove('copied'); }, 1400);
    });
  });


/* ---- OS boot frame player (protocol timing: 8 x 82.5 ms) ---- */
(function(){
  var img = document.getElementById('os-boot-frame');
  if (!img) return;
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var q = new URLSearchParams(location.search);
  var FRAMES = 8, STEP = 82.5;
  function pad(i){ return (i < 10 ? '0' : '') + i; }
  function show(i){ img.src = 'os/boot-' + pad(i) + '.svg'; }
  if (q.has('t')) {
    show(Math.min(FRAMES - 1, Math.floor((parseFloat(q.get('t')) || 0) / STEP)));
    return;
  }
  var io = new IntersectionObserver(function(es){
    es.forEach(function(e){
      if (!e.isIntersecting) return;
      io.disconnect();
      var i = 0;
      show(0);
      var timer = setInterval(function(){
        i += 1;
        if (i >= FRAMES) { clearInterval(timer); show(FRAMES - 1); return; }
        show(i);
      }, STEP);
    });
  }, {threshold: 0.4});
  io.observe(img);
})();
