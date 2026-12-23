#!/usr/bin/env python3
"""Generate the Udewa watch face from Ma no Iro's palette.json.

Every colour in the output comes from the palette, with one documented
exception: the ambient ground is pure black (see AMBIENT_GROUND).

The shortcut apps and sets come from udewa_apps.py, the readings from udewa_readings.py.

    python3 tools/gen-face.py            write watchface.xml and strings.xml
    python3 tools/gen-face.py --check    fail if the committed files have drifted
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from udewa_apps import ANGLES, APPS, BUBBLE, RING, SETS
from udewa_readings import READING_SETS, READINGS, SLOT

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PALETTE = ROOT.parent / "design-system" / "ma-no-iro" / "palette.json"
RES = ROOT / "face" / "src" / "main" / "res"
FACE = RES / "raw" / "watchface.xml"
STRINGS = RES / "values" / "strings.xml"

# Exception to Ma no Iro rule R5 and the "no colour outside palette.json" rule.
# An always-on OLED face keeps unlit pixels off, so the ambient ground is black.
AMBIENT_GROUND = "#000000"

# Face role -> palette token, per flavor. The list order is the index used by
# [CONFIGURATION.flavor.N] in the face. In ambient mode both flavors sit on
# black, so Byakuroku uses its light ink steps there; its accents are made for
# a light ground.
ROLES = ["ground", "text", "subtle", "muted", "keyword", "number", "function", "string", "seed",
         "line", "overlay", "ambient_text", "ambient_subtle"]
TOKENS = {
    "kuromurasaki": ["base", "text", "subtle", "muted", "keyword", "special", "function", "string", "seed",
                     "hl_med", "overlay", "text", "muted"],
    "byakuroku": ["base", "text", "subtle", "muted", "keyword", "special", "function", "string", "seed",
                  "hl_med", "overlay", "base", "dim"],
}
IDX = {role: i for i, role in enumerate(ROLES)}
# Always-on mode has ink only: syntax colour falls back to one of two ink steps.
AMBIENT_ROLE = {"text": "ambient_text", "string": "ambient_text", "number": "ambient_text",
                "subtle": "ambient_subtle", "muted": "ambient_subtle", "function": "ambient_subtle",
                "keyword": "ambient_subtle"}

XIAOMI_WEATHER = "com.xiaomi.wearweather/com.xiaomi.wearweather.view.WeatherComplicationService"
# A local test source. Never the default in a committed face.
FIXTURE = "dev.udewa.fixture/dev.udewa.fixture.FixtureService"

SIZE = 466          # the Xiaomi Watch 2 display
X = 110             # left edge of the code column
WIDTH = 250         # width of the code column where the shortcuts flank it
LINE = 28           # height of one code line
CODE = 19           # code font size
COLUMNS = 21        # characters that fit in WIDTH
# Characters a line can lose when the text wraps at a word.
WRAP_SLACK = 8
ROWS = {"time": 52, "date": 142, "status": 170, "event": 202}
# Always-on mode has no shortcuts, so everything moves to the middle of the screen.
AMBIENT_SHIFT = (13, 46)
ICON = 32
MONO = "jetbrains_mono_regular"
MONO_MEDIUM = "jetbrains_mono_medium"
T = "[COMPLICATION.TEXT]"
TITLE = "[COMPLICATION.TITLE]"
OPTIONS = {"blink": "Blinking cursor", "lineNumbers": "Line numbers", "ambientEvent": "Event in always-on"}


def argb(hex_rgb):
    """#rrggbb from the palette -> opaque #ffrrggbb as Android reads it."""
    assert len(hex_rgb) == 7 and hex_rgb[0] == "#", hex_rgb
    return "#ff" + hex_rgb[1:]


def flavor_colors(flavor, name):
    out = []
    for token in TOKENS[name]:
        token = flavor["aliases"].get(token, token)
        out.append(argb(flavor["colors"][token]["hex"]))
    return " ".join(out)


def color(role):
    return f"[CONFIGURATION.flavor.{IDX[role]}]"


