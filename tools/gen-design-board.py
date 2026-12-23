#!/usr/bin/env python3
"""Writes design/faces.html: mockups of the Udewa watch face.

The face is drawn once at the 466 x 466 size of the Xiaomi Watch 2 display and
shown in Ma no Iro Kuromurasaki, Ma no Iro Byakuroku and always-on mode.
Colours are Ma no Iro 0.4.1 tokens.
"""
import math
import pathlib

from udewa_apps import ANGLES, APPS, BUBBLE, DEFAULTS, RING, SETS
from udewa_readings import READING_SETS, READINGS

C = 233            # centre of the display


def point(angle, radius):
    a = math.radians(angle)
    return C + radius * math.sin(a), C - radius * math.cos(a)


def call(name, arg, role='string'):
    return f'<span class="fn">{name}</span>(<span class="{role}">{arg}</span>)'


NULL = '<span class="kw">null</span>'
DATE = call('date', '"Thu 26 Dec"')


READINGS_HTML = {key: call(reading[0], reading[2], 'num') for key, reading in READINGS.items()}



def event(title='Design review', at='18:30–19:30'):
    if title is None:
        return f'<div>{call("next", NULL, "kw")}</div>'
    return f'<div class="title">{call("next", f"&quot;{title}&quot;")}</div><div>{call("at", f"&quot;{at}&quot;")}</div>'


def numbers(rows):
    """Line numbers: the time, the date, the readings, then the event."""
    tops = [82, 142] + [170 + 28 * i for i in range(rows)] + [174 + 28 * rows]
    return ''.join(f'<div class="ln" style="top: {y}px">{n}</div>' for n, y in enumerate(tops, 1))


def ground(count):
    """A band behind the current line, and a hairline joining the shortcuts."""
    (x1, y1), (x2, y2) = point(ANGLES[count][0] + 12, RING), point(ANGLES[count][-1] - 12, RING)
    return (f'<div class="active" style="top: 58px; width: 466px; height: 78px; background: var(--hl)"></div>'
            f'<svg class="active" width="466" height="466"><path d="M{x1:.1f} {y1:.1f}A{RING} {RING} 0 0 0 {x2:.1f} {y2:.1f}" '
            'fill="none" stroke="var(--overlay)" stroke-width="2"/></svg>')


def face(ev=None, apps=DEFAULTS, readings='essentials'):
    count, rows = len(apps), READING_SETS[readings][1]
    status = ''.join('<br>' + ' '.join(READINGS_HTML[key] for key in row) for row in rows)
    bubbles = ''
    for glyph, angle in zip(apps, ANGLES[count]):
        x, y = point(angle, RING)
        bubbles += (f'<div class="bubble active" style="left: {x - BUBBLE / 2:.0f}px; top: {y - BUBBLE / 2:.0f}px">'
                    f'<svg width="32" height="32"><use href="#g-{glyph}"/></svg></div>')
    return f'''{ground(count)}
<div class="buffer">{numbers(len(rows))}
<div class="time">10:08</div>
<div class="cursor active"></div>
<div class="code" style="top: 142px">{DATE}{status}</div>
<div class="code event rows{len(rows)}" style="top: {174 + 28 * len(rows)}px">{ev or event()}</div>
</div>
{bubbles}'''


def page(title, value, index, **shown):
    """A setup page: the face as the watch's editor previews it, the setting's name and its value."""
    dots = ''.join(f'<i class="{"on" if i == index else ""}"></i>' for i in range(4))
    return (f'<div class="mini">{face(**shown)}</div><div class="ui value">{title}<b>{value}</b></div>'
            f'<div class="ui dots">{dots}</div>')


def picker(title, rows, chosen):
    items = ''
    for i, (icon, name) in enumerate(rows):
        items += f'<div class="item{" chosen" if i == chosen else ""}">{icon}<span>{name}</span></div>'
    return f'<div class="ui heading">{title}</div><div class="ui list">{items}</div>'


def glyph(key, size=30):
    return f'<svg class="glyph" width="{size}" height="{size}"><use href="#g-{key}"/></svg>'


SWATCH = '<svg width="30" height="30"><circle cx="15" cy="15" r="13" fill="{0}" stroke="#555555" stroke-width="1.500"/><circle cx="15" cy="15" r="5" fill="{1}"/></svg>'
FLAVOR_ROWS = [(SWATCH.format('#141414', '#98fc70'), 'Kuromurasaki'), (SWATCH.format('#f7f7f7', '#90039f'), 'Byakuroku')]
SET_ROWS = [(glyph(apps[0]), name) for name, apps in SETS.values()]
READING_ROWS = [('', name) for name, _ in READING_SETS.values()]
OPTIONS = '<div class="ui heading">Options</div><div class="ui list">' + ''.join(
    f'<div class="item"><span>{name}</span><i class="toggle{" on" if on else ""}"></i></div>'
    for name, on in (('Blinking cursor', True), ('Line numbers', True), ('Event in always-on', True))) + '</div>'
