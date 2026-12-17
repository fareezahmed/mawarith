#!/usr/bin/env python3
"""Build the case study pages from deploy/case-studies/ into mcalc/.

    python3 deploy/build-case-studies.py

Reads deploy/case-studies/cases.json (one entry per case, newest last) and each case's body,
deploy/case-studies/<slug>.html. Writes:
  - mcalc/learn/case-studies/index.html            the Case Studies page (all cases, newest first)
  - mcalc/learn/case-studies/<slug>/index.html     one page per case
  - the teaser in mcalc/learn.html between <!-- case-studies:start --> and <!-- case-studies:end -->
The head, navigation and footer are copied from mcalc/learn.html, so the pages always match the site.
URLs: https://almawarith.com/learn/case-studies/ and https://almawarith.com/learn/case-studies/<slug>/
(the CloudFront function serves folder URLs from their index.html). Add new URLs to
deploy/almawarith-sitemap.xml, then run deploy/build-almawarith.py for production.

To add a case: write deploy/case-studies/<slug>.html, add its entry to cases.json, run this script.
"""
import html, io, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'mcalc')
DATA = os.path.join(ROOT, 'deploy', 'case-studies')
PROD = 'https://almawarith.com/'
DEV = 'https://fareez.dev/mcalc/'
INDEX_PATH = 'learn/case-studies/'


def read(path):
    with io.open(path, encoding='utf-8') as fh:
        return fh.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, 'w', encoding='utf-8', newline='') as fh:
        fh.write(text)
    print('wrote', os.path.relpath(path, ROOT))


def esc(s):
    return html.escape(s, quote=True)


def head(learn, path, title, description, og_type, jsonld):
    """learn.html's <head>, re-pointed at this page."""
    h = learn[:learn.index('</head>')]
    # Scripts above <base> resolve against this page's own folder, so move <base> first.
    base = re.search(r'<base href="[^"]*" />\n', h)
    if base:
        h = h.replace(base.group(0), '')
        h = h.replace('<head>\n', '<head>\n' + base.group(0), 1)
    full_title = f'{title} | Al-Mawārīth'
    h = re.sub(r'<link rel="canonical" href="[^"]*" />', f'<link rel="canonical" href="{PROD}{path}" />', h)
    h = re.sub(r'<title>.*?</title>', f'<title>{esc(full_title)}</title>', h)
    h = re.sub(r'<meta name="description" content="[^"]*" />', f'<meta name="description" content="{esc(description)}" />', h)
    h = re.sub(r'<meta property="og:type" content="[^"]*" />', f'<meta property="og:type" content="{og_type}" />', h)
    h = re.sub(r'<meta property="og:url" content="[^"]*" />', f'<meta property="og:url" content="{DEV}{path}" />', h)
    for prop in ('og:title', 'twitter:title'):
        attr = 'property' if prop.startswith('og') else 'name'
        h = re.sub(rf'<meta {attr}="{prop}" content="[^"]*" />', f'<meta {attr}="{prop}" content="{esc(title)}" />', h)
    for prop in ('og:description', 'twitter:description'):
        attr = 'property' if prop.startswith('og') else 'name'
        h = re.sub(rf'<meta {attr}="{prop}" content="[^"]*" />', f'<meta {attr}="{prop}" content="{esc(description)}" />', h)
    ld = json.dumps(jsonld, ensure_ascii=False, indent=1)
    return h + f'<script type="application/ld+json">\n{ld}\n</script>\n</head>\n<body>\n\n'


def shell(learn):
    nav = learn[learn.index('<nav class="site-nav">'):learn.index('</nav>') + len('</nav>')]
    foot = learn[learn.index('<footer class="site-footer">'):]
    return nav, foot


def crumbs(items, centre=False):
    """items: [(name, path or None)]; the last is the current page."""
    parts = []
    for name, path in items:
        parts.append(f'<a href="{path}">{esc(name)}</a>' if path else f'<span aria-current="page">{esc(name)}</span>')
    cls = 'crumbs center' if centre else 'crumbs'
    return f'<nav class="{cls}" aria-label="Breadcrumb">' + '<span class="crumb-sep">›</span>'.join(parts) + '</nav>'


def crumbs_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": name, "item": PROD + (path if path is not None else '')}
        for i, (name, path) in enumerate(items)]}