def attr(expression):
    return escape(expression, {"'": "&apos;", '"': "&quot;"})


# --- Xiaomi Weather reading ---------------------------------------------------

def slash_ok(p):
    """First slash at index p with a decimal point two characters before it."""
    return f'(subText({T}, {p}, {p + 1}) == "/" && subText({T}, {p - 2}, {p - 1}) == ".")'


LONG_ENOUGH = f"(textLength({T}) > 60)"
ANY_OK = "(" + " || ".join(slash_ok(p) for p in (3, 4, 5, 6)) + ")"
VALID = f"{LONG_ENOUGH} && {ANY_OK}"
NEGATIVE = f'(subText({T}, 0, 1) == "-")'
NEGATIVE_ZERO = f'(subText({T}, 0, 5) == "-0.0/")'
SIGN = f'({NEGATIVE} && !{NEGATIVE_ZERO}) ? "−" : ""'


def digits():
    """The reading as received, with its decimal. A reading ending in .0 is shown whole.
    The Watch Face Format cannot round, so the decimal is kept instead of cut."""
    expression = '""'
    start = f"{NEGATIVE} ? 1 : 0"
    for p in (6, 5, 4, 3):
        whole = f'(subText({T}, {p - 1}, {p}) == "0")'
        shown = f"({whole} ? subText({T}, {start}, {p - 2}) : subText({T}, {start}, {p}))"
        expression = f"({slash_ok(p)} ? {shown} : {expression})"
    return expression


# --- XML helpers -------------------------------------------------------------

def hide_in(mode_active):
    """Attribute and child for a part shown only in active mode, or only in ambient mode."""
    if mode_active:
        return 'alpha="255"', '<Variant mode="AMBIENT" target="alpha" value="0" />'
    return 'alpha="0"', '<Variant mode="AMBIENT" target="alpha" value="255" />'


def run(role, text, *params):
    """One coloured stretch of a line: literal text, or a template with parameters."""
    return role, text, params


def fonts(runs, active, size, family):
    out = ""
    for role, text, params in runs:
        body = escape(text)
        if params:
            body = "<Template>" + body + "".join(f"<Parameter expression='{attr(p)}' />" for p in params) + "</Template>"
        out += f'<Font family="{family}" size="{size}" color="{color(role if active else AMBIENT_ROLE[role])}">{body}</Font>'
    return out


def line(x, y, w, runs, lines=1, size=CODE, align="START", ambient=True):
    """A line of code: once for active mode, and once in ink, moved to the middle, for ambient mode."""
    out = ""
    for active in (True, False) if ambient else (True,):
        alpha, variant = hide_in(active)
        dx, dy = (0, 0) if active else AMBIENT_SHIFT
        out += (f'<PartText x="{x + dx}" y="{y + dy}" width="{w}" height="{LINE * lines}" {alpha}>{variant}'
                f'<Text align="{align}" ellipsis="TRUE" maxLines="{lines}">{fonts(runs, active, size, MONO)}</Text></PartText>\n')
    return out


def rect(x, y, w, h, fill, active=True):
    alpha, variant = hide_in(active)
    return (f'<PartDraw x="{x}" y="{y}" width="{w}" height="{h}" {alpha}>{variant}'
            f'<Rectangle x="0" y="0" width="{w}" height="{h}"><Fill color="{fill}" /></Rectangle></PartDraw>\n')


def cover(y, w, h):
    """Hides the fallback line drawn underneath a slot once the slot has data."""
    dx, dy = AMBIENT_SHIFT
    return rect(0, y, w, h, color("ground")) + rect(dx, y + dy, w, h, argb(AMBIENT_GROUND), active=False)


def condition(expression, then, otherwise):
    return (f'<Condition><Expressions><Expression name="test">{escape(expression)}</Expression></Expressions>\n'
            f'<Compare expression="test">\n{then}</Compare>\n<Default>\n{otherwise}</Default></Condition>\n')


def boolean(option, on, off=""):
    return (f'<BooleanConfiguration id="{option}">\n<BooleanOption id="TRUE">\n{on}</BooleanOption>\n'
            f'<BooleanOption id="FALSE">\n{off}</BooleanOption>\n</BooleanConfiguration>\n')


