#!/usr/bin/env python3
"""Generate the Udewa watch face from Ma no Iro's palette.json.

Every colour in the output comes from the palette, with one documented
exception: the ambient ground is pure black (see AMBIENT_GROUND).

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

from udewa_apps import ANGLES, APPS, BUBBLE, DEFAULTS, RING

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
    return escape(expression, {"'": "&apos;"})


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


# The longest text from another source that still fits beside the battery.
OTHER_MAX = 5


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
BATTERY = [run("subtle", "%s", '" "')] + call("batt", "number", "%s", "[BATTERY_PERCENT]")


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


def weather_slot(source):
    """temp(n) batt(n). The battery is drawn inside the slot so it follows the reading's width.
    Xiaomi Weather is the default source and its packed text is parsed. The source can be changed
    in the editor; any other short text is shown as received.
    The slot starts at the date line, so tapping either line opens the weather app."""
    y, w = ROWS["date"], SIZE - X - 48
    sw, sh = slot_size(w, LINE * 2)
    reading = line(0, LINE, w, call("temp", "number", "%s%s", SIGN, digits()) + BATTERY)
    missing = line(0, LINE, w, call("temp", *NULL) + BATTERY)
    # Another source: its short text as received, when it is short enough for the line.
    other = line(0, LINE, w, call("temp", "number", "%s", T) + BATTERY)
    received = condition(f"textLength({T}) > 0 && textLength({T}) <= {OTHER_MAX}", other, missing)
    return f"""{line(X, ROWS['status'], w, call("temp", *NULL) + BATTERY)}<ComplicationSlot slotId="0" displayName="slot_weather" x="{X}" y="{y}" width="{sw}" height="{sh}"
    supportedTypes="SHORT_TEXT EMPTY" isCustomizable="TRUE">
    <DefaultProviderPolicy defaultSystemProvider="EMPTY" defaultSystemProviderType="EMPTY"
        primaryProvider="{source}" primaryProviderType="SHORT_TEXT" />
    <BoundingBox x="0" y="0" width="{sw}" height="{sh}" />
    <Complication type="SHORT_TEXT">
        <Group name="reading" x="0" y="0" width="{sw}" height="{sh}">
{cover(LINE, w, LINE)}{condition(VALID, reading, received)}        </Group>
    </Complication>
</ComplicationSlot>
"""


def event_lines(name, when, ambient):
    """next("title") on one to three lines, then at("time") on the line after."""
    def block(lines):
        at = line(0, LINE * lines, WIDTH, quoted("at", when), ambient=ambient)
        return line(0, 0, WIDTH, quoted("next", name), lines, ambient=ambient) + condition(f"textLength({when}) > 0", at, "")

    # Monospaced, so the lines a title needs follow from its length. Wrapping at words can
    # need one line more than this allows; the title then ends in an ellipsis.
    room = COLUMNS - len('next("")')
    return condition(f"textLength({name}) <= {room}", block(1),
                     condition(f"textLength({name}) <= {room + COLUMNS - 2}", block(2), block(3)))


def event_slot():
    """The next event. With no event, next(null) shows through from underneath."""
    y, h = ROWS["event"], LINE * 4
    sw, sh = slot_size(WIDTH, h)

    def body(name, when):
        shown = event_lines(name, when, True)
        hidden_in_ambient = event_lines(name, when, False)
        return f"""<Group name="event" x="0" y="0" width="{sw}" height="{sh}">
{cover(0, WIDTH, h)}{boolean("ambientEvent", shown, hidden_in_ambient)}</Group>
"""

    empty = boolean("ambientEvent",
                    line(X, y, WIDTH, call("next", *NULL)),
                    line(X, y, WIDTH, call("next", *NULL), ambient=False))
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


def by_count(position, axis):
    """Where a disc sits for each number of shortcuts. A disc that is not shown sits off the screen."""
    d = BUBBLE
    expression = str(SIZE + d)
    for count, angles in ANGLES.items():
        if position <= count:
            at = round(on_ring(angles[position - 1])[axis] - d / 2)
            expression = f"[CONFIGURATION.count] == {count} ? {at} : ({expression})"
    return expression


def shortcut(position):
    """One disc. The wearer picks its app; the face draws that app's icon and opens it.

    Each list appears once and the disc moves with the count. Repeating the lists inside the
    count's options left the watch drawing the old layout after the count changed."""
    d, inset = BUBBLE, (BUBBLE - ICON) // 2
    cx, cy = on_ring(ANGLES[5][position - 1])
    apps = ""
    for key, (_, target, _) in APPS.items():
        apps += f"""<ListOption id="{key}">
    <PartDraw x="0" y="0" width="{d}" height="{d}">
        <Launch target="{target}" />
        <Ellipse x="0" y="0" width="{d}" height="{d}"><Fill color="{color('overlay')}" /></Ellipse>
    </PartDraw>
    <PartImage x="{inset}" y="{inset}" width="{ICON}" height="{ICON}" tintColor="{color('text')}">
        <Image resource="ic_{key}" />
    </PartImage>
</ListOption>
"""
    return f"""<Group name="shortcut{position}" x="{round(cx - d / 2)}" y="{round(cy - d / 2)}" width="{d}" height="{d}">
    <Transform target="x" value="{attr(by_count(position, 0))}" />
    <Transform target="y" value="{attr(by_count(position, 1))}" />
<ListConfiguration id="shortcut{position}">
{apps}</ListConfiguration>
</Group>
"""