def grid(items, heading, cols):
    """A grid of cards; one card on its own is centred rather than left in a column."""
    n = len(items)
    if n == 1:
        return f'<div class="case-grid case-grid-one">{card(items[0], heading)}</div>'
    return f'<div class="grid cols-{min(n, cols)} case-grid">' + ''.join(card(c, heading) for c in items) + '</div>'


def card(c, heading='h3'):
    return (f'<a class="feature-card case-card" href="{INDEX_PATH}{c["slug"]}/">'
            f'<span class="case-no">Case study {c["n"]}</span>'
            f'<{heading}>{esc(c["title"])}</{heading}>'
            f'<p class="muted">{esc(c["summary"])}</p>'
            f'<span class="case-more">Read the case study →</span></a>')


CTA = '''<div class="callout gold mt-3 case-end">
  <p><strong>Try this family yourself.</strong> Enter the same heirs in the calculator and see each share with its evidence.</p>
  <p class="mt-2"><a class="btn btn-primary" href="calculator.html">Open the calculator →</a></p>
  <p class="case-note mt-2">General guidance only. For your own family's case, <a href="scholar-review.html">ask for a Scholar Review</a>.</p>
</div>'''


# Questions on the Case Studies page; shown as an accordion and given to search engines as FAQPage data.
FAQ = [
    ('Are these real families?',
     'No. Each family is illustrative: the heirs, amounts and debts are chosen to show one rule clearly.'),
    ('Can I use a case study for my own family?',
     'Only as a guide. One more heir, a debt or a will can change every share. Enter your own family in the '
     '<a href="calculator.html">calculator</a>, and for a binding distribution '
     '<a href="scholar-review.html">ask for a Scholar Review</a>.'),
    ('Which <em>madhhab</em> do the case studies follow?',
     'The Sunni rules of <em>farāʾiḍ</em> agreed across the four schools. Where the schools differ, '
     'the case says so under “Where scholars differ”.'),
    ('How often are new case studies added?',
     'A new case study is added each week, each with a different family and a different rule.'),
]


def plain(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s))


