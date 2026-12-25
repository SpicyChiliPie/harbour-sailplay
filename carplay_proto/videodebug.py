"""Optional video overrides for diagnosing a receiver; read at each connection.

~/.config/sailplay/video-debug.ini, for example:

    [Video]
    encoder=x264
    threads=1
    bitrate=1500000
    fps=30
    latencyMs=300
    profile=legacy
"""
import configparser

PATH = '/home/defaultuser/.config/sailplay/video-debug.ini'


def _number(low, high):
    def parse(text):
        value = int(text)
        if not low <= value <= high:
            raise ValueError('out of range')
        return value
    return parse


def _choice(*values):
    def parse(text):
        if text not in values:
            raise ValueError('unknown value')
        return text
    return parse


# Values reach a root-launched command line, so only these forms are accepted.
KEYS = {
    'encoder': _choice('x264', 'droidmedia', 'auto'),
    'threads': _number(1, 4),
    'bitrate': _number(250000, 12000000),
    'fps': _number(10, 60),
    'latencyMs': _number(0, 1000),
    'profile': _choice('ios', 'legacy'),
}


def load(path=PATH, log=print):
    config = configparser.ConfigParser()
    try:
        config.read(path)
        section = dict(config.items('Video')) if config.has_section('Video') else {}
    except (OSError, UnicodeError, configparser.Error) as error:
        log('Video overrides ignored: {}'.format(type(error).__name__))
        return {}
    overrides = {}
    for key, parse in KEYS.items():
        text = section.get(key.lower())
        if text is None:
            continue
        try:
            overrides[key] = parse(text)
        except ValueError:
            log('Video override ignored key={}'.format(key))
    if overrides:
        log('Video overrides active: {}'.format(overrides))
    return overrides