def call(name, role, text, *params):
    """name(value) as code. The caller supplies the value's colour."""
    return [run("function", name), run("subtle", "("), run(role, text, *params), run("subtle", ")")]


def quoted(name, value):
    """name("value") as code, with the value as a string."""
    return [run("function", name), run("subtle", '("'), run("string", "%s", value), run("subtle", '")')]


NULL = ("keyword", "null")
# The space is a template parameter: a literal space at the edge of a run is dropped.
SPACE = [run("subtle", "%s", '" "')]
# True when the chosen readings set has two lines. The event then starts one line lower.
TWO_ROWS = " || ".join(f'[CONFIGURATION.readings] == "{key}"' for key, (_, rows) in READING_SETS.items() if len(rows) == 2) or "0 == 1"
for _key, (_name, _rows) in READING_SETS.items():
    assert 1 <= len(_rows) <= 2 and all(1 <= len(row) <= 2 for row in _rows), _key
    assert all(sum(not READINGS[k][1].startswith("[") for k in row) <= 1 for row in _rows), _key


def shifted(content, expression, dy=LINE, w=SIZE, h=SIZE):
    """Content moved down by dy while the expression holds."""
    return (f'<Group name="shift" x="0" y="0" width="{w}" height="{h}">'
            f'<Transform target="y" value="{attr(f"({expression}) ? {dy} : 0")}" />\n{content}</Group>\n')


def shown_if(content, expression):
    return (f'<Group name="shown" x="0" y="0" width="{SIZE}" height="{SIZE}">'
            f'<Transform target="alpha" value="{attr(f"({expression}) ? 255 : 0")}" />\n{content}</Group>\n')


def readings_row(keys, slot_value=None, absent=()):
    """One line of readings as runs. slot_value is the runs for the wired-in reading, or None for null.
    The readings in `absent` are written as null."""
    runs = []
    for key in keys:
        word, source = READINGS[key][:2]
        if runs:
            runs += SPACE
        if not source.startswith("["):
            runs += call(word, *(slot_value or NULL))
        elif key in absent:
            runs += call(word, *NULL)
        else:
            runs += call(word, "number", "%s", source)
    return runs


def readings_line(x, y, w, keys, slot_value=None, absent=(), settled=()):
    """A line of readings, with null for each reading that has no value just now."""
    for key in keys:
        present = READINGS[key][3]
        if present and key not in settled:
            has = readings_line(x, y, w, keys, slot_value, absent, settled + (key,))
            lacks = readings_line(x, y, w, keys, slot_value, absent + (key,), settled + (key,))
            return condition(present, has, lacks)
    return line(x, y, w, readings_row(keys, slot_value, absent))


# --- The buffer --------------------------------------------------------------

def clock(active):
    alpha, variant = hide_in(active)
    dx, dy = (0, 0) if active else AMBIENT_SHIFT
    role = "text" if active else "ambient_text"
    return f"""<DigitalClock x="{X - 4 + dx}" y="{ROWS['time'] + dy}" width="240" height="88" {alpha}>{variant}
    <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="START" x="0" y="0" width="240" height="88">
        <Font family="{MONO_MEDIUM}" size="76" color="{color(role)}" />
    </TimeText>
</DigitalClock>
"""


def cursor():
    """The seed, as the cursor after the time. Absent in ambient mode."""
    alpha, variant = hide_in(True)

    def block(transform):
        return (f'<PartDraw x="0" y="0" width="10" height="62">{transform}'
                f'<Rectangle x="0" y="0" width="10" height="62"><Fill color="{color("seed")}" /></Rectangle></PartDraw>\n')

    blinking = block('<Transform target="alpha" value="[SECOND] % 2 == 0 ? 255 : 0" />')
    return f"""<Group name="cursor" x="{X + 228}" y="{ROWS['time'] + 14}" width="10" height="62" {alpha}>{variant}
{boolean("blink", blinking, block(""))}</Group>
"""


