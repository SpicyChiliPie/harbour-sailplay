import contextlib
import io
import os
import tempfile
import unittest
from unittest.mock import Mock, patch

from carplay_proto import screenstream, videodebug


class VideoOverrideTests(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'video-debug.ini')
            if text is not None:
                with open(path, 'w') as output:
                    output.write(text)
            return videodebug.load(path, log=lambda line: None)

    def test_no_file_changes_nothing(self):
        self.assertEqual(self.load(None), {})
        self.assertEqual(self.load('not an ini file'), {})

    def test_valid_values_are_read(self):
        self.assertEqual(self.load('[Video]\nencoder=x264\nthreads=1\nbitrate=1500000\n'
                                   'fps=30\nlatencyMs=300\nprofile=legacy\n'),
                         {'encoder': 'x264', 'threads': 1, 'bitrate': 1500000,
                          'fps': 30, 'latencyMs': 300, 'profile': 'legacy'})

    def test_unsafe_or_out_of_range_values_are_dropped(self):
        self.assertEqual(self.load('[Video]\nencoder=x264; reboot\nbitrate=$(id)\nthreads=99\nfps=30\n'),
                         {'fps': 30})


class SendStatisticsTests(unittest.TestCase):
    def test_rate_size_and_slowest_send_are_reported_every_five_seconds(self):
        stream = screenstream.ScreenStream(Mock(), 'peer', 'wlan0', bytes(32), {'uuid': 'd'}, Mock(), 1)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            stream._record_stats(1000, 10.0, 10.001)
            self.assertEqual(output.getvalue(), '')
            stream._record_stats(4000, 14.8, 15.0)
        self.assertEqual(output.getvalue(),
                         'Screen send stats fps=0.4 kbps=8 maxFrameBytes=4000 maxSendMs=200.0\n')
        self.assertIsNone(stream.stats_since)


if __name__ == '__main__':
    unittest.main()
