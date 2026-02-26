
// Immediate style pre-apply to avoid flash (runs before DOMContentLoaded)
(function(){
  try {
    var stored = localStorage.getItem('ui-style') || 'a';
    var map = {a:'theme-a', b:'theme-b', c:'theme-c', d:'theme-d'};
    document.body.classList.remove('theme-a','theme-b','theme-c','theme-d');
    document.body.classList.add(map[stored] || 'theme-a');
  } catch(e) {}
})();

/* FINAL script.js — Theme switcher, interactions, tilt, parallax, loader */
(() => {
  'use strict';
  const $ = s => document.querySelector(s);
  const $$ = s => Array.from(document.querySelectorAll(s));
  const STYLE_KEY = 'ui-style';
  const DEFAULT = localStorage.getItem(STYLE_KEY) || 'a';

  function applyStyle(style){
    document.body.classList.remove('theme-a','theme-b','theme-c','theme-d');
    const key = (style||'a').toLowerCase();
    const mapping = { a:'theme-a', b:'theme-b', c:'theme-c', d:'theme-d' };
    document.body.classList.add(mapping[key] || 'theme-a');
    localStorage.setItem(STYLE_KEY, key);
    const label = $('#styleLabel'); if(label){ const map = { a:'Style A', b:'Style B', c:'Style C', d:'Style D' }; label.innerText = map[key]; }
  }

  function initStyleSwitcher(){
    const switcher = $('#styleSwitcher'); if(!switcher) return;
    const btn = $('#styleBtn'); const menu = $('#styleMenu'); const items = $$('.style-item');
    btn.addEventListener('click', e => { e.stopPropagation(); menu.classList.toggle('show'); });
    document.addEventListener('click', () => menu.classList.remove('show'));
    items.forEach(it => it.addEventListener('click', () => { applyStyle(it.dataset.style); menu.classList.remove('show'); }));
    // keyboard support
    btn.addEventListener('keydown', (e) => { if(e.key === 'Enter' || e.key === ' ') { e.preventDefault(); menu.classList.toggle('show'); } });
  }

  function initLoader(){
    const loader = $('#pageLoader');
    window.addEventListener('load', () => {
      if(loader){ loader.style.opacity = '0'; loader.style.pointerEvents = 'none'; setTimeout(()=> loader.classList.add('hidden'), 420); }
      document.body.classList.add('page-loaded');
    });
    // fade on page links
    $$('a[href]').forEach(link => {
      const href = link.getAttribute('href') || '';
      if(!href.endsWith('.html')) return;
      link.addEventListener('click', (e) => {
        if(e.metaKey || e.ctrlKey || link.target === '_blank') return;
        e.preventDefault();
        document.body.classList.remove('page-loaded');
        setTimeout(() => { window.location.href = href; }, 320);
      });
    });
  }

  function initAnchors(){
    $$('nav a').forEach(link => {
      const href = link.getAttribute('href') || '';
      if(!href.startsWith('#')) return;
      link.addEventListener('click', (e) => {
        e.preventDefault();
        const t = document.querySelector(href);
        if(t) t.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
    });
  }

  function initReveal(){
    const reveals = $$('.reveal');
    if(!reveals.length) return;
    const obs = new IntersectionObserver((entries) => { entries.forEach(en => { if(en.isIntersecting) en.target.classList.add('visible'); }); }, { threshold: 0.12 });
    reveals.forEach(el => obs.observe(el));
  }

  function initTilt(){
    const els = $$('[data-tilt]');
    els.forEach(el => {
      el.addEventListener('mousemove', (ev) => {
        const r = el.getBoundingClientRect();
        const x = (ev.clientX - r.left) / r.width;
        const y = (ev.clientY - r.top) / r.height;
        const ry = (x - 0.5) * 12;
        const rx = (0.5 - y) * 12;
        el.style.transform = `perspective(900px) rotateX(${rx}deg) rotateY(${ry}deg)`;
      });
      el.addEventListener('mouseleave', () => {
        el.style.transition = '300ms ease';
        el.style.transform = 'perspective(900px) rotateX(0) rotateY(0)';
        setTimeout(()=> el.style.transition = '', 300);
      });
    });
  }

  function initParallax(){
    const cards = $$('.floating-cards .float-card');
    if(!cards.length) return;
    window.addEventListener('mousemove', (e) => {
      const cx = window.innerWidth / 2, cy = window.innerHeight / 2;
      cards.forEach((card, i) => {
        const s = 32 + i * 6;
        const x = (cx - e.clientX) / s;
        const y = (cy - e.clientY) / s;
        card.style.transform = `translate3d(${x}px, ${y}px, 0)`;
      });
    });
  }

  function initSlider(){
    const track = $('#sliderTrack');
    if(!track) return;
    const items = $$('.slider-item'); if(!items.length) return;
    const prev = $('#prev'), next = $('#next'); let idx = 0;
    const update = () => { const w = items[0].offsetWidth + 16; const max = Math.max(0, items.length - 3); idx = Math.max(0, Math.min(idx, max)); track.style.transform = `translateX(-${idx * w}px)`; };
    prev?.addEventListener('click', () => { idx--; update(); }); next?.addEventListener('click', () => { idx++; update(); }); window.addEventListener('resize', update); update();
  }

  function initCompare(){
    $$('.compare-card').forEach(c => c.addEventListener('click', () => c.animate([{transform:'scale(1)'},{transform:'scale(1.03)'},{transform:'scale(1)'}], { duration: 300 } )));
  }

  function initAll(){
    applyStyle(DEFAULT);
    initStyleSwitcher();
    initLoader();
    initAnchors();
    initReveal();
    initTilt();
    initParallax();
    initSlider();
    initCompare();
    // hero fade
    const hero = document.querySelector('.hero'); if(hero){ hero.style.opacity = 0; setTimeout(()=>{ hero.style.transition='1s'; hero.style.opacity = 1; }, 150); }
  }

  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initAll); else initAll();
})();
// SIGN-IN
document.getElementById("signinForm")?.addEventListener("submit", function (e) {
  e.preventDefault();

  const email = document.getElementById("signin-email").value;
  const pass = document.getElementById("signin-pass").value;

  if (!email || !pass) return alert("Please fill all fields!");

  alert("Login successful!");
  window.location.href = "dashboard.html";
});

// SIGN-UP
document.getElementById("signupForm")?.addEventListener("submit", function (e) {
  e.preventDefault();

  const name = document.getElementById("signup-name").value;
  const email = document.getElementById("signup-email").value;
  const pass = document.getElementById("signup-pass").value;

  if (!name || !email || !pass) return alert("All fields are required!");

  alert("Account created successfully!");
  window.location.href = "signin.html";
});
