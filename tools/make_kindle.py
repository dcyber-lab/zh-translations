#!/usr/bin/env python3
"""Build a plain, JS-free Kindle edition from a web article page.

usage: make_kindle.py articles/<slug> <short-slug> [--split-h3]
Splits the article body at every <h2 id> (and at <h3 id> too with --split-h3);
text before the first heading becomes the 开篇 page.
"""
import copy, html, os, re, sys
from bs4 import BeautifulSoup, NavigableString, Tag
from PIL import Image, ImageOps, ImageEnhance

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
art_rel, short = sys.argv[1].strip('/'), sys.argv[2]
split_h3 = '--split-h3' in sys.argv
art_dir = os.path.join(root, art_rel)
out_dir = os.path.join(root, 'k', short)
os.makedirs(os.path.join(out_dir, 'img'), exist_ok=True)

soup = BeautifulSoup(open(os.path.join(art_dir, 'index.html'), encoding='utf-8'), 'html.parser')
art = soup.find('article')
for x in art.select('.m-only, .end-top, .web-only'): x.decompose()  # web-only bits
title = art.find('h1').get_text(strip=True)
dek = (art.find(class_='dek') or soup.new_tag('p')).get_text(strip=True)
byline = art.find(class_='byline')
author_a = byline.find('a')
author = author_a.get_text(strip=True)
orig_url = [a['href'] for a in byline.find_all('a') if 'status' in a.get('href', '') or a.get_text(strip=True) == '查看原文']
orig_url = orig_url[0] if orig_url else author_a['href']
date = (byline.find(class_='date') or soup.new_tag('span')).get_text(strip=True)
web_url = '../../' + art_rel + '/'

CSS = """body{margin:0;padding:1em 1.2em 2em;background:#fff;color:#000;font-family:Georgia,"Songti SC","STSong","SimSun",serif;font-size:1.25em;line-height:1.9}
.wrap{max-width:36em;margin:0 auto}
h1{font-size:1.6em;line-height:1.4;margin:.6em 0 .3em}
h2{font-size:1.35em;line-height:1.5;margin:1.2em 0 .6em}
h3{font-size:1.15em;line-height:1.5;margin:1.4em 0 .5em}
p{margin:0 0 1em}
a{color:#000}
ol,ul{margin:0 0 1em;padding-left:1.6em}
li{margin:.4em 0}
img{max-width:100%;height:auto;border:1px solid #000}
.cap{font-size:.85em;margin:.3em 0 1.4em}
blockquote{margin:1.2em 0;padding:0 0 0 1em;border-left:4px solid #000}
.q-by{font-size:.9em}
.pq{margin:1.4em 0;padding:.8em 1em;border:2px solid #000;font-weight:bold}
.box{margin:1.4em 0;padding:.6em 1em;border:1px solid #000}
.box h2,.box h3{margin-top:.3em}
.note{font-size:.85em}
.nav{margin:.4em 0 1.2em;padding:.6em 0;border-top:1px solid #000;border-bottom:1px solid #000;text-align:center;font-size:1.1em;line-height:2.4}
.nav a{display:inline-block;padding:.2em .7em;text-decoration:none;font-weight:bold}
.nav span{display:inline-block;padding:.2em .7em;color:#555}
.toc{padding-left:0;list-style:none}
.toc li{margin:0;border-bottom:1px solid #000}
.toc a{display:block;padding:.7em .2em;text-decoration:none}
.meta{font-size:.9em}
table{border-collapse:collapse;margin:0 0 1em}
td{border:1px solid #000;padding:.3em .6em;vertical-align:top}
pre{margin:0 0 1em;padding:.5em;border:1px solid #000;white-space:pre-wrap;word-wrap:break-word;font-family:"Courier New",Courier,monospace;font-size:.7em;line-height:1.5}
code{font-family:"Courier New",Courier,monospace}
"""

def page(t, body):
    return ('<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>{html.escape(t)}</title>\n<style>{CSS}</style>\n</head>\n<body><div class="wrap">\n{body}\n</div></body>\n</html>\n')