def main():
    learn = read(os.path.join(SRC, 'learn.html'))
    cases = json.loads(read(os.path.join(DATA, 'cases.json')))
    cases.sort(key=lambda c: c['n'])
    nav, foot = shell(learn)
    newest_first = list(reversed(cases))

    # The Case Studies page
    trail = [('Learn', 'learn.html'), ('Case studies', None)]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": "Islamic Inheritance Case Studies", "url": PROD + INDEX_PATH,
         "description": "Worked examples of Islamic inheritance, one family at a time.",
         "hasPart": [{"@type": "Article", "headline": c['title'], "url": f'{PROD}{INDEX_PATH}{c["slug"]}/'} for c in newest_first]},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in FAQ]},
        crumbs_ld([('Learn', 'learn.html'), ('Case studies', INDEX_PATH)])]}
    page = head(learn, INDEX_PATH, 'Islamic Inheritance Case Studies: Worked Examples',
                'Worked examples of Islamic inheritance: one family at a time, from the estate to each heir\'s share, with the evidence from the Qurʾān and Sunnah for every step.',
                'website', ld)
    page += nav + f'''

<header class="section tight">
  <div class="container">
    {crumbs(trail, centre=True)}
    <div class="section-head">
      <span class="eyebrow">Learn · Worked examples</span>
      <h1>Case Studies</h1>
      <p class="lead">One family at a time, worked through from the estate to each heir's share, with the evidence for every step. A new case study is added each week. The families are illustrative, not real people.</p>
    </div>
  </div>
</header>

<section class="section" style="padding-top:0;">
  <div class="container">
    {grid(newest_first, 'h2', 2)}
  </div>
</section>

<section class="section" style="padding-top:0;">
  <div class="container">
    <div class="section-head"><span class="eyebrow">How to read them</span><h2>How Each Case Study Is Worked Out</h2>
      <p class="lead">Every case follows the same five steps, so you can compare one family with another.</p></div>
    <div class="steps" style="max-width:52rem;margin:0 auto;">
      <div class="step"><span class="step-num"></span><div><h3>Settle the estate first</h3><p>Funeral costs and debts are paid, then any bequest (<em>waṣiyyah</em>) up to one third. Only what is left is shared among the heirs.</p></div></div>
      <div class="step"><span class="step-num"></span><div><h3>Who inherits, and who does not</h3><p>The family is listed in full, and each relative who is excluded (<em>ḥajb</em>) is named with the reason.</p></div></div>
      <div class="step"><span class="step-num"></span><div><h3>The shares</h3><p>The fixed shares named in the Qurʾān come first; the residue then passes to the <em>ʿaṣabah</em>. Every share is shown as a fraction and in dollars.</p></div></div>
      <div class="step"><span class="step-num"></span><div><h3>The evidence</h3><p>The verse or hadith behind each share, so you can see where the rule comes from rather than take it on trust.</p></div></div>
      <div class="step"><span class="step-num"></span><div><h3>Where scholars differ, and common mistakes</h3><p>The points the Sunni schools treat differently, and the errors families most often make with this kind of estate.</p></div></div>
    </div>
  </div>
</section>

<section class="section" style="padding-top:0;">
  <div class="container">
    <div class="section-head"><span class="eyebrow">Common questions</span><h2>About the Case Studies</h2></div>
    <div class="faq" style="max-width:48rem;margin:0 auto;">
''' + ''.join(f'      <details><summary>{q}</summary><p>{a}</p></details>\n' for q, a in FAQ) + f'''    </div>
    <div class="center mt-4"><a class="btn btn-secondary" href="learn.html">← Back to Learn</a></div>
  </div>
</section>

''' + foot
    write(os.path.join(SRC, INDEX_PATH, 'index.html'), page)

    # One page per case
    for i, c in enumerate(cases):
        path = f'{INDEX_PATH}{c["slug"]}/'
        body = read(os.path.join(DATA, c['slug'] + '.html'))
        trail = [('Learn', 'learn.html'), ('Case studies', INDEX_PATH), (c['title'], None)]
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "Article", "headline": c['seoTitle'], "name": c['title'], "description": c['description'],
             "url": PROD + path, "mainEntityOfPage": PROD + path, "datePublished": c['date'], "dateModified": c['date'],
             "image": PROD + 'og-image.png', "inLanguage": "en",
             "author": {"@type": "Organization", "name": "Al-Mawārīth", "url": PROD},
             "publisher": {"@type": "Organization", "name": "Al-Mawārīth", "url": PROD,
                           "logo": {"@type": "ImageObject", "url": PROD + "logo-mark.png"}}},
            crumbs_ld([('Learn', 'learn.html'), ('Case studies', INDEX_PATH), (c['title'], path)])]}
        prev_c = cases[i - 1] if i > 0 else None
        next_c = cases[i + 1] if i + 1 < len(cases) else None
        pager = '<nav class="case-pager" aria-label="More case studies">'
        pager += (f'<a href="{INDEX_PATH}{prev_c["slug"]}/"><span>← Case study {prev_c["n"]}</span>{esc(prev_c["title"])}</a>' if prev_c else '<span></span>')
        pager += (f'<a class="next" href="{INDEX_PATH}{next_c["slug"]}/"><span>Case study {next_c["n"]} →</span>{esc(next_c["title"])}</a>' if next_c else
                  f'<a class="next" href="{INDEX_PATH}"><span>All case studies →</span>Case Studies</a>')
        pager += '</nav>'
        page = head(learn, path, c['seoTitle'], c['description'], 'article', ld)
        page += nav + f'''

<header class="section tight">
  <div class="container case-article">
    {crumbs(trail)}
    <span class="eyebrow">Case study {c["n"]} · {esc(c["dateLabel"])}</span>
    <h1>{esc(c["title"])}</h1>
    <p class="lead">{esc(c["summary"])}</p>
  </div>
</header>

<section class="section" style="padding-top:0;">
  <article class="container case-article case-body">
{body}
{CTA}
{pager}
  </article>
</section>

''' + foot
        write(os.path.join(SRC, path, 'index.html'), page)

    # The teaser on the Learn page: the three newest cases
    start, end = '<!-- case-studies:start -->', '<!-- case-studies:end -->'
    if start in learn and end in learn:
        teaser = (f'{start}\n    ' + grid(newest_first[:3], 'h3', 3)
                  + f'\n    <div class="center mt-3"><a class="btn btn-secondary" href="{INDEX_PATH}">All case studies →</a></div>\n    {end}')
        new = learn[:learn.index(start)] + teaser + learn[learn.index(end) + len(end):]
        if new != learn:
            write(os.path.join(SRC, 'learn.html'), new)
    else:
        print('learn.html: case-studies markers not found; teaser not updated')


if __name__ == '__main__':
    main()
