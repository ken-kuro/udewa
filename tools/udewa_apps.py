"""The apps a shortcut can open: one table shared by the face, its icons and the design board.

Each entry is key: (name, launch target, line glyph on a 24 unit grid). A target is a package,
or package/activity. SETS groups the apps into the rows of shortcuts the wearer chooses between.
"""

APPS = {
    'store': ('Play Store', 'com.android.vending',
        '<path d="M7 4.5v15a1 1 0 0 0 1.5.86l12-7.5a1 1 0 0 0 0-1.720l-12-7.5A1 1 0 0 0 7 4.5z"/>'),
    'listen': ('Shazam', 'com.shazam.android',
        '<path d="M4 10v4M8 6.5v11M12 3.5v17M16 7.5v9M20 10.5v3"/>'),
    'music': ('YouTube Music', 'com.google.android.apps.youtube.music',
        '<path d="M9 18V5.5l11-2V16"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>'),
    'map': ('Maps', 'com.google.android.apps.maps',
        '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>'),
    'wallet': ('Wallet', 'com.google.android.apps.walletnfcrel',
        '<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="M3 10.5h18M7 14.5h3"/>'),
    'launcher': ('App launcher', 'com.xiaomi.wearos.sysui/com.google.android.clockwork.sysui.experiences.globallauncher.AllAppsLauncherActivity',
        '<rect x="4" y="4" width="6.500" height="6.500" rx="1.500"/><rect x="13.500" y="4" width="6.500" height="6.500" rx="1.500"/><rect x="4" y="13.500" width="6.500" height="6.500" rx="1.500"/><rect x="13.500" y="13.500" width="6.500" height="6.500" rx="1.500"/>'),
    'recorder': ('Recorder', 'com.xiaomi.recorder',
        '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.500 11a6.500 6.500 0 0 0 13 0M12 17.500V21"/>'),
    'compass': ('Compass', 'com.xiaomi.wearcompass',
        '<circle cx="12" cy="12" r="9"/><path d="M15.500 8.500l-2 5-5 2 2-5z"/>'),
    'soundcloud': ('SoundCloud', 'com.soundcloud.android',
        '<path d="M3 14v3M6 11.500V17M9 9v8M12 17V7.500a5 5 0 0 1 7 3.540A3 3 0 0 1 18.500 17H12"/>'),
    'gmail': ('Gmail', 'com.google.android.gm',
        '<rect x="3" y="5.500" width="18" height="13" rx="2.500"/><path d="M3.500 7.500l8.500 6 8.500-6"/>'),
    'keep': ('Keep', 'com.google.android.keep',
        '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.500 10.900c.6.5 1 1.200 1 2.100h5c0-.9.4-1.600 1-2.100A6 6 0 0 0 12 3z"/>'),
    'messages': ('Messages', 'com.google.android.apps.messaging',
        '<path d="M4 5.500h16v11H9l-5 4z"/>'),
    'camera': ('Camera', 'com.xiaomi.wear.camera',
        '<path d="M4 8h3l1.500-2.500h7L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/><circle cx="12" cy="13.500" r="3.500"/>'),
}
# Shortcut sets: key: (name, apps left to right). A set has two to five apps. The first set is the default.
SETS = {
    'daily': ('Daily', ('store', 'listen', 'music', 'map', 'wallet')),
    'music': ('Music', ('listen', 'music', 'soundcloud')),
    'out': ('Out', ('map', 'wallet', 'camera', 'compass')),
    'notes': ('Notes', ('gmail', 'keep', 'messages', 'recorder')),
    'minimal': ('Minimal', ('launcher', 'wallet')),
}
DEFAULTS = next(iter(SETS.values()))[1]
# Clock angles of the shortcuts for each number of apps in a set.
ANGLES = {5: (252, 216, 180, 144, 108), 4: (234, 198, 162, 126), 3: (216, 180, 144), 2: (204, 156)}
RING = 175      # radius the shortcuts sit on
BUBBLE = 70
