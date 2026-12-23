"""The readings the face can show on lines 3 and 4: one table shared by the face and the design board.

READINGS is key: (word, source, sample, present). The word is how the reading is written, as word(value).
A source is one of:
  an expression in square brackets, a value the Watch Face Format has built in;
  SLOT, the face's one wired-in data source (Xiaomi Weather's temperature; see gen-face.py).
The sample is what the design board shows. present is an expression that is true when the
reading has a value, or None when it always has one; without a value the face writes null.

READING_SETS is key: (name, lines). A set has one or two lines and a line has one or two
readings. At most one line of a set may hold a SLOT reading. The first set is the default.
"""

SLOT = 'slot'
READINGS = {
    'temp': ('temp', SLOT, '29', None),
    'batt': ('batt', '[BATTERY_PERCENT]', '86', None),
    'steps': ('steps', '[STEP_COUNT]', '6204', None),
    # Off the wrist the watch has no heart rate.
    'bpm': ('bpm', '[HEART_RATE]', '72', '[HEART_RATE] > 0'),
}
READING_SETS = {
    'essentials': ('Essentials', (('temp', 'batt'),)),
    'day': ('Day', (('temp', 'batt'), ('steps', 'bpm'))),
    'activity': ('Activity', (('steps', 'bpm'), ('batt',))),
    'battery': ('Battery', (('batt',),)),
}
