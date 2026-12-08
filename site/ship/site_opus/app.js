/* chhk — launch site behaviour
   reveal, section state, relay animation, reservation stub.
   no dependencies, no network calls. */

(function () {
  'use strict';
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));

  /* ---------- top bar state + progress ---------- */
  const bar = $('#topbar');
  const prog = $('.progress i');
  const onScroll = () => {
    const y = window.scrollY || 0;
    bar.classList.toggle('scrolled', y > 24);
    const h = document.documentElement.scrollHeight - window.innerHeight;
    if (prog) prog.style.width = (h > 0 ? Math.min(100, (y / h) * 100) : 0) + '%';
  };
  onScroll();
  addEventListener('scroll', onScroll, { passive: true });

  /* ---------- reveal ---------- */
  const revealEls = $$('.reveal');
  if (reduce || !('IntersectionObserver' in window)) {
    revealEls.forEach((el) => el.classList.add('in'));
  } else {
    document.documentElement.classList.add('js-io');
  const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) {
          e.target.classList.add('in');
          io.unobserve(e.target);
        }
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    revealEls.forEach((el) => io.observe(el));
    // failsafe: if IO hasn't revealed within 1200ms (headless capture, quirky
    // viewports, layout races), reveal everything — content must never stay hidden.
    setTimeout(() => {
      revealEls.forEach((el) => {
        if (!el.classList.contains('in')) {
          el.classList.add('in');
          io.unobserve(el);
        }
      });
    }, 1200);
  }

  /* ---------- section rail + nav state ---------- */
  const sections = $$('[data-section]');
  const links = $$('[data-rail]');
  const navLinks = $$('.nav a');
  if ('IntersectionObserver' in window) {
    const spy = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        const id = e.target.id;
        links.forEach((l) => l.classList.toggle('on', l.getAttribute('data-rail') === id));
        navLinks.forEach((l) => {
          const on = l.getAttribute('href') === '#' + id;
          l.style.color = on ? 'var(--sand)' : '';
        });
      });
    }, { rootMargin: '-42% 0px -52% 0px', threshold: 0 });
    sections.forEach((s) => spy.observe(s));
  }

  /* ---------- ticker: duplicate for a seamless -50% loop ---------- */
  const track = $('.ticker-track');
  if (track) {
    Array.from(track.children).forEach((child) => track.appendChild(child.cloneNode(true)));
  }

  /* ---------- mesh relay animation ---------- */
  const token = $('#hopToken');
  const halo = $('#hopHalo');
  const logBody = $('#logBody');
  const stage = $('#meshStage');
  const pts = [[300, 250], [640, 270], [980, 300], [1150, 220]];
  const hopMs = 240;
  const holdMs = 2100;

  const logEvents = [
    ['18:42:07', 'N01', 'SEAL · 9f2c…a71b', true],
    ['18:42:07', 'N03', 'VERIFY OK · HOP 1/3', false],
    ['18:42:07', 'N05', 'VERIFY OK · HOP 2/3', false],
    ['18:42:08', 'N06', 'DELIVERED · STORED', true],
    ['18:42:08', 'N06', 'NOTIFIER · ALL WELL', true]
  ];

  const line = (ev, fresh) => {
    const el = document.createElement('div');
    el.className = 'log-line' + (fresh ? ' new' : '');
    el.innerHTML = '<span class="t">' + ev[0] + '</span><span class="n">' +
      ev[1] + '</span><span class="m' + (ev[3] ? ' ok' : '') + '">' + ev[2] + '</span>';
    return el;
  };

  const staticLog = () => {
    if (!logBody) return;
    logBody.innerHTML = '';
    logEvents.forEach((ev) => logBody.appendChild(line(ev, false)));
  };

  if (token && halo && logBody) {
    if (reduce) {
      token.setAttribute('cx', pts[3][0]);
      token.setAttribute('cy', pts[3][1]);
      halo.setAttribute('cx', pts[3][0]);
      halo.setAttribute('cy', pts[3][1]);
      staticLog();
    } else {
      let start = performance.now();
      let shown = -1;
      let running = true;

      const showUpTo = (n) => {
        if (n === shown) return;
        shown = n;
        logBody.innerHTML = '';
        for (let i = 0; i <= n && i < logEvents.length; i++) {
          logBody.appendChild(line(logEvents[i], i === n));
        }
        logBody.appendChild(Object.assign(document.createElement('span'), { className: 'cursor' }));
      };

      const frame = (now) => {
        if (!running) return;
        const t = now - start;
        const travel = hopMs * 3;
        if (t < travel) {
          const seg = Math.min(2, Math.floor(t / hopMs));
          const local = (t - seg * hopMs) / hopMs;
          const a = pts[seg], b = pts[seg + 1];
          const x = a[0] + (b[0] - a[0]) * local;
          const y = a[1] + (b[1] - a[1]) * local;
          token.setAttribute('cx', x);
          token.setAttribute('cy', y);
          halo.setAttribute('cx', x);
          halo.setAttribute('cy', y);
          showUpTo(Math.min(2, seg));
        } else if (t < travel + holdMs) {
          token.setAttribute('cx', pts[3][0]);
          token.setAttribute('cy', pts[3][1]);
          halo.setAttribute('cx', pts[3][0]);
          halo.setAttribute('cy', pts[3][1]);
          showUpTo(4);
        } else {
          start = now;
          shown = -1;
        }
        requestAnimationFrame(frame);
      };
      requestAnimationFrame(frame);

      if ('IntersectionObserver' in window) {
        new IntersectionObserver((entries) => {
          entries.forEach((e) => {
            running = e.isIntersecting;
            if (running) { start = performance.now(); requestAnimationFrame(frame); }
          });
        }, { threshold: 0.05 }).observe(stage);
      }
    }
  }

  /* ---------- reservation (local only) ---------- */
  const form = $('#reserveForm');
  const note = $('#formNote');
  const email = $('#email');
  if (form && note) {
    try {
      const saved = localStorage.getItem('chhk-reserve');
      if (saved) {
        note.textContent = 'A place is held in this browser for ' + saved + '. Nothing was sent.';
        note.classList.add('ok');
      }
    } catch (e) { /* private mode */ }

    form.addEventListener('submit', (ev) => {
      ev.preventDefault();
      const value = (email.value || '').trim();
      const valid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
      if (!valid) {
        note.textContent = 'That address does not look like it would survive a hop. Try again.';
        note.classList.remove('ok');
        email.focus();
        return;
      }
      try { localStorage.setItem('chhk-reserve', value); } catch (e) { /* private mode */ }
      note.textContent = 'Slot 08 is held in this browser for ' + value + '. The real list opens with the first batch; nothing left this page.';
      note.classList.add('ok');
      const btn = form.querySelector('button');
      btn.textContent = 'Held ✓';
      btn.style.background = 'var(--sand)';
    });
  }

  /* ---------- quiet pointer parallax on the hero device ---------- */
  const device = $('.device-wrap');
  if (device && !reduce && matchMedia('(pointer:fine)').matches) {
    let tx = 0, ty = 0, cx = 0, cy = 0, raf = 0;
    const loop = () => {
      cx += (tx - cx) * 0.06;
      cy += (ty - cy) * 0.06;
      device.style.transform = 'translate3d(' + cx.toFixed(2) + 'px,' + cy.toFixed(2) + 'px,0)';
      if (Math.abs(tx - cx) > 0.05 || Math.abs(ty - cy) > 0.05) raf = requestAnimationFrame(loop);
      else raf = 0;
    };
    addEventListener('pointermove', (e) => {
      const r = device.getBoundingClientRect();
      const dx = (e.clientX - (r.left + r.width / 2)) / innerWidth;
      const dy = (e.clientY - (r.top + r.height / 2)) / innerHeight;
      tx = Math.max(-7, Math.min(7, dx * 14));
      ty = Math.max(-7, Math.min(7, dy * 14));
      if (!raf) raf = requestAnimationFrame(loop);
    }, { passive: true });
  }
})();
