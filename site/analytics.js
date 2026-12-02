// Google Analytics 4 for every page. Put Embedding's own measurement ID here (Google Analytics > Admin >
// Data streams > Web > Measurement ID, it looks like G-XXXXXXXXXX). While it is empty nothing loads and nothing is tracked.
// The site used to load GTM-TQ954FQ, which belongs to Root Ventures (copied over when the old site was forked), not to us.
// The security policy in netlify.toml allows Google's analytics domains and nothing else.
const GA_ID = 'G-786DLB093X';

if (/^G-[A-Z0-9]+$/.test(GA_ID)) {
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { dataLayer.push(arguments); };
  gtag('js', new Date());
  gtag('config', GA_ID);
  const s = document.createElement('script');
  s.async = true;
  s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
  document.head.appendChild(s);
}