def number(n, y, ambient=True):
    return line(X - 44, y, 26, [run("muted", str(n))], size=15, align="END", ambient=ambient)


def slot_size(w, h):
    """A slot reaches far enough to hold its ambient copy, which sits lower and to the right.
    Its bounding box must reach as far, because nothing is drawn outside the box."""
    return w + AMBIENT_SHIFT[0], h + AMBIENT_SHIFT[1]


def data_slot(slot_id, name, provider, y, h, inside):
    """A wired-in data source. It draws only what the chosen readings set asks of it."""
    w = SIZE - X - 48
    sw, sh = slot_size(w, h)
    return f"""<ComplicationSlot slotId="{slot_id}" displayName="{name}" x="{X}" y="{y}" width="{sw}" height="{sh}"
    supportedTypes="SHORT_TEXT EMPTY" isCustomizable="FALSE">
    <DefaultProviderPolicy defaultSystemProvider="EMPTY" defaultSystemProviderType="EMPTY"
        primaryProvider="{provider}" primaryProviderType="SHORT_TEXT" />
    <BoundingBox x="0" y="0" width="{sw}" height="{sh}" />
    <Complication type="SHORT_TEXT">
        <Group name="reading" x="0" y="0" width="{sw}" height="{sh}">
<ListConfiguration id="readings">
{inside}</ListConfiguration>
        </Group>
    </Complication>
</ComplicationSlot>
"""


# Text from an app's source is shown as received when it is short enough to be a number.
PLAIN_OK = f"textLength({T}) > 0 && textLength({T}) <= 6"


def readings(source):
    """Lines 3 and 4. The chosen set decides what is on them.

    Built-in readings are plain text. A line with a reading from an app is drawn again inside that
    app's slot, over the null version underneath, so the readings after it follow its width.
    The weather slot starts at the date line, so tapping the date opens the weather app."""
    w = SIZE - X - 48
    plain = ""
    for key, (_, rows) in READING_SETS.items():
        under = "".join(readings_line(X, ROWS["status"] + LINE * r, w, keys) for r, keys in enumerate(rows))
        plain += f'<ListOption id="{key}">\n{under}</ListOption>\n'
    out = f'<ListConfiguration id="readings">\n{plain}</ListConfiguration>\n'

    wired = [key for key, reading in READINGS.items() if not reading[1].startswith("[")
             and any(key in row for _, rows in READING_SETS.values() for row in rows)]
    # The weather slot comes last, so it is the one on top where slots overlap: a line with
    # nothing of its own to open, such as the battery alone, then opens the weather.
    ids = {key: slot_id for slot_id, key in zip([0] + list(range(2, 9)), sorted(wired, key=lambda k: READINGS[k][1] != SLOT))}
    for key in sorted(wired, key=lambda k: READINGS[k][1] == SLOT):
        slot_id, weather = ids[key], READINGS[key][1] == SLOT
        used = [r for _, rows in READING_SETS.values() for r, row in enumerate(rows) if key in row]
        # The weather slot also holds the date line. Any other slot holds just the lines it is used on.
        first = -1 if weather else min(used)
        value, valid = (("number", "%s%s", SIGN, digits()), VALID) if weather else (("number", "%s", T), PLAIN_OK)
        inside = ""
        for set_key, (_, rows) in READING_SETS.items():
            over = ""
            for r, keys in enumerate(rows):
                if key in keys:
                    at = LINE * (r - first)
                    over = cover(at, w, LINE) + condition(valid, readings_line(0, at, w, keys, value), readings_line(0, at, w, keys))
            inside += f'<ListOption id="{set_key}">\n{over}</ListOption>\n'
        out += data_slot(slot_id, "slot_weather" if weather else f"slot_{key}", source if weather else READINGS[key][1],
                         ROWS["status"] + LINE * first, LINE * (max(used) - first + 1), inside)
    return out