APP_GRID = '<div class="apps">' + ''.join(
    f'<figure><div class="bubble kuro" style="position: static">{glyph(key, 32)}</div><figcaption>{name}</figcaption></figure>'
    for key, (name, _, _) in APPS.items()) + '</div>'

SET_LIST = ''.join(f'<li><b>{name}</b>: {", ".join(APPS[key][0] for key in keys)}</li>' for name, keys in SETS.values())

SECTIONS = [
    ('The face',
     'An editor buffer on a round screen. Line one is the time, and the seed is its cursor. Then the date, the readings, '
     'and the next event, which fills the space inside the ring. Code is set at 19 px. Up to five 70 px shortcuts ring the lower edge. '
     'Always-on has no shortcuts, so the buffer moves down to the middle of the screen.',
     [('kuro byaku aod', '', face())]),
    ('The readings',
     'Each set answers one question. <b>Essentials:</b> what is it like outside, and will the watch last. '
     '<b>Day:</b> the same, plus how the body is doing. <b>Workout:</b> how hard am I going; heart rate leads and the weather is gone. '
     '<b>Desk:</b> have I been sitting too long. <b>Battery:</b> as little as possible. '
     'A line with <code>temp</code> opens the weather when tapped, a line with steps, heart rate, calories or standing opens Mi Fitness, '
     'and the date always opens the weather. A line with only the battery opens the weather too. '
     'Temperature comes from Xiaomi Weather, calories and standing hours from Mi Fitness; the rest are built into the watch. '
     'A reading with no value reads <code>null</code>.',
     [('kuro', 'Essentials (default)', face(readings='essentials')),
      ('kuro byaku aod', 'Day', face(readings='day')),
      ('kuro', 'Workout', face(readings='workout')),
      ('kuro', 'Desk', face(readings='desk')),
      ('kuro', 'Battery', face(readings='battery')),
      ('kuro', 'Day, long event', face(readings='day', ev=event('Quarterly planning with the platform team', '09:00–10:30')))]),
    ('The event',
     'The event has four lines: up to three for the title, about forty-five characters, then the time. '
     'A longer title ends in an ellipsis, and no event reads <code>next(null)</code>.',
     [('kuro', 'None', face(ev=event(None))),
      ('kuro', 'Long', face(ev=event('Quarterly planning with the platform team', '09:00–10:30'))),
      ('aod', 'Long', face(ev=event('Quarterly planning with the platform team', '09:00–10:30'))),
      ('byaku', 'Too long', face(ev=event('Dinner with Minh and Thao at the new place on Nguyen Hue street', '19:00–21:00')))]),
    ('The shortcuts',
     'Shortcuts are chosen as a set: a named row of two to five discs. Every app has an icon drawn in the palette. '
     'A set that is not listed is added to the sets table and the face is rebuilt.'
     f'<ul>{SET_LIST}</ul>' + APP_GRID,
     [('kuro', name, face(apps=keys)) for name, keys in SETS.values()]),
    ('Setup',
     'Four pages, swiped sideways: the flavor, the shortcut set, the readings set and the options. '
     'Turning the crown changes the value and the face behind follows; tapping a page opens its list. '
     'The watch draws these screens itself, so this shows what they hold, not exactly how they look.',
     [('kuro', 'Page 1', page('Flavor', 'Kuromurasaki', 0)),
      ('kuro', 'Page 2', page('Shortcuts', 'Music', 1, apps=SETS['music'][1])),
      ('kuro', 'Its list', picker('Shortcuts', SET_ROWS, 1)),
      ('kuro', 'Page 3', page('Readings', 'Day', 2, readings='day')),
      ('kuro', 'Its list', picker('Readings', READING_ROWS, 1)),
      ('kuro', 'Page 4', OPTIONS)]),
]

