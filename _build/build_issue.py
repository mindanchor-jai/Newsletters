#!/usr/bin/env python3
"""
Anchored Intelligence: one source, three outputs.

  python3 _build/build_issue.py _build/issues/Issue31.json                 publish: IssueNN.html + email + LinkedIn copy
  python3 _build/build_issue.py _build/issues/Issue31.json --preview DIR   preview copies only (nothing in the repository changes)

Source: one JSON file per issue (_build/issues/IssueNN.json); the fields are described in _build/ISSUE-FORMAT.md.
Outputs:
  IssueNN.html                         the web issue at mindanchors.com/Newsletters/IssueNN.html
  email/IssueNN.html, email/IssueNN.txt  the email body (600px, inline styles) and its plain-text part, also copied to _build/out;
                                       the form script's sendIssue(NN) fetches these and sends them to every subscriber
  _build/out/IssueNN-linkedin.html     open in a browser, select all, paste into the LinkedIn newsletter editor
Publishing also adds the issue to the Newsletter library and to the site's page list
(mindanchor-jai.github.io/_build/outside/newsletters.json); run build_outside.py afterwards.
Any section left out of the JSON is left out of the issue (NL-05: never keep filler).
"""
import html, json, os, re, sys, datetime, urllib.parse as U

SITE = 'https://mindanchors.com'
EMAIL = 'mind.anchor@zohomail.in'
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
e = lambda s: html.escape(str(s or ''), quote=True)
q = lambda p: U.quote(p, safe='/()_-.~#:?=&')
absu = lambda u: u if u.startswith(('http', 'mailto:')) else SITE + q(u)

SECTIONS = [('opening', 'Opening Signal'), ('lens', 'Implementation Lens'), ('diagnosis', 'Field Diagnosis'), ('ashes', 'Ashes to Arrival')]