def taps():
    """What a tap on a readings line opens: the app of the first reading on it that has one.

    These sit above every slot, so the line decides and not whichever slot reaches over it.
    A line with nothing to open is left to the weather slot beneath."""
    options = ""
    for key, (_, rows) in READING_SETS.items():
        areas = ""
        for r, keys in enumerate(rows):
            target = next((READINGS[k][4] for k in keys if READINGS[k][4]), None)
            if target:
                areas += (f'<PartDraw x="{X}" y="{ROWS["status"] + LINE * r}" width="{WIDTH}" height="{LINE}">'
                          f'<Launch target="{target}" />'
                          f'<Rectangle x="0" y="0" width="{WIDTH}" height="{LINE}"><Fill color="#00000000" /></Rectangle></PartDraw>\n')
        options += f'<ListOption id="{key}">\n{areas}</ListOption>\n'
    return f'<ListConfiguration id="readings">\n{options}</ListConfiguration>\n'


def event_lines(name, when, ambient, most=3):
    """next("title") on one to `most` lines, then at("time") on the line after."""
    def block(lines):
        at = line(0, LINE * lines, WIDTH, quoted("at", when), ambient=ambient)
        return line(0, 0, WIDTH, quoted("next", name), lines, ambient=ambient) + condition(f"textLength({when}) > 0", at, "")

    # Monospaced, so the lines a title needs follow from its length. Wrapping at words can
    # need one line more than this allows; the title then ends in an ellipsis.
    room = COLUMNS - len('next("")')

    # A title too long for its lines is cut here, so that it keeps its closing quote and bracket.
    # The cut leaves room for the dots and for the space a wrap at a word can waste on each line.
    def cut(lines):
        keep = room + COLUMNS * (lines - 1) - len("...") - WRAP_SLACK * (lines - 1)
        short = f'subText({name}, 0, {keep})'
        at = line(0, LINE * lines, WIDTH, quoted("at", when), ambient=ambient)
        runs = [run("function", "next"), run("subtle", '("'), run("string", "%s...", short), run("subtle", '")')]
        whole = line(0, 0, WIDTH, runs, lines, ambient=ambient) + condition(f"textLength({when}) > 0", at, "")
        return condition(f"textLength({name}) <= {keep + len('...')}", block(lines), whole)

    longest = cut(2) if most == 2 else condition(f"textLength({name}) <= {room + COLUMNS - 2}", block(2), cut(3))
    return condition(f"textLength({name}) <= {room}", block(1), longest)


def event_slot():
    """The next event. With no event, next(null) shows through from underneath.
    Under two lines of readings it starts one line lower and its title has two lines, not three."""
    y, h = ROWS["event"], LINE * 4
    sw, sh = slot_size(WIDTH, h)

    def lines(name, when, ambient):
        lower = (f'<Group name="lower" x="0" y="{LINE}" width="{sw}" height="{sh - LINE}">\n'
                 f'{event_lines(name, when, ambient, most=2)}</Group>\n')
        return condition(TWO_ROWS, lower, event_lines(name, when, ambient))

    def body(name, when):
        covers = condition(TWO_ROWS, cover(LINE, WIDTH, h - LINE), cover(0, WIDTH, h))
        return f"""<Group name="event" x="0" y="0" width="{sw}" height="{sh}">
{covers}{boolean("ambientEvent", lines(name, when, True), lines(name, when, False))}</Group>
"""

    empty = shifted(boolean("ambientEvent",
                            line(X, y, WIDTH, call("next", *NULL)),
                            line(X, y, WIDTH, call("next", *NULL), ambient=False)), TWO_ROWS)
    return f"""{empty}<ComplicationSlot slotId="1" displayName="slot_event" x="{X}" y="{y}" width="{sw}" height="{sh}"
    supportedTypes="LONG_TEXT SHORT_TEXT EMPTY" isCustomizable="FALSE">
    <DefaultProviderPolicy defaultSystemProvider="NEXT_EVENT" defaultSystemProviderType="LONG_TEXT" />
    <BoundingBox x="0" y="0" width="{sw}" height="{sh}" />
    <Complication type="LONG_TEXT">
{body(T, TITLE)}    </Complication>
    <Complication type="SHORT_TEXT">
{body(TITLE, T)}    </Complication>
</ComplicationSlot>
"""


