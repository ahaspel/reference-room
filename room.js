const editions = [
  ['Britannica', 'https://britannica11.org/article/'],
  ['Anthon', 'https://classicaldictionary.org/article/']
];

function fold(s) {
  return s.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'')
    .replaceAll('æ','ae').replaceAll('œ','oe').trim();
}

const keys = books.map(rows => rows.map(([title]) => fold(title)));

function matches(book, query) {
  const q = fold(query);
  const exact = [], prefix = [], other = [];
  if (!q) return [];
  keys[book].forEach((title, i) => {
    const offset = title.indexOf(q);
    if (offset < 0) return;
    const bucket = title === q ? exact : offset === 0 ? prefix : other;
    bucket.push(books[book][i]);
  });
  return exact.concat(prefix, other);
}

function setup() {
  const form = document.querySelector('form');
  const field = form.querySelector('input');
  const panel = document.querySelector('#results');
  // Fragment-only URLs also work when index.html is opened directly from disk.
  const shown = [0, 0];
  function remember() {
    const hash = panel.hidden ? '' : '#q=' + encodeURIComponent(field.value.trim());
    history.replaceState({shown: [...shown]}, '', location.href.split('#')[0] + hash);
  }
  function search(restoring = false) {
    panel.hidden = !fold(field.value);
    if (panel.hidden) {
      if (!restoring) remember();
      return;
    }
    panel.querySelector('h2').textContent = 'Results for “' + field.value.trim() + '”';
    panel.querySelectorAll('.pair > div').forEach((column, b) => {
      const hits = matches(b, field.value);
      const heading = document.createElement('h3');
      heading.textContent = editions[b][0] + ' · ' + hits.length;
      column.replaceChildren(heading);
      if (!hits.length) column.append('No matching titles');
      let index = 0;
      const more = document.createElement('button');
      more.textContent = 'Show more';
      function page(count = 8) {
        more.remove();
        const first = index;
        for (const [title,id,p] of hits.slice(first, first + count)) {
          const link = document.createElement('a');
          link.href = editions[b][1] + id;
          link.textContent = title + ' · ' + (b ? '' : 'vol. ' + Number(id.split('-')[0]) + ', ') + 'p. ' + p;
          column.append(link);
          index++;
        }
        if (index < hits.length) column.append(more);
        shown[b] = index;
        if (first) {
          remember();
          column.querySelectorAll('a')[first].focus();
        }
      }
      more.onclick = () => page();
      page(restoring ? history.state?.shown?.[b] || 8 : 8);
    });
    // Allow native scroll restoration after the full result list exists.
    if (restoring) return;
    remember();
    panel.querySelector('h2').tabIndex = -1;
    panel.querySelector('h2').focus({preventScroll:true});
    form.scrollIntoView({block:'start'});
  }
  form.onsubmit = event => { event.preventDefault(); search(); };
  field.oninput = () => {
    if (!panel.hidden) {
      panel.hidden = true;
      remember();
    }
  };
  document.querySelectorAll('.examples button').forEach(button => {
    button.onclick = () => { field.value = button.textContent; search(); };
  });
  document.querySelector('#clear').onclick = () => {
    field.value = '';
    panel.hidden = true;
    remember();
    field.focus();
  };
  function restore() {
    if (!location.hash.startsWith('#q=')) return;
    field.value = new URLSearchParams(location.hash.slice(1)).get('q');
    search(true);
  }
  panel.addEventListener('click', event => {
    if (event.target.closest('a')) remember();
  });
  window.addEventListener('popstate', restore);
  restore();
}
if (typeof document !== 'undefined') setup();
