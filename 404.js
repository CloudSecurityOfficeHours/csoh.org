// 404 hint. Every origin serves the 404 page in place: the address bar still
// holds the address the visitor asked for, so location.pathname is the
// missing path. When that path sits under one of the site's page directories,
// offer the hub page that lists that directory's pages.
//
// The target always comes from the fixed table below. Nothing read from the
// address is ever used as a link, so a crafted address cannot point the hint
// anywhere else.
(function () {
  const hint = document.getElementById('redirect-hint');
  const link = document.getElementById('redirect-link');
  if (!hint || !link) return;

  // Page directory -> the page that lists what is in it.
  const HUBS = {
    breaches: '/breach-timeline.html',
    meetings: '/meetings.html',
    howto: '/cloud-security-how-to.html',
    portfolio: '/cloud-security-portfolio-projects.html',
    homelab: '/cloud-security-home-lab.html',
  };

  // "/breaches/missing.html" -> "breaches". Own keys only: HUBS is a plain
  // object, and an address such as /constructor/x must not find a member
  // every object inherits.
  const dir = location.pathname.split('/')[1].toLowerCase();
  if (!Object.prototype.hasOwnProperty.call(HUBS, dir)) return;

  const target = HUBS[dir];
  link.href = target;
  link.textContent = '→ ' + target;
  hint.style.display = 'block';   // explicit, not '': the default hiding is a CSS rule
})();