# --- Shortcuts ---------------------------------------------------------------

def on_ring(angle):
    a = math.radians(angle)
    return SIZE / 2 + RING * math.sin(a), SIZE / 2 - RING * math.cos(a)


def shortcuts():
    """The chosen set: a rail and its discs. Each disc draws its app's icon and opens it.
    Absent in ambient mode.

    The set is one list drawn once. Lists nested inside another list's options left the watch
    drawing the old layout after a change."""
    alpha, variant = hide_in(True)
    d, inset = BUBBLE, (BUBBLE - ICON) // 2
    options = ""
    for key, (_, apps) in SETS.items():
        angles = ANGLES[len(apps)]
        discs = ""
        for app, angle in zip(apps, angles):
            cx, cy = on_ring(angle)
            discs += f"""<Group name="{app}" x="{round(cx - d / 2)}" y="{round(cy - d / 2)}" width="{d}" height="{d}">
    <PartDraw x="0" y="0" width="{d}" height="{d}">
        <Launch target="{APPS[app][1]}" />
        <Ellipse x="0" y="0" width="{d}" height="{d}"><Fill color="{color('overlay')}" /></Ellipse>
    </PartDraw>
    <PartImage x="{inset}" y="{inset}" width="{ICON}" height="{ICON}" tintColor="{color('text')}">
        <Image resource="ic_{app}" />
    </PartImage>
</Group>
"""
        options += f"""<ListOption id="{key}">
<PartDraw x="0" y="0" width="{SIZE}" height="{SIZE}">
    <Arc centerX="{SIZE / 2}" centerY="{SIZE / 2}" width="{RING * 2}" height="{RING * 2}" startAngle="{angles[-1] - 12}" endAngle="{angles[0] + 12}" direction="CLOCKWISE">
        <Stroke color="{color('overlay')}" thickness="2" />
    </Arc>
</PartDraw>
{discs}</ListOption>
"""
    return f"""<Group name="shortcuts" x="0" y="0" width="{SIZE}" height="{SIZE}" {alpha}>{variant}
<ListConfiguration id="shortcuts">
{options}</ListConfiguration>
</Group>
"""


# --- Files -------------------------------------------------------------------

def configurations(palette, default_flavor, default_set, default_readings):
    slug = palette["slug"]
    flavors = "".join(
        f'\n            <ColorOption id="{slug}-{name}" displayName="flavor_{name}" colors="{flavor_colors(palette["flavors"][name], name)}" />'
        for name in TOKENS)
    sets = "".join(f'\n            <ListOption id="{key}" displayName="set_{key}" icon="ic_{apps[0]}" />' for key, (_, apps) in SETS.items())
    reads = "".join(f'\n            <ListOption id="{key}" displayName="readings_{key}" />' for key in READING_SETS)
    toggles = "".join(f'\n        <BooleanConfiguration id="{key}" displayName="option_{key}" defaultValue="TRUE" />' for key in OPTIONS)
    return f"""<UserConfigurations>
        <ColorConfiguration id="flavor" displayName="flavor_label" defaultValue="{slug}-{default_flavor}">{flavors}
        </ColorConfiguration>
        <ListConfiguration id="shortcuts" displayName="shortcuts_label" defaultValue="{default_set}">{sets}
        </ListConfiguration>
        <ListConfiguration id="readings" displayName="readings_label" defaultValue="{default_readings}">{reads}
        </ListConfiguration>{toggles}
    </UserConfigurations>"""


