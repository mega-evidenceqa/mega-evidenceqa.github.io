'use strict';

// The totals and their date are part of the HTML, even with scripts disabled.
// Only loading the original country-map image records a visit.
(() => {
  document.querySelectorAll('.stats-info').forEach(link => {
    link.addEventListener('click', () => { document.getElementById('traffic-note').open = true; });
  });
  const mapImage = document.getElementById('visitor-map-image');
  const mapLink = document.getElementById('visitor-map-link');
  const mapStatus = document.getElementById('visitor-map-status');
  if (!mapImage || !mapLink || !mapStatus) return;

  // Previews, forks and automated checks must not inflate the public totals.
  if (location.origin !== 'https://mega-evidenceqa.github.io') {
    mapStatus.textContent = 'Local preview · the live visitor map is not loaded or counted.';
    return;
  }
  const optedOut = new URLSearchParams(location.search).get('stats') === 'off';
  const doNotTrack = [navigator.doNotTrack, window.doNotTrack].some(value => value === '1' || value === 'yes');
  if (optedOut || doNotTrack || navigator.globalPrivacyControl === true) {
    mapStatus.textContent = 'Your privacy settings are on. This visit is not counted.';
    return;
  }

  mapStatus.textContent = 'Loading visitor map…';
  let settled = false;
  const fail = () => {
    if (settled) return;
    settled = true;
    clearTimeout(timeout);
    mapImage.removeAttribute('src');
    mapStatus.textContent = 'The live map is unavailable. The country and region breakdown is linked below.';
  };
  const timeout = setTimeout(fail, 12000);
  mapImage.addEventListener('load', () => {
    if (settled) return;
    if (mapImage.naturalWidth < 100 || mapImage.naturalHeight < 50) return fail();
    settled = true;
    clearTimeout(timeout);
    mapLink.hidden = false;
    mapStatus.hidden = true;
  }, {once:true});
  mapImage.addEventListener('error', fail, {once:true});
  mapImage.src = mapImage.dataset.mapSrc;
})();
