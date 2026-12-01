(function () {
  var root = document.documentElement;
  try { var kept = localStorage.getItem('theme'); if (kept) root.dataset.theme = kept; } catch (e) {}
  document.getElementById('theme').onclick = function () {
    var dark = root.dataset.theme ? root.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
    root.dataset.theme = dark ? 'light' : 'dark';
    try { localStorage.setItem('theme', root.dataset.theme); } catch (e) {}
  };
  document.getElementById('menu').onclick = function () { document.querySelector('.side').classList.toggle('open'); };

  var form = document.getElementById('search'), input = form.querySelector('input'), box = document.getElementById('results'), at = -1;
  function find(text) {
    var words = text.toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    return PAGES.map(function (p) {
      var title = p[0].toLowerCase(), all = words.join(' ');
      var score = title === all ? 100 : title.indexOf(all) === 0 ? 60 : words.every(function (w) { return title.indexOf(w) >= 0; }) ? 40 : words.every(function (w) { return (title + ' ' + p[3]).indexOf(w) >= 0; }) ? 10 : 0;
      return [score ? score - p[0].length / 100 - (p[2].indexOf('see ') === 0 ? 1 : 0) : 0, p];
    }).filter(function (s) { return s[0] > 0; }).sort(function (a, b) { return b[0] - a[0]; }).slice(0, 12).map(function (s) { return s[1]; });
  }
  function show() {
    var list = find(input.value);
    at = -1;
    box.textContent = '';
    list.forEach(function (p) {
      var a = document.createElement('a'), s = document.createElement('small');
      a.href = p[1]; a.textContent = p[0]; s.textContent = p[2]; a.appendChild(s); box.appendChild(a);
    });
    if (input.value.trim() && !list.length) { var none = document.createElement('a'); none.textContent = 'Nothing washed up.'; box.appendChild(none); }
  }
  input.oninput = show;
  input.onkeydown = function (e) {
    var all = box.querySelectorAll('a[href]');
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      at = Math.max(0, Math.min(all.length - 1, at + (e.key === 'ArrowDown' ? 1 : -1)));
      all.forEach(function (a, i) { a.classList.toggle('on', i === at); });
    } else if (e.key === 'Escape') { box.textContent = ''; }
  };
  form.onsubmit = function (e) { e.preventDefault(); var all = box.querySelectorAll('a[href]'); if (all.length) location.href = all[Math.max(0, at)].href; };
  document.addEventListener('click', function (e) { if (!form.contains(e.target)) box.textContent = ''; });
  document.addEventListener('keydown', function (e) { if (e.key === '/' && !/input|textarea/i.test(document.activeElement.tagName)) { e.preventDefault(); input.focus(); } });

  document.querySelectorAll('table.sortable').forEach(function (table) {
    table.querySelectorAll('th').forEach(function (th, column) {
      var up = false;
      th.onclick = function () {
        up = !up;
        var body = table.tBodies[0];
        var value = function (row) { var t = row.cells[column].textContent.trim(), n = parseFloat(t.replace(/[$,]/g, '')); return isNaN(n) ? t.toLowerCase() : n; };
        Array.from(body.rows).sort(function (a, b) { var x = value(a), y = value(b); return (typeof x === typeof y ? (x < y ? -1 : x > y ? 1 : 0) : typeof x === 'number' ? -1 : 1) * (up ? 1 : -1); }).forEach(function (r) { body.appendChild(r); });
      };
    });
  });
})();