def shortcuts():
    """The rail, whose length follows the number of shortcuts, and the discs. Absent in ambient mode."""
    alpha, variant = hide_in(True)
    rails = ""
    for count, angles in ANGLES.items():
        rails += f"""<ListOption id="{count}">
<PartDraw x="0" y="0" width="{SIZE}" height="{SIZE}">
    <Arc centerX="{SIZE / 2}" centerY="{SIZE / 2}" width="{RING * 2}" height="{RING * 2}" startAngle="{angles[-1] - 12}" endAngle="{angles[0] + 12}" direction="CLOCKWISE">
        <Stroke color="{color('overlay')}" thickness="2" />
    </Arc>
</PartDraw>
</ListOption>
"""
    discs = "".join(shortcut(position) for position in range(1, 6))
    return f"""<Group name="shortcuts" x="0" y="0" width="{SIZE}" height="{SIZE}" {alpha}>{variant}
<ListConfiguration id="count">
{rails}</ListConfiguration>
{discs}</Group>
"""


# --- Files -------------------------------------------------------------------

def configurations(palette, default_flavor, defaults, count):
    slug = palette["slug"]
    flavors = "".join(
        f'\n            <ColorOption id="{slug}-{name}" displayName="flavor_{name}" colors="{flavor_colors(palette["flavors"][name], name)}" />'
        for name in TOKENS)
    counts = "".join(f'\n            <ListOption id="{n}" displayName="count_{n}" />' for n in ANGLES)
    apps = "".join(f'\n            <ListOption id="{key}" displayName="app_{key}" icon="ic_{key}" />' for key in APPS)
    positions = "".join(
        f'\n        <ListConfiguration id="shortcut{i + 1}" displayName="shortcut_{i + 1}" defaultValue="{key}">{apps}\n        </ListConfiguration>'
        for i, key in enumerate(defaults))
    toggles = "".join(f'\n        <BooleanConfiguration id="{key}" displayName="option_{key}" defaultValue="TRUE" />' for key in OPTIONS)
    return f"""<UserConfigurations>
        <ColorConfiguration id="flavor" displayName="flavor_label" defaultValue="{slug}-{default_flavor}">{flavors}
        </ColorConfiguration>
        <ListConfiguration id="count" displayName="count_label" defaultValue="{count}">{counts}
        </ListConfiguration>{positions}{toggles}
    </UserConfigurations>"""


def render(palette, palette_sha, default_flavor, source=XIAOMI_WEATHER, defaults=DEFAULTS, count=len(DEFAULTS)):
    numbers = "".join(number(n, y) for n, y in ((1, 82), (2, ROWS["date"]), (3, ROWS["status"])))
    date = line(X, ROWS["date"], WIDTH, call("date", "string", '"%s %s %s"', "[DAY_OF_WEEK_S]", "[DAY]", "[MONTH_S]"))
    # Line 4's number belongs to the event, which can be hidden in ambient mode.
    four = boolean("ambientEvent", number(4, ROWS["event"]), number(4, ROWS["event"], ambient=False))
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
    {configurations(palette, default_flavor, defaults, count)}
    <Scene backgroundColor="{argb(AMBIENT_GROUND)}">
<!-- Ground, and the band behind the current line. -->
{rect(0, 0, SIZE, SIZE, color('ground'))}{rect(0, 58, SIZE, 78, color('line'))}<!-- Line numbers. -->
{boolean("lineNumbers", numbers + four)}<!-- Line 1: the time, and the seed as its cursor. -->
{clock(True)}{clock(False)}{cursor()}<!-- Line 2: the date. -->
{date}<!-- Line 3: temperature and battery. -->
{weather_slot(source)}<!-- Line 4: the next event. -->
{event_slot()}<!-- Shortcuts. -->
{shortcuts()}    </Scene>
</WatchFace>
"""


def strings():
    rows = [("app_name", "Udewa"), ("flavor_label", "Flavor"),
            ("flavor_kuromurasaki", "Kuromurasaki"), ("flavor_byakuroku", "Byakuroku"),
            ("slot_weather", "Weather"), ("slot_event", "Event"), ("count_label", "Shortcuts")]
    rows += [(f"count_{n}", str(n)) for n in ANGLES]
    rows += [(f"shortcut_{i + 1}", f"Shortcut {i + 1}") for i in range(len(DEFAULTS))]
    rows += [(f"app_{key}", name) for key, (name, _, _) in APPS.items()]
    rows += [(f"option_{key}", label) for key, label in OPTIONS.items()]
    body = "".join(f'    <string name="{name}">{escape(value)}</string>\n' for name, value in rows)
    return f'<?xml version="1.0" encoding="utf-8"?>\n<!-- GENERATED by tools/gen-face.py. -->\n<resources>\n{body}</resources>\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--palette", type=Path, default=DEFAULT_PALETTE)
    parser.add_argument("--default-flavor", choices=list(TOKENS), default="kuromurasaki")
    parser.add_argument("--fixture-source", action="store_true",
                        help="testing only: read the temperature from the Udewa fixture source")
    parser.add_argument("--default-shortcuts", default=",".join(DEFAULTS),
                        help="testing only: five app keys, comma separated")
    parser.add_argument("--default-count", type=int, choices=list(ANGLES), default=len(DEFAULTS),
                        help="testing only: number of shortcuts")
    parser.add_argument("--check", action="store_true", help="compare with the committed files")
    args = parser.parse_args()

    raw = args.palette.read_bytes()
    files = {
        FACE: render(json.loads(raw), hashlib.sha256(raw).hexdigest(), args.default_flavor,
                     FIXTURE if args.fixture_source else XIAOMI_WEATHER,
                     args.default_shortcuts.split(","), args.default_count),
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
