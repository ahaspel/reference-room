"""Refresh the offline title index from the two adjacent edition checkouts."""
from pathlib import Path
import json
root = Path(__file__).resolve().parent
books = []
for name in ('britannica', 'anthon'):
    folder = root.parent / (name+'-edition') / 'data/derived/download'
    rows = []
    with (folder/'articles.jsonl').open(encoding='utf8') as src:
        for line in src:
            a = json.loads(line)
            if a['type']=='article':
                rows.append([a['title'],a['id'],a['page_start']])
    print(name,len(rows))
    books.append(rows)
    (root/'assets'/(name+'.txt')).write_bytes((folder/'LICENSE').read_bytes())
(root/'assets/titles.js').write_text('const books = '+json.dumps(books,ensure_ascii=False,separators=(',',':'))+';',encoding='utf8')