# ---- images: grayscale, contrast, <=800px, jpeg 70
def kimg(src, maxw=800):
    name = os.path.splitext(os.path.basename(src))[0] + '.jpg'
    im = Image.open(os.path.join(art_dir, src))
    im = ImageOps.grayscale(im.convert('RGB'))
    if im.width > maxw:
        im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
    im = ImageEnhance.Contrast(ImageOps.autocontrast(im, cutoff=1)).enhance(1.25)
    im.save(os.path.join(out_dir, 'img', name), 'JPEG', quality=70, optimize=True, progressive=False)
    return 'img/' + name, im.width, im.height

def T(tag, cls=None, text=None):
    t = soup.new_tag(tag)
    if cls: t['class'] = cls
    if text is not None: t.string = text
    return t

def convert(node):
    """Return a list of plain nodes for one top-level body element."""
    if isinstance(node, NavigableString):
        return [] if not node.strip() else [NavigableString(str(node))]
    n = copy.copy(node)
    cls = n.get('class') or []
    if n.name == 'figure' and 'diagram' in cls:
        box = T('div', 'box')
        h = n.find('h3')
        if h: box.append(T('p', None, None)); box.p.append(T('strong', None, h.get_text(strip=True)))
        rows = []
        for it in n.select('.idea'):
            rows.append((it.select_one('.num').get_text(strip=True) + '、' + it.select_one('.title').get_text(strip=True), it.select_one('.gist').get_text(strip=True)))
        for it in n.select('.day-card'):
            rows.append((it.select_one('.when').get_text(strip=True) + '·' + it.select_one('.what').get_text(strip=True), it.select_one('.how').get_text(strip=True)))
        for it in n.select('.game-row'):
            rows.append((it.select_one('.comp').get_text(strip=True), it.select_one('.meta').get_text(strip=True)))
        ul = T('ul')
        for a, b in rows:
            li = T('li'); li.append(T('strong', None, a)); li.append(NavigableString('：' + b)); ul.append(li)
        box.append(ul)
        cap = n.select_one('.diagram-cap')
        if cap: box.append(T('p', 'cap', cap.get_text(strip=True)))
        return [box]
    if n.name == 'figure':
        img = n.find('img'); cap = n.find('figcaption')
        src, w, h = kimg(img['src'])
        p = T('p'); i = T('img'); i['src'] = src; i['width'] = str(w); i['height'] = str(h); i['alt'] = img.get('alt', ''); p.append(i)
        out = [p]
        if cap: out.append(T('p', 'cap', cap.get_text(strip=True)))
        return out
    if n.name == 'blockquote' and 'pullquote' in cls:
        return [T('div', 'pq', n.get_text(strip=True))]
    if n.name == 'blockquote':
        bq = T('blockquote')
        for p in n.find_all('p'): bq.append(T('p', None, p.get_text(strip=True)))
        f = n.find('footer')
        if f: bq.append(T('p', 'q-by', f.get_text(strip=True)))
        return [bq]
    if n.name == 'aside':
        box = T('div', 'box')
        for c in n.children:
            box.extend(convert(c))
        return [box]
    if n.name == 'p' and 'aside' in cls:
        n['class'] = 'note box'; return [n]
    if n.name in ('ul', 'ol'):
        for li in n.find_all('li'):
            if li.has_attr('data-n'): del li['data-n']
            st = li.find('strong')
            if 'time-list' in cls and st: st.append('　')
            for s in li.select('.tn'): s['class'] = 'note'
        for a in ('class',):
            if n.has_attr(a): del n[a]
        return [n]
    for a in ('class',):
        if n.has_attr(a) and n.name != 'p': del n[a]
    if n.name == 'p' and n.has_attr('class'): del n['class']
    return [n]

# ---- split body into chapters
nodes = []
started = False
for c in list(art.children):
    if isinstance(c, Tag) and c.name in ('header', 'nav'): continue
    if isinstance(c, Tag) and c.name == 'footer': break
    nodes.append(c)

