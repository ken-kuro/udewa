"""The readings the face can show on lines 3 and 4: one table shared by the face and the design board.

READINGS is key: (word, source, sample, present, opens).
  word     how the reading is written, as word(value).
  source   one of:
             an expression in square brackets, a value the Watch Face Format has built in;
             SLOT, Xiaomi Weather's temperature, which gen-face.py unpacks from its packed text;
             a data source of an app, as package/service, whose short text is shown as received.
  sample   what the design board shows.
  present  an expression that is true when the reading has a value, or None when it always
           has one. Without a value the face writes null.
  opens    the app a tap opens, as a package or package/activity, or None.

READING_SETS is key: (name, lines). A set has one or two lines and a line has one or two
readings. The first set is the default. Two rules, which gen-face.py enforces:
  a line holds at most one reading that comes from an app (SLOT or package/service);
  a line must fit 21 characters at its longest, so count the widest values.
A tap on a line opens what its first reading with an app opens.
"""

SLOT = 'slot'
_SOURCES = 'com.xiaomi.wear.fitness.whs_service/com.xiaomi.wear.fitness.whs_service.complication.'
_FITNESS = 'com.xiaomi.wear.fitness/com.xiaomi.wear.fitness.'
WEATHER = 'com.xiaomi.wearweather'
RINGS = _FITNESS + 'sport.component.vitality.SportVitalityActivity'
HEART = _FITNESS + 'health.heartrate.view.HeartRateMainActivity'

READINGS = {
    'temp': ('temp', SLOT, '29', None, WEATHER),
    'batt': ('batt', '[BATTERY_PERCENT]', '86', None, None),
    'steps': ('steps', '[STEP_COUNT]', '6204', None, RINGS),
    # Off the wrist the watch has no heart rate.
    'bpm': ('bpm', '[HEART_RATE]', '72', '[HEART_RATE] > 0', HEART),
    'kcal': ('kcal', _SOURCES + 'CaloriesComplicationService', '412', None, RINGS),
    'stand': ('stand', _SOURCES + 'StandComplicationService', '6', None, RINGS),
}
READING_SETS = {
    'essentials': ('Essentials', (('temp', 'batt'),)),
    'day': ('Day', (('temp', 'batt'), ('steps', 'bpm'))),
    'workout': ('Workout', (('bpm', 'kcal'), ('steps', 'batt'))),
    'desk': ('Desk', (('stand', 'batt'), ('steps',))),
    'battery': ('Battery', (('batt',),)),
}
