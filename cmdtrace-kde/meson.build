# CmdTrace KDE - Meson Build Configuration
# KDE standard build system for Kirigami/QML applications

project('cmdtrace-kde',
    version: '0.1.0',
    meson_version: '>= 0.59.0',
    default_options: [
        'warning_level=2',
    ]
)

# KDE and Qt dependencies
kirigami_dep = dependency('KF5Kirigami2', version: '>= 5.100.0')
qt5_dep = dependency('Qt5', modules: ['Core', 'Quick', 'Qml', 'DBus'])
knotifications_dep = dependency('KF5Notifications', version: '>= 5.100.0')

# Python interpreter
python = find_program('python3', required: true)

# Install Python D-Bus service
install_subdir('src/service',
    install_dir: get_option('datadir') / 'cmdtrace-kde' / 'service'
)

# Install QML files
install_subdir('src/qml',
    install_dir: get_option('datadir') / 'cmdtrace-kde' / 'qml'
)

# Install data files
install_data('data/org.cmdtrace.desktop',
    install_dir: get_option('datadir') / 'applications'
)

install_data('data/org.cmdtrace.Service.xml',
    install_dir: get_option('datadir') / 'dbus-1' / 'interfaces'
)

# Install main entry point
install_data('src/main.py',
    install_dir: get_option('bindir'),
    rename: 'cmdtrace-kde'
)

# Summary
summary({
    'prefix': get_option('prefix'),
    'bindir': get_option('bindir'),
    'datadir': get_option('datadir'),
}, section: 'Install paths')
