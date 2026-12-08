document.addEventListener('DOMContentLoaded', () => {
  const root = document.documentElement;
  const navbar = document.querySelector('.navbar');
  const hamburger = document.querySelector('.hamburger');
  const navLinks = document.querySelector('.nav-links');
  const navAnchors = document.querySelectorAll('.nav-links a');
  const sections = document.querySelectorAll('section[id]');

  /* ---------- theme toggle ---------- */
  const themeMeta = document.querySelector('meta[name="theme-color"]');
  const syncThemeColor = () => {
    if (themeMeta) themeMeta.content = root.dataset.theme === 'light' ? '#f6f7fb' : '#0b0d12';
  };
  syncThemeColor();
  document.querySelector('.theme-toggle').addEventListener('click', () => {
    const next = root.dataset.theme === 'light' ? 'dark' : 'light';
    root.dataset.theme = next;
    localStorage.setItem('theme', next);
    syncThemeColor();
  });

  /* ---------- mobile menu ---------- */
  const closeMenu = () => {
    hamburger.classList.remove('active');
    navLinks.classList.remove('open');
    document.body.style.overflow = '';
  };
  hamburger.addEventListener('click', () => {
    hamburger.classList.toggle('active');
    navLinks.classList.toggle('open');
    document.body.style.overflow = navLinks.classList.contains('open') ? 'hidden' : '';
  });
  navAnchors.forEach(link => link.addEventListener('click', closeMenu));

  /* ---------- navbar state + active link ---------- */
  const onScroll = () => {
    navbar.classList.toggle('scrolled', window.scrollY > 50);
    let current = '';
    sections.forEach(section => {
      if (window.scrollY >= section.offsetTop - 140) current = section.id;
    });
    navAnchors.forEach(link => {
      link.classList.toggle('active', link.getAttribute('href') === '#' + current);
    });
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* ---------- reveal on scroll ---------- */
  const reveal = new IntersectionObserver(
    entries => entries.forEach(e => {
      if (e.isIntersecting) {
        e.target.classList.add('visible');
        reveal.unobserve(e.target);
      }
    }),
    { threshold: 0.1, rootMargin: '0px 0px -50px 0px' }
  );
  document.querySelectorAll('.fade-in').forEach(el => reveal.observe(el));

  /* ---------- language bars ---------- */
  const bars = new IntersectionObserver(
    entries => entries.forEach(e => {
      if (e.isIntersecting) {
        e.target.style.width = e.target.dataset.width;
        bars.unobserve(e.target);
      }
    }),
    { threshold: 0.3 }
  );
  document.querySelectorAll('.language-bar-fill').forEach(el => bars.observe(el));

  /* ---------- contact form (mailto: no backend needed) ---------- */
  const form = document.getElementById('contact-form');
  if (form) {
    form.addEventListener('submit', e => {
      e.preventDefault();
      const data = new FormData(form);
      const body = `${data.get('message')}\n\n— ${data.get('name')} (${data.get('email')})`;
      const url = `mailto:${form.dataset.to}?subject=${encodeURIComponent(data.get('subject'))}&body=${encodeURIComponent(body)}`;
      window.location.href = url;
    });
  }
});
