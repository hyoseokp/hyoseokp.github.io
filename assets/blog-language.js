(() => {
  const root = document.documentElement;
  const current = root.lang;
  const alternate = document.querySelector('link[rel="alternate"][hreflang="' + (current === 'ko' ? 'en' : 'ko') + '"]');
  if (!alternate) return;

  const url = new URL(location.href);
  const explicit = url.searchParams.get('lang');
  let preferred;
  if (explicit === 'en' || explicit === 'ko') {
    preferred = explicit;
    try { localStorage.setItem('blog-language', preferred); } catch {}
  } else {
    try { preferred = localStorage.getItem('blog-language'); } catch {}
    if (preferred !== 'ko' && preferred !== 'en') {
      preferred = Array.from(navigator.languages || [navigator.language],
        tag => tag.toLowerCase().split('-')[0]).find(tag => tag === 'ko' || tag === 'en') || 'en';
    }
  }
  if (current !== preferred) {
    const target = new URL(alternate.href);
    target.search = url.search;
    target.hash = url.hash;
    location.replace(target.href);
  }
  document.addEventListener('DOMContentLoaded', () => {
    for (const switcher of document.querySelectorAll('.language-picker a')) {
      switcher.addEventListener('click', () => { switcher.hash = location.hash; });
    }
  });
})();
