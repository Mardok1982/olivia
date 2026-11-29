'use strict';
showMenu();

/* da web app installata (GitHub Pages) il gioco resta disponibile anche senza internet */
if ('serviceWorker' in navigator && window.top === window && /^(https:|http:\/\/localhost)/.test(location.href)) {
  addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));
}