PAGE = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Udewa watch face</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500&family=JetBrains+Mono:wght@400;500&display=swap">
<style>
/* Generated by tools/gen-design-board.py. */
:root { color-scheme: dark; }
* { box-sizing: border-box; }
body { margin: 0; background: #0b0b0c; color: #d8d8d8; font-family: Inter, system-ui, sans-serif; }
main { max-width: 1640px; margin: 0 auto; padding: 48px 32px 96px; }
h1 { font-size: 28px; font-weight: 500; margin: 0; }
section { margin-top: 64px; }
h2 { font-size: 22px; font-weight: 500; margin: 0 0 6px; }
section > .text { margin: 0 0 24px; max-width: 78ch; color: #9a9a9a; line-height: 1.5; }
section > .text ul { margin: 12px 0 0; padding-left: 20px; } section > .text b { color: #cfcfcf; font-weight: 500; }
code { font-family: 'JetBrains Mono', monospace; font-size: .92em; color: #cfcfcf; }
.row { display: flex; flex-wrap: wrap; gap: 28px; }
figure { margin: 0; }
figcaption { text-align: center; margin-top: 6px; font-size: 14px; color: #8a8a8a; }

.kuro { --ground:#141414; --hl:#232323; --overlay:#262626; --muted:#898989; --subtle:#b1b1b1; --text:#e4e4e4;
  --keyword:#cc79d9; --number:#e8c2f0; --function:#9cdc88; --string:#a3b8f8; --seed:#98fc70; }
.byaku { --ground:#f7f7f7; --hl:#e8e8e8; --overlay:#dfdfdf; --muted:#676767; --subtle:#424242; --text:#222222;
  --keyword:#761d81; --number:#895a91; --function:#27540f; --string:#305daf; --seed:#90039f; }
/* Always-on: black ground, ink only. */
.aod { --ground:#000000; --muted:#898989; --subtle:#898989; --text:#e4e4e4;
  --keyword:#898989; --number:#e4e4e4; --function:#898989; --string:#e4e4e4; }
.aod .active { display: none; }

.watch { position: relative; width: 372px; height: 472px; }
.device { position: absolute; width: 600px; height: 760px; transform: scale(.62); transform-origin: 0 0; }
.screen { position: absolute; left: 67px; top: 147px; width: 466px; height: 466px; border-radius: 50%; overflow: hidden;
  background: var(--ground); color: var(--text); font-family: 'JetBrains Mono', monospace; }
.screen > * { position: absolute; left: 0; top: 0; }
.time { left: 106px; top: 52px; font-size: 76px; line-height: 88px; font-weight: 500; }
.cursor { left: 338px; top: 66px; width: 10px; height: 62px; background: var(--seed); }
.buffer { width: 466px; height: 466px; }
.buffer > * { position: absolute; }
/* Always-on has no shortcuts, so the buffer moves down to the middle of the screen. */
.aod .buffer { transform: translate(13px, 46px); }
.code { left: 110px; font-size: 19px; line-height: 28px; white-space: nowrap; color: var(--subtle); }
.event { width: 250px; white-space: normal; }
.event .title { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 3; overflow: hidden; }
.event.rows2 .title { -webkit-line-clamp: 2; }
.fn { color: var(--function); } .string { color: var(--string); } .num { color: var(--number); } .kw { color: var(--keyword); }
.ln { left: 66px; width: 26px; text-align: right; font-size: 15px; line-height: 28px; color: var(--muted); }
.bubble { width: 70px; height: 70px; border-radius: 50%; background: var(--overlay); display: flex; align-items: center; justify-content: center; }
.glyph, .bubble svg { fill: none; stroke: var(--text); stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
.apps { display: flex; flex-wrap: wrap; gap: 20px 12px; margin-top: 24px; }
.apps figure { width: 96px; display: flex; flex-direction: column; align-items: center; }
/* Setup screens, drawn by the watch in its own type. */
.mini { left: 98px; top: 44px; width: 466px; height: 466px; transform: scale(.58); transform-origin: 0 0; border-radius: 50%; overflow: hidden; background: var(--ground); outline: 3px solid var(--overlay); }
.mini > * { position: absolute; }
.ui { font-family: Inter, sans-serif; width: 466px; text-align: center; }
.value { top: 330px; font-size: 19px; line-height: 26px; color: var(--muted); }
.value b { display: block; font-size: 24px; line-height: 32px; font-weight: 500; color: var(--text); }
.dots { top: 412px; display: flex; justify-content: center; gap: 8px; }
.dots i { width: 8px; height: 8px; border-radius: 50%; background: var(--overlay); }
.dots i.on { background: var(--text); }
.heading { top: 44px; font-size: 22px; line-height: 30px; color: var(--muted); }
.list { left: 58px; top: 92px; width: 350px; display: flex; flex-direction: column; gap: 8px; }
.item { height: 68px; padding: 0 22px; flex: none; border-radius: 34px; background: var(--overlay); display: flex; align-items: center; gap: 16px; font-size: 24px; text-align: left; }
.toggle { margin-left: auto; width: 46px; height: 26px; border-radius: 13px; background: var(--muted); position: relative; }
.toggle::after { content: ''; position: absolute; left: 3px; top: 3px; width: 20px; height: 20px; border-radius: 50%; background: var(--ground); }
.toggle.on { background: var(--text); }
.toggle.on::after { left: 23px; }
.item.chosen { outline: 3px solid var(--text); outline-offset: -3px; }
</style>
</head>
<body>
<svg width="0" height="0" style="position: absolute" aria-hidden="true">
  <defs>
    <linearGradient id="metal" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#eeeff1"/><stop offset=".5" stop-color="#b9bbc0"/><stop offset="1" stop-color="#8d8f95"/></linearGradient>
    <linearGradient id="lug" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#a9abb0"/><stop offset=".5" stop-color="#d9dadd"/><stop offset="1" stop-color="#96989d"/></linearGradient>
    <linearGradient id="strap" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#b3b4b8"/><stop offset=".15" stop-color="#d2d3d6"/><stop offset=".85" stop-color="#d2d3d6"/><stop offset="1" stop-color="#b3b4b8"/></linearGradient>
  </defs>
  <!-- Xiaomi Watch 2: round case with integrated lugs, two slim pushers on the right, ticked inner bezel. -->
  <symbol id="frame" viewBox="0 0 600 760">
    <path fill="url(#lug)" d="M150 108H450Q466 108 472 126L524 300V460L472 634Q466 652 450 652H150Q134 652 128 634L76 460V300L128 126Q134 108 150 108Z"/>
    <rect x="166" y="0" width="268" height="170" rx="30" fill="url(#strap)"/>
    <rect x="166" y="590" width="268" height="170" rx="30" fill="url(#strap)"/>
    <rect x="-25" y="-287" width="50" height="16" rx="6" fill="#a4a6ab" transform="translate(300 380) rotate(62)"/>
    <rect x="-25" y="-287" width="50" height="16" rx="6" fill="#8f9196" transform="translate(300 380) rotate(118)"/>
    <circle cx="300" cy="380" r="274" fill="url(#metal)"/>
    <circle cx="300" cy="380" r="262" fill="none" stroke="#f4f4f6" stroke-opacity=".7" stroke-width="2"/>
    <circle cx="300" cy="380" r="258" fill="#050505"/>
    <g stroke="#55575b" stroke-width="2.500" stroke-linecap="round">TICKS</g>
    <path d="M291 128h18l-9 12z" fill="#8a8c90"/>
  </symbol>
GLYPHS
</svg>
<main>
<h1>Udewa watch face</h1>
SECTIONS
</main>
<script>
const MODES = { kuro: "Ma no Iro Kuromurasaki", byaku: "Ma no Iro Byakuroku", aod: "Always-on" };
for (const template of document.querySelectorAll("template")) {
  for (const mode of template.dataset.modes.split(" ")) {
    const figure = document.createElement("figure");
    const caption = [template.dataset.caption, MODES[mode]].filter(Boolean).join(" · ");
    figure.innerHTML = `<div class="watch"><div class="device"><svg width="600" height="760"><use href="#frame"/></svg><div class="screen ${mode}"></div></div></div><figcaption>${caption}</figcaption>`;
    figure.querySelector(".screen").append(template.content.cloneNode(true));
    template.parentElement.querySelector(".row").append(figure);
  }
}
</script>
</body>
</html>
'''


def ticks():
    marks = ''
    for hour in range(1, 12):
        a = math.radians(hour * 30)
        marks += (f'<path d="M{300 + 241 * math.sin(a):.1f} {380 - 241 * math.cos(a):.1f}'
                  f'L{300 + 251 * math.sin(a):.1f} {380 - 251 * math.cos(a):.1f}"/>')
    return marks


def sections():
    html = ''
    for title, text, panels in SECTIONS:
        templates = '\n'.join(f'<template data-modes="{modes}" data-caption="{caption}">\n{body}\n</template>'
                              for modes, caption, body in panels)
        html += f'<section>\n<h2>{title}</h2>\n<div class="text">{text}</div>\n<div class="row"></div>\n{templates}\n</section>\n'
    return html


out = pathlib.Path(__file__).resolve().parent.parent / 'design' / 'faces.html'
GLYPHS = '\n'.join(f'  <symbol id="g-{key}" viewBox="0 0 24 24">{shape}</symbol>' for key, (_, _, shape) in APPS.items())
out.write_text(PAGE.replace('TICKS', ticks()).replace('GLYPHS', GLYPHS).replace('SECTIONS', sections()))
print(out)