def inline(t, link_style=''):
    t = e(t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', t)
    t = re.sub(r'\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)', lambda m: f'<a href="{e(absu(html.unescape(m.group(2))))}"{link_style}>{m.group(1)}</a>', t)
    return t


def md(text, p='<p>', h3='<h3>', quote='<blockquote>', ul='<ul>', link_style=''):
    """Paragraphs, **bold**, *italic*, [link](url), '> ' quote, '- ' list, '### ' subheading."""
    out = []
    for block in re.split(r'\n\s*\n', (text or '').strip()):
        b = block.strip()
        if not b:
            continue
        if b.startswith('### '):
            out.append(h3 + inline(b[4:], link_style) + '</h3>')
        elif b.startswith('> '):
            out.append(quote + inline(re.sub(r'^> ?', '', b, flags=re.M), link_style) + '</blockquote>')
        elif all(l.strip().startswith('- ') for l in b.splitlines()):
            out.append(ul + ''.join('<li>' + inline(l.strip()[2:], link_style) + '</li>' for l in b.splitlines()) + '</ul>')
        else:
            out.append(p + inline(b, link_style).replace('\n', '<br>') + '</p>')
    return ''.join(out)


def plain(text):
    t = re.sub(r'\*\*(.+?)\*\*', r'\1', text or '')
    t = re.sub(r'\*(.+?)\*', r'\1', t)
    return re.sub(r'\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)', lambda m: f'{m.group(1)} ({absu(m.group(2))})', t)


def date_str(d):
    return datetime.date.fromisoformat(d).strftime('%-d %B %Y')


def present(I):
    return [(k, name) for k, name in SECTIONS if I.get(k)]


def from_episode(I):
    ep = I['episode']
    links = [('Read the Episode', ep.get('article')), ('Workbook', ep.get('workbook')), ('Self-check', ep.get('selfcheck')), ('Podcast', ep.get('podcast'))]
    return [(l, u) for l, u in links if u]


# ---------------------------------------------------------------- web
def web(I, mark_base=''):
    t, ep = I['topic'], I['episode']
    secs = present(I)
    toc = ''.join(f'<a href="#{k}"><span class="no">{i:02d}</span><div><b>{name}</b><span>{e(I[k]["heading"])}</span></div></a>' for i, (k, name) in enumerate(secs, 1))
    toc += f'<a href="#journey"><span class="no">{len(secs) + 1:02d}</span><div><b>Continue Your Journey</b><span>{e(I["journey"]["label"])}</span></div></a>'
    body = []
    for i, (k, name) in enumerate(secs, 1):
        S = I[k]
        head = f'<div class="shead"><span class="num">{i:02d}</span><span class="k">{name}</span><h2>{e(S["heading"])}</h2></div>'
        if k == 'opening':
            inner = (f'<div class="moment"><small>The Moment</small><p>{inline(S["moment"])}</p></div>' if S.get('moment') else '') + f'<div class="body">{md(S["body"])}</div>'
        elif k == 'lens':
            inner = f'<div class="lensline"><small>The lens</small><p>{inline(S["one_line"])}</p></div>' if S.get('one_line') else ''
            inner += f'<div class="body">{md(S.get("body"))}</div>'
            if S.get('where'):
                inner += '<span class="sub-k">Where it shows up</span><ul class="where">' + ''.join(f'<li>{inline(w)}</li>' for w in S['where']) + '</ul>'
            if S.get('steps'):
                inner += '<span class="sub-k">Try it this week</span><ol class="steps">' + ''.join(f'<li><div><b>{inline(s["t"])}</b><span>{inline(s.get("d"))}</span></div></li>' for s in S['steps']) + '</ol>'
            if S.get('pitfall'):
                inner += f'<div class="pitfall"><small>Where it goes wrong</small>{md(S["pitfall"])}</div>'
            if S.get('question'):
                inner += f'<div class="carry"><small>A question to carry</small><p>{inline(S["question"])}</p></div>'
        elif k == 'diagnosis':
            c = S.get('case') or {}
            inner = ('<div class="casefile">' + ''.join(f'<div><span>{lab}</span> <b>{e(c[f])}</b></div>' for lab, f in [('Case', 'name'), ('Type', 'kind'), ('When', 'when')] if c.get(f)) + '</div>') if c else ''
            inner += f'<div class="body">{md(S.get("intro"))}</div>' if S.get('intro') else ''
            inner += ''.join(f'<div class="part{" limit" if p.get("limit") else ""}"><small>{e(p["label"])}</small><div class="body">{md(p["body"])}</div></div>' for p in S['parts'])
        else:  # ashes
            inner = f'<div class="person"><b>{e(S["person"])}</b><span>{e(S.get("context"))}{" · " if S.get("context") and S.get("series_no") else ""}{"Ashes to Arrival · Episode " + str(S["series_no"]) if S.get("series_no") else ""}</span></div>'
            inner += f'<div class="body">{md(S["body"])}</div>'
            if S.get('asks'):
                inner += f'<div class="asks"><small>What this life asks of us</small><p>{inline(S["asks"])}</p></div>'
        body.append(f'<section class="s {k}" id="{k}"><div class="col">{head}{inner}</div></section>')
    J = I['journey']
    fe = ''.join(f'<a href="{e(q(u))}">{l}</a>' for l, u in from_episode(I))
    journey = f'''<section class="journey" id="journey"><div class="col">
<div class="shead"><span class="num">{len(secs) + 1:02d}</span><span class="k">Continue Your Journey</span><h2>{e(J.get("heading") or "One step from here")}</h2></div>
<div class="next"><small>{e(J["label"])}</small><p>{inline(J["text"])}</p><a class="btn" href="{e(q(J["url"]))}">{e(J["button"])} →</a></div>
<div class="fromep"><small>From {t["code"]} · Episode {ep["n"]}</small><div>{fe}</div></div>
</div></section>'''
    src = ''
    if I.get('sources'):
        src = '<div class="sources"><span class="k">Sources</span><ol>' + ''.join(f'<li><em>{e(s["section"])}.</em> {inline(s["text"])}</li>' for s in I['sources']) + '</ol></div>'
    mark = f'<div class="mark"><img src="{e(mark_base + t["mark"])}" alt=""></div>' if t.get('mark') else ''
    cover = f'<figure class="cover" style="margin:0 auto"><img src="{e(q(I["cover"]["src"]))}" alt="{e(I["cover"]["alt"])}"></figure>' if I.get('cover') else ''
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Issue {I["n"]:02d} · {e(I["title"])} · Anchored Intelligence · Mind Anchor</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="/assets/ma.css">
<link rel="stylesheet" href="/Newsletters/assets/issue.css">
<link rel="icon" href="/assets/emblem.svg">
</head>
<body class="ai" style="--accent:{e(t["accent"])}">
<div id="ma-header"></div>
<header class="mast">
  {mark}
  <div class="brand">MIND ANCHOR</div>
  <div class="nameplate"><em>Anchored</em> Intelligence</div>
  <p class="strap">Invisible patterns shaping people, pressure, and performance.</p>
  <div class="dateline"><span><b>Issue {I["n"]:02d}</b></span><span>{date_str(I["date"])}</span><span>{t["code"]} · {e(t["name"])} · Episode {ep["n"]}</span></div>
</header>
{cover}
<div class="col">
  <div class="titleblock"><h1>{e(I["title"])}</h1><p class="sub">{inline(I["subtitle"])}</p></div>
  <nav class="toc" aria-label="In this issue">{toc}</nav>
</div>
{"".join(body)}
{journey}
<div class="close"><div class="col">
  <p class="signoff">{inline(I["signoff"])}</p>
  <p class="sig"><b>MIND ANCHOR</b> · Jai</p>
  {src}
  <p class="aside">Anchored Intelligence arrives every Monday. <a href="/Newsletters/">Every issue</a> · <a href="/Newsletters/#nl">Subscribe by email</a> · Patterns, not therapy or diagnosis.</p>
</div></div>
<div id="ma-footer"></div>
<script src="/assets/ma.js"></script>
</body>
</html>
'''


# ---------------------------------------------------------------- email (tables and inline styles only)
NAVY, GOLD, DEEP, IVORY, INK, MUTE, LINE = '#0B1238', '#E2B84E', '#B98A1E', '#F5EFE0', '#1B2140', '#5A5F73', '#E3D9C2'
SERIF = "Georgia,'Times New Roman',serif"
SANS = "'Helvetica Neue',Helvetica,Arial,sans-serif"


def email(I):
    t, ep, A = I['topic'], I['episode'], I['topic']['accent']
    P = f'<p style="margin:0 0 16px;font:16px/1.65 {SANS};color:{INK}">'
    LS = f' style="color:{NAVY};text-decoration:underline"'
    M = lambda s: md(s, p=P, h3=f'<h3 style="margin:22px 0 10px;font:normal 19px/1.3 {SERIF};color:{NAVY}">',
                     quote=f'<blockquote style="margin:20px 0;padding:0 0 0 16px;border-left:3px solid {GOLD};font:italic 20px/1.45 {SERIF};color:{NAVY}">',
                     ul=f'<ul style="margin:0 0 16px;padding-left:20px;font:16px/1.65 {SANS};color:{INK}">', link_style=LS)
    lab = lambda s, c=DEEP: f'<div style="font:bold 11px/1.4 {SANS};letter-spacing:2px;text-transform:uppercase;color:{c};margin:0 0 8px">{s}</div>'
    row = lambda inner, pad='0 32px', bg='#ffffff': f'<tr><td style="padding:{pad};background:{bg}">{inner}</td></tr>'
    secs = present(I)
    parts = []
    for i, (k, name) in enumerate(secs, 1):
        S = I[k]
        h = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-top:1px solid {LINE};margin:8px 0 20px"><tr>'
             f'<td width="56" valign="top" style="padding-top:18px;font:32px/1 {SERIF};color:{A}">{i:02d}</td>'
             f'<td style="padding-top:18px">{lab(name)}<div style="font:normal 25px/1.2 {SERIF};color:{NAVY}">{e(S["heading"])}</div></td></tr></table>')
        x = ''
        if k == 'opening':
            if S.get('moment'):
                x += f'<div style="background:{NAVY};padding:20px 22px;margin:0 0 20px">{lab("The Moment", GOLD)}<div style="font:italic 20px/1.45 {SERIF};color:{IVORY}">{inline(S["moment"])}</div></div>'
            x += M(S['body'])
        elif k == 'lens':
            if S.get('one_line'):
                x += f'<div style="border:1px solid {NAVY};border-top:4px solid {A};padding:16px 18px;margin:0 0 20px">{lab("The lens")}<div style="font:normal 19px/1.4 {SERIF};color:{NAVY}">{inline(S["one_line"])}</div></div>'
            x += M(S.get('body'))
            if S.get('where'):
                x += lab('Where it shows up') + f'<ul style="margin:0 0 20px;padding-left:20px;font:15px/1.6 {SANS};color:{INK}">' + ''.join(f'<li>{inline(w)}</li>' for w in S['where']) + '</ul>'
            if S.get('steps'):
                x += lab('Try it this week') + '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 20px">' + ''.join(
                    f'<tr><td width="40" valign="top" style="padding:10px 0;border-top:1px solid {LINE}"><div style="width:28px;height:28px;line-height:28px;border-radius:14px;background:{A};color:#fff;text-align:center;font:bold 13px/28px {SANS}">{n}</div></td>'
                    f'<td style="padding:10px 0;border-top:1px solid {LINE};font:15px/1.55 {SANS};color:{MUTE}"><b style="color:{NAVY}">{inline(s["t"])}</b><br>{inline(s.get("d"))}</td></tr>' for n, s in enumerate(S['steps'], 1)) + '</table>'
            if S.get('pitfall'):
                x += f'<div style="border-left:3px solid #A4472F;padding:4px 0 2px 16px;margin:0 0 20px">{lab("Where it goes wrong", "#A4472F")}{M(S["pitfall"])}</div>'
            if S.get('question'):
                x += f'<div style="background:{GOLD};padding:18px 20px;margin:0 0 8px">{lab("A question to carry", NAVY)}<div style="font:normal 19px/1.4 {SERIF};color:{NAVY}">{inline(S["question"])}</div></div>'
        elif k == 'diagnosis':
            c = S.get('case') or {}
            if c:
                x += f'<div style="background:{NAVY};padding:12px 18px;margin:0 0 16px;font:14px/1.6 {SANS};color:{IVORY}">' + ' &nbsp;·&nbsp; '.join(f'{l} <b style="color:{GOLD}">{e(c[f])}</b>' for l, f in [('Case', 'name'), ('Type', 'kind'), ('When', 'when')] if c.get(f)) + '</div>'
            if S.get('intro'):
                x += M(S['intro'])
            for p in S['parts']:
                bg = '#FBF7EE' if p.get('limit') else '#ffffff'
                x += f'<div style="border-top:1px solid {LINE};padding:14px {"14px" if p.get("limit") else "0"} 2px;background:{bg}">{lab(e(p["label"]), MUTE if p.get("limit") else A)}{M(p["body"])}</div>'
        else:
            meta = ' · '.join(v for v in [S.get('context'), f'Ashes to Arrival · Episode {S["series_no"]}' if S.get('series_no') else ''] if v)
            x += f'<div style="font:normal 22px/1.3 {SERIF};color:{NAVY}">{e(S["person"])}</div><div style="font:13px/1.5 {SANS};color:{MUTE};margin:2px 0 16px">{e(meta)}</div>' + M(S['body'])
            if S.get('asks'):
                x += f'<div style="border-top:1px solid {LINE};padding:20px 6px 4px;text-align:center">{lab("What this life asks of us")}<div style="font:italic 21px/1.45 {SERIF};color:{NAVY}">{inline(S["asks"])}</div></div>'
        parts.append(row(h + x, '8px 32px 18px'))
    J = I['journey']
    fe = ' &nbsp;·&nbsp; '.join(f'<a href="{e(absu(u))}" style="color:{IVORY};text-decoration:underline">{l}</a>' for l, u in from_episode(I))
    toc = ''.join(f'<tr><td width="34" style="padding:6px 0;font:15px {SERIF};color:{A}">{i:02d}</td><td style="padding:6px 0;font:15px/1.4 {SANS};color:{INK}"><b style="color:{DEEP};font-size:11px;letter-spacing:1.5px;text-transform:uppercase">{name}</b><br>{e(I[k]["heading"])}</td></tr>' for i, (k, name) in enumerate(secs, 1))
    toc += f'<tr><td width="34" style="padding:6px 0;font:15px {SERIF};color:{A}">{len(secs) + 1:02d}</td><td style="padding:6px 0;font:15px/1.4 {SANS};color:{INK}"><b style="color:{DEEP};font-size:11px;letter-spacing:1.5px;text-transform:uppercase">Continue Your Journey</b><br>{e(I["journey"]["label"])}</td></tr>'
    web_url = f'{SITE}/Newsletters/Issue{I["n"]:02d}.html'
    preheader = I.get('preview_line') or I['subtitle']
    cover = f'<tr><td style="padding:0;background:#ffffff"><img src="{e(absu(I["cover"]["src"]))}" width="600" alt="{e(I["cover"]["alt"])}" style="display:block;width:100%;max-width:600px;height:auto;border:0;border-bottom:4px solid {A}"></td></tr>' if I.get('cover') else ''
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light"><title>{e(I["title"])}</title></head>
<body style="margin:0;padding:0;background:{IVORY}">
<div style="display:none;max-height:0;overflow:hidden;opacity:0">{e(plain(preheader))}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{IVORY}"><tr><td align="center" style="padding:18px 10px 30px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;max-width:600px">
<tr><td style="padding:0 4px 10px;font:12px {SANS};color:{MUTE};text-align:right"><a href="{web_url}" style="color:{MUTE}">Read on the web</a></td></tr>
<tr><td align="center" style="background:{NAVY};padding:34px 24px 26px;border-top:4px solid {A}">
  <div style="font:bold 12px {SERIF};letter-spacing:5px;color:{GOLD}">MIND ANCHOR</div>
  <div style="font:normal 40px/1.1 {SERIF};color:{IVORY};margin:12px 0 8px"><i style="color:{GOLD}">Anchored</i> Intelligence</div>
  <div style="font:italic 16px/1.4 {SERIF};color:#C9C5B8">Invisible patterns shaping people, pressure, and performance.</div>
  <div style="font:bold 11px/1.6 {SANS};letter-spacing:2px;text-transform:uppercase;color:#C9C5B8;margin-top:18px;padding-top:14px;border-top:1px solid #3A4170"><span style="color:{GOLD}">Issue {I["n"]:02d}</span> &nbsp;·&nbsp; {date_str(I["date"])} &nbsp;·&nbsp; {t["code"]} · Episode {ep["n"]}</div>
</td></tr>
{cover}
{row(f'<div style="text-align:center;padding:30px 0 6px"><div style="font:normal 32px/1.15 {SERIF};color:{NAVY}">{e(I["title"])}</div><div style="font:italic 19px/1.4 {SERIF};color:{MUTE};margin-top:10px">{inline(I["subtitle"])}</div></div>'
     f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-top:1px solid {NAVY};border-bottom:1px solid {LINE};margin:22px 0 10px">{toc}</table>', '0 32px 6px')}
{"".join(parts)}
<tr><td style="background:{NAVY};padding:28px 32px 30px">
  {lab(f"{len(secs) + 1:02d} · Continue Your Journey", GOLD)}
  <div style="font:normal 24px/1.25 {SERIF};color:{IVORY};margin:0 0 14px">{e(J.get("heading") or "One step from here")}</div>
  <div style="font:15px/1.6 {SANS};color:#E6E1D3;margin:0 0 18px">{inline(J["text"])}</div>
  <table role="presentation" cellpadding="0" cellspacing="0"><tr><td style="background:{GOLD}"><a href="{e(absu(J["url"]))}" style="display:inline-block;padding:13px 22px;font:bold 15px {SANS};color:{NAVY};text-decoration:none">{e(J["button"])} →</a></td></tr></table>
  <div style="font:13px/1.8 {SANS};color:#C9C5B8;margin-top:20px">From {t["code"]} · Episode {ep["n"]}: &nbsp;{fe}</div>
</td></tr>
{row(f'<div style="text-align:center;padding:28px 0 6px;font:italic 20px/1.45 {SERIF};color:{NAVY}">{inline(I["signoff"])}</div><div style="text-align:center;font:13px {SANS};color:{MUTE};padding-bottom:24px"><span style="font:bold 12px {SERIF};letter-spacing:3px;color:{DEEP}">MIND ANCHOR</span> &nbsp;·&nbsp; Jai</div>', '0 32px')}
{row(('<div style="border-top:1px solid ' + LINE + ';padding:16px 0 20px;font:13px/1.6 ' + SANS + ';color:' + MUTE + '">' + lab('Sources') + ''.join(f'<div style="margin-bottom:4px"><b style="color:{NAVY}">{e(s["section"])}.</b> {inline(s["text"], LS)}</div>' for s in I['sources']) + '</div>') if I.get('sources') else '', '0 32px')}
<tr><td style="padding:22px 10px 0;text-align:center;font:12px/1.7 {SANS};color:{MUTE}">
  You receive Anchored Intelligence because you subscribed at mindanchors.com.<br>
  <a href="mailto:{EMAIL}?subject=Unsubscribe" style="color:{MUTE}">Unsubscribe</a> &nbsp;·&nbsp; <a href="{SITE}/privacy/" style="color:{MUTE}">Privacy notice</a> &nbsp;·&nbsp; <a href="{SITE}/Newsletters/" style="color:{MUTE}">Every issue</a><br>
  Mind Anchor · Lucknow, India<br>Patterns, not therapy or diagnosis.
</td></tr>
</table></td></tr></table>
</body></html>
'''


def email_text(I):
    t, ep = I['topic'], I['episode']
    L = [f'ANCHORED INTELLIGENCE · Issue {I["n"]:02d} · {date_str(I["date"])}', f'{t["code"]} · {t["name"]} · Episode {ep["n"]}', '', I['title'].upper(), plain(I['subtitle']), '',
         f'Read on the web: {SITE}/Newsletters/Issue{I["n"]:02d}.html', '']
    for i, (k, name) in enumerate(present(I), 1):
        S = I[k]
        L += ['—' * 30, f'{i:02d} · {name.upper()}', S['heading'], '']
        if k == 'opening' and S.get('moment'): L += [f'"{plain(S["moment"])}"', '']
        if k == 'lens' and S.get('one_line'): L += ['THE LENS: ' + plain(S['one_line']), '']
        if k == 'diagnosis' and S.get('case'): L += [' · '.join(v for v in [S['case'].get('name'), S['case'].get('kind'), S['case'].get('when')] if v), '']
        if k == 'ashes': L += [S['person'] + (' · ' + S['context'] if S.get('context') else ''), '']
        for block in ([S.get('body')] if k != 'diagnosis' else [S.get('intro')] + [p['label'].upper() + '\n' + p['body'] for p in S['parts']]):
            if block: L += [plain(block), '']
        if k == 'lens':
            if S.get('where'): L += ['WHERE IT SHOWS UP'] + ['- ' + plain(w) for w in S['where']] + ['']
            if S.get('steps'): L += ['TRY IT THIS WEEK'] + [f'{n}. {plain(s["t"])}: {plain(s.get("d"))}' for n, s in enumerate(S['steps'], 1)] + ['']
            if S.get('pitfall'): L += ['WHERE IT GOES WRONG', plain(S['pitfall']), '']
            if S.get('question'): L += ['A QUESTION TO CARRY', plain(S['question']), '']
        if k == 'ashes' and S.get('asks'): L += ['WHAT THIS LIFE ASKS OF US', plain(S['asks']), '']
    J = I['journey']
    L += ['—' * 30, 'CONTINUE YOUR JOURNEY', plain(J['text']), f'{J["button"]}: {absu(J["url"])}', '']
    L += [f'From Episode {ep["n"]}:'] + [f'- {l}: {absu(u)}' for l, u in from_episode(I)] + ['', plain(I['signoff']), 'Mind Anchor · Jai', '']
    if I.get('sources'): L += ['SOURCES'] + [f'{s["section"]}. {plain(s["text"])}' for s in I['sources']] + ['']
    L += [f'Unsubscribe: reply with "Unsubscribe" or write to {EMAIL}', 'Mind Anchor · Lucknow, India']
    return '\n'.join(L)


def linkedin(I):
    """Plain, semantic HTML: pasting it into LinkedIn's newsletter editor keeps headings, bold, lists and links."""
    t, ep = I['topic'], I['episode']
    out = [f'<p><em>Anchored Intelligence · Issue {I["n"]:02d} · {t["code"]} · Episode {ep["n"]}</em></p>', f'<p><strong>{inline(I["subtitle"])}</strong></p>']
    for k, name in present(I):
        S = I[k]
        out.append(f'<h2>{name}: {e(S["heading"])}</h2>')
        if k == 'opening' and S.get('moment'): out.append(f'<blockquote>{inline(S["moment"])}</blockquote>')
        if k == 'lens' and S.get('one_line'): out.append(f'<p><strong>The lens:</strong> {inline(S["one_line"])}</p>')
        if k == 'diagnosis':
            if S.get('case'): out.append('<p><em>' + ' · '.join(e(v) for v in [S['case'].get('name'), S['case'].get('kind'), S['case'].get('when')] if v) + '</em></p>')
            if S.get('intro'): out.append(md(S['intro']))
            for p in S['parts']: out.append(f'<h3>{e(p["label"])}</h3>' + md(p['body']))
        else:
            if k == 'ashes': out.append(f'<p><strong>{e(S["person"])}</strong>{" · " + e(S["context"]) if S.get("context") else ""}</p>')
            out.append(md(S['body']))
        if k == 'lens':
            if S.get('where'): out.append('<h3>Where it shows up</h3><ul>' + ''.join(f'<li>{inline(w)}</li>' for w in S['where']) + '</ul>')
            if S.get('steps'): out.append('<h3>Try it this week</h3><ol>' + ''.join(f'<li><strong>{inline(s["t"])}.</strong> {inline(s.get("d"))}</li>' for s in S['steps']) + '</ol>')
            if S.get('pitfall'): out.append('<h3>Where it goes wrong</h3>' + md(S['pitfall']))
            if S.get('question'): out.append(f'<p><strong>A question to carry:</strong> {inline(S["question"])}</p>')
        if k == 'ashes' and S.get('asks'): out.append(f'<blockquote>{inline(S["asks"])}</blockquote>')
    J = I['journey']
    out.append(f'<h2>Continue Your Journey</h2><p>{inline(J["text"])}</p><p><a href="{e(absu(J["url"]))}">{e(J["button"])} →</a></p>')
    out.append('<p>' + ' · '.join(f'<a href="{e(absu(u))}">{l}</a>' for l, u in from_episode(I)) + '</p>')
    out.append(f'<p><em>{inline(I["signoff"])}</em></p><p>Mind Anchor · Jai</p>')
    if I.get('sources'): out.append('<h3>Sources</h3><ol>' + ''.join(f'<li>{e(s["section"])}. {inline(s["text"])}</li>' for s in I['sources']) + '</ol>')
    return ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>LinkedIn copy · ' + e(I['title']) + '</title></head>'
            '<body style="max-width:680px;margin:40px auto;font:17px/1.6 Georgia,serif;padding:0 18px">'
            f'<p style="font:13px sans-serif;background:#F5EFE0;padding:10px 14px">LinkedIn: title <b>{e(I["title"])}</b>. Cover image: the newsletter cover. Select everything below this box, copy, and paste into the article body.</p>'
            f'<h1>{e(I["title"])}</h1>' + '\n'.join(out) + '</body></html>')