def render(palette, palette_sha, default_flavor, source=XIAOMI_WEATHER, default_set=None, default_readings=None):
    default_set = default_set or next(iter(SETS))
    default_readings = default_readings or next(iter(READING_SETS))
    status, event = ROWS["status"], ROWS["event"]
    numbers = "".join(number(n, y) for n, y in ((1, 82), (2, ROWS["date"]), (3, status)))
    numbers += shown_if(number(4, status + LINE), TWO_ROWS)
    date = line(X, ROWS["date"], WIDTH, call("date", "string", '"%s %s %s"', "[DAY_OF_WEEK_S]", "[DAY]", "[MONTH_S]"))

    # The event's number can be hidden in ambient mode, and is 5 under two lines of readings.
    def event_number(n, y):
        return boolean("ambientEvent", number(n, y), number(n, y, ambient=False))
    last = shown_if(event_number(4, event), f"!({TWO_ROWS})") + shown_if(event_number(5, event + LINE), TWO_ROWS)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!--
  GENERATED by tools/gen-face.py. Do not edit; change the generator and rerun.
  Palette: {palette['name']} {palette['version']}, palette.json sha256 {palette_sha}
  Colour order in each option: {', '.join(ROLES)}.
  The only colour not from the palette is the ambient ground, {AMBIENT_GROUND}.
-->
<WatchFace width="{SIZE}" height="{SIZE}">
    <Metadata key="CLOCK_TYPE" value="DIGITAL" />
    <Metadata key="PREVIEW_TIME" value="10:08:32" />
    {configurations(palette, default_flavor, default_set, default_readings)}
    <Scene backgroundColor="{argb(AMBIENT_GROUND)}">
<!-- Ground, and the band behind the current line. -->
{rect(0, 0, SIZE, SIZE, color('ground'))}{rect(0, 58, SIZE, 78, color('line'))}<!-- Line numbers. -->
{boolean("lineNumbers", numbers + last)}<!-- Line 1: the time, and the seed as its cursor. -->
{clock(True)}{clock(False)}{cursor()}<!-- Line 2: the date. -->
{date}<!-- Lines 3 and 4: the readings. -->
{readings(source)}<!-- The next event, under the readings. It comes after them so that a tap on it opens the calendar. -->
{event_slot()}<!-- What a tap on a readings line opens. -->
{taps()}<!-- Shortcuts. -->
{shortcuts()}    </Scene>
</WatchFace>
"""


def strings():
    rows = [("app_name", "Udewa"), ("flavor_label", "Flavor"),
            ("flavor_kuromurasaki", "Kuromurasaki"), ("flavor_byakuroku", "Byakuroku"),
            ("slot_weather", "Weather"), ("slot_event", "Event"), ("slot_kcal", "Calories"), ("slot_stand", "Standing"),
            ("shortcuts_label", "Shortcuts"), ("readings_label", "Readings")]
    rows += [(f"set_{key}", name) for key, (name, _) in SETS.items()]
    rows += [(f"readings_{key}", name) for key, (name, _) in READING_SETS.items()]
    rows += [(f"option_{key}", label) for key, label in OPTIONS.items()]
    body = "".join(f'    <string name="{name}">{escape(value)}</string>\n' for name, value in rows)
    return f'<?xml version="1.0" encoding="utf-8"?>\n<!-- GENERATED by tools/gen-face.py. -->\n<resources>\n{body}</resources>\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--palette", type=Path, default=DEFAULT_PALETTE)
    parser.add_argument("--default-flavor", choices=list(TOKENS), default="kuromurasaki")
    parser.add_argument("--fixture-source", action="store_true",
                        help="testing only: read the temperature from the Udewa fixture source")
    parser.add_argument("--default-set", choices=list(SETS), help="testing only: the shortcut set shown first")
    parser.add_argument("--default-readings", choices=list(READING_SETS), help="testing only: the readings set shown first")
    parser.add_argument("--check", action="store_true", help="compare with the committed files")
    args = parser.parse_args()

    raw = args.palette.read_bytes()
    files = {
        FACE: render(json.loads(raw), hashlib.sha256(raw).hexdigest(), args.default_flavor,
                     FIXTURE if args.fixture_source else XIAOMI_WEATHER,
                     args.default_set, args.default_readings),
        STRINGS: strings(),
    }
    for path, text in files.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                sys.exit(f"{path.relative_to(ROOT)} is out of date. Run tools/gen-face.py.")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"Wrote {path.relative_to(ROOT)}")
    if args.check:
        print("The face matches the palette and generator.")


if __name__ == "__main__":
    main()