chapters = [{'title': '开篇', 'nodes': []}]
for c in nodes:
    is_head = isinstance(c, Tag) and c.get('id') and (c.name == 'h2' or (split_h3 and c.name == 'h3'))
    if is_head:
        t = c.get_text(strip=True)
        if c.name == 'h3':  # subsection page: prefix with parent chapter number
            parent = next(ch for ch in reversed(chapters) if ch.get('level') == 2)
            t = parent['title'].split('、')[0] + '·' + t
        chapters.append({'title': t, 'nodes': [], 'level': 2 if c.name == 'h2' else 3})
    chapters[-1]['nodes'].append(c)
if not any(isinstance(x, Tag) and x.get_text(strip=True) for x in chapters[0]['nodes']):
    chapters.pop(0)

N = len(chapters)
def nav(i):
    prev = f'<a href="{i-1}.html">← 上一章</a>' if i > 1 else '<span>← 上一章</span>'
    nxt = f'<a href="{i+1}.html">下一章 →</a>' if i < N else '<span>下一章 →</span>'
    return f'<div class="nav">{prev} · <a href="./">目录</a> · {nxt}</div>'

sizes = []
for i, ch in enumerate(chapters, 1):
    parts = []
    for c in ch['nodes']:
        if isinstance(c, Tag) and c.get('id') and c.name in ('h2', 'h3') and c is ch['nodes'][0]:
            parts.append(f'<h2>{html.escape(ch["title"])}</h2>'); continue
        parts.extend(str(x) for x in convert(c))
    if not (ch['nodes'] and isinstance(ch['nodes'][0], Tag) and ch['nodes'][0].name in ('h2', 'h3')):
        parts.insert(0, f'<h2>{html.escape(ch["title"])}</h2>')
    body = (f'<p class="meta">{html.escape(title)}　{i}/{N}</p>\n' + nav(i) + '\n' + '\n'.join(parts) + '\n' + nav(i))
    if i == N:
        body += f'\n<p class="meta">全文完。<a href="{web_url}">网页版</a> · <a href="{orig_url}">英文原文</a> · <a href="../">全部 Kindle 版</a></p>'
    s = page(f'{ch["title"]} — {title}', body)
    s = ''.join(x if x.startswith('<pre') else re.sub(r'\n\s*\n+', '\n', x) for x in re.split(r'(<pre[\s\S]*?</pre>)', s))  # keep blank lines inside code
    open(os.path.join(out_dir, f'{i}.html'), 'w', encoding='utf-8').write(s)
    sizes.append(len(s.encode()))

# ---- cover/TOC
cover = None
hero = soup.select_one('figure.hero img')
cover_html = ''
if hero:
    src, w, h = kimg(hero['src'], 600)
    cover_html = f'<p><img src="{src}" width="{w}" height="{h}" alt="{html.escape(hero.get("alt",""))}"></p>'
toc = '\n'.join(f'<li><a href="{i}.html">{i}. {html.escape(ch["title"])}</a></li>' for i, ch in enumerate(chapters, 1))
idx = (cover_html + f'<h1>{html.escape(title)}</h1>\n<p class="meta">作者 {html.escape(author)}　{html.escape(date)}</p>\n'
       f'<p>{html.escape(dek)}</p>\n<div class="nav"><a href="1.html">开始阅读 →</a></div>\n<h2>目录</h2>\n<ol class="toc">\n{toc}\n</ol>\n'
       f'<p class="meta"><a href="{web_url}">网页版</a> · <a href="{orig_url}">英文原文</a> · <a href="../">全部 Kindle 版</a></p>\n'
       f'<p class="meta">本页为 Kindle 阅读版：无脚本、黑白、按章分页。译文版权归原作者所有。</p>')
s = page(f'{title}（Kindle 版）', idx)
open(os.path.join(out_dir, 'index.html'), 'w', encoding='utf-8').write(s)
print('chapters', N, 'max_bytes', max(sizes), 'index_bytes', len(s.encode()))
for i, ch in enumerate(chapters, 1): print(i, ch['title'], sizes[i-1])