def main():
    src = sys.argv[1]
    I = json.load(open(src))
    prev = sys.argv[sys.argv.index('--preview') + 1] if '--preview' in sys.argv else None
    n = I['n']
    if prev:
        os.makedirs(prev, exist_ok=True)
        open(os.path.join(prev, f'Issue{n:02d}.html'), 'w').write(web(I))
        open(os.path.join(prev, f'Issue{n:02d}-email.html'), 'w').write(email(I))
        open(os.path.join(prev, f'Issue{n:02d}-email.txt'), 'w').write(email_text(I))
        open(os.path.join(prev, f'Issue{n:02d}-linkedin.html'), 'w').write(linkedin(I))
        print('preview written to', prev)
        return
    out = os.path.join(HERE, 'out')
    os.makedirs(out, exist_ok=True)
    open(os.path.join(REPO, f'Issue{n:02d}.html'), 'w').write(web(I))
    os.makedirs(os.path.join(REPO, 'email'), exist_ok=True)
    em = email(I).replace('<meta name="color-scheme" content="light">', '<meta name="color-scheme" content="light"><meta name="robots" content="noindex">')
    open(os.path.join(REPO, 'email', f'Issue{n:02d}.html'), 'w').write(em)
    open(os.path.join(REPO, 'email', f'Issue{n:02d}.txt'), 'w').write(email_text(I))
    open(os.path.join(out, f'Issue{n:02d}-email.html'), 'w').write(em)
    open(os.path.join(out, f'Issue{n:02d}-email.txt'), 'w').write(email_text(I))
    open(os.path.join(out, f'Issue{n:02d}-linkedin.html'), 'w').write(linkedin(I))
    # the site's page list (titles and descriptions) and the library
    lst = os.path.join(os.path.dirname(REPO), 'mindanchor-jai.github.io', '_build', 'outside', 'newsletters.json')
    L = [x for x in json.load(open(lst)) if x['n'] != n] + [{'file': f'Issue{n:02d}.html', 'n': n, 'title': I['title'], 'desc': I.get('library_desc') or plain(I['subtitle'])}]
    L.sort(key=lambda x: x['n'])
    json.dump(L, open(lst, 'w'), ensure_ascii=False, indent=1)
    lib = os.path.join(REPO, 'index.html')
    s = open(lib).read()
    item = f'<a class="iss" href="Issue{n:02d}.html"><span class="no">{n}</span><div><h3>{e(I["title"])}</h3><p>{e(I.get("library_desc") or plain(I["subtitle"]))}</p></div><span class="go">Read →</span></a>'
    if f'href="Issue{n:02d}.html"' in s:
        s = re.sub(rf'<a class="iss" href="Issue{n:02d}\.html">[\s\S]*?</a>', lambda m: item, s, count=1)
    else:
        s = s.replace('<a class="iss" href=', item + '<a class="iss" href=', 1)
    open(lib, 'w').write(s)
    print(f'Issue{n:02d}: web, email, plain text and LinkedIn copy written; library updated. Now run build_outside.py.')


if __name__ == '__main__':
    main()
