// Google Analytics 4 for every page. Put Embedding's own measurement ID here (Google Analytics > Admin >
// Data streams > Web > Measurement ID, it looks like G-XXXXXXXXXX). While it is empty nothing loads and nothing is tracked.
// The site used to load GTM-TQ954FQ, which belongs to Root Ventures (copied over when the old site was forked), not to us.
// The security policy in netlify.toml allows Google's analytics domains and nothing else, so keep Google Signals and
// Ads linking off in the GA property: their requests (doubleclick.net, google.com) would be blocked.
const GA_ID = 'G-786DLB093X';

// Consent Mode: no ad storage anywhere (the site runs no ads), and no analytics cookies for visitors in the EEA, the UK
// and Switzerland, whose privacy law expects consent first. GA still gets cookieless pings from them and models their numbers.
const CONSENT_REGIONS = ['AT', 'BE', 'BG', 'HR', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR', 'DE', 'GR', 'HU', 'IE', 'IT', 'LV', 'LT', 'LU',
  'MT', 'NL', 'PL', 'PT', 'RO', 'SK', 'SI', 'ES', 'SE', 'IS', 'LI', 'NO', 'GB', 'CH'];

// Not on a page that is already being sent on to the terminal (index.html marks it 'to-term'): the terminal counts that
// visit, and the referrer index.html saved is for the terminal page to use.
if (/^G-[A-Z0-9]+$/.test(GA_ID) && !document.documentElement.classList.contains('to-term')) {
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { dataLayer.push(arguments); };
  gtag('consent', 'default', { ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' });
  gtag('consent', 'default', { analytics_storage: 'denied', region: CONSENT_REGIONS });
  gtag('js', new Date());
  // A first visit to the home page is sent on to the terminal before this file loads there, which would make every such
  // visitor look like they came from our own home page. The home page keeps the real referrer for this one page view.
  // GA reads document.referrer itself: its tag settings override page_referrer and send_page_view in gtag('config')
  // (checked with the live tag), so this page's document.referrer is pointed back at the outside page instead.
  try {
    const ref = sessionStorage.ref;
    sessionStorage.removeItem('ref');
    if (ref) Object.defineProperty(document, 'referrer', { get: () => ref, configurable: true });
  } catch (e) {}
  gtag('config', GA_ID);
  const s = document.createElement('script');
  s.async = true;
  s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
  document.head.appendChild(s);
}
