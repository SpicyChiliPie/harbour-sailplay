import os
import tempfile
import unittest
from unittest.mock import patch

from carplay_proto import invitereceiver


class InviteReceiverTests(unittest.TestCase):
    def test_only_an_aawireless_receiver_without_addresses_is_invited(self):
        nano = {'head_unit': {'manufacturer': 'AAWireless'}, 'addresses': []}
        self.assertTrue(invitereceiver.needs_invite(nano))
        self.assertFalse(invitereceiver.needs_invite(dict(nano, addresses=['192.0.2.1'])))
        self.assertFalse(invitereceiver.needs_invite(dict(nano, head_unit={'manufacturer': 'Toyota'})))
        self.assertFalse(invitereceiver.needs_invite({'addresses': []}))

    def test_ipv6_is_enabled_for_the_handover_and_restored(self):
        with tempfile.TemporaryDirectory() as directory:
            os.mkdir(os.path.join(directory, 'wlan0'))
            setting = os.path.join(directory, 'wlan0', 'disable_ipv6')
            table = os.path.join(directory, 'if_inet6')
            with open(setting, 'w') as output:
                output.write('1\n')
            with open(table, 'w') as output:
                output.write('fe80000000000000525 6a8fffe0717a6 22 40 20 80 wlan0\n'.replace('525 6', '5256'))

            def read():
                with open(setting) as source:
                    return source.read().strip()

            found = [('10.42.1.1', 5000), ('fe80::1', 5000)]
            with patch.object(invitereceiver, 'CarPlayCtrlAdvertiser') as advertiser, \
                    patch.object(invitereceiver, 'discover', return_value=found), \
                    patch.object(invitereceiver, 'interface_address', return_value='10.42.1.10'):
                receiver = invitereceiver.InviteReceiver('wlan0', 'AA:BB:CC:DD:EE:FF', log=lambda line: None,
                                                         proc=directory, table=table)
                self.assertEqual(receiver.endpoints(), [('fe80::1', 5000), ('10.42.1.1', 5000)])
                self.assertEqual(read(), '0')
                self.assertEqual(advertiser.call_args.kwargs['ipv6_address'], 'fe80::5256:a8ff:fe07:17a6')
                receiver.close()
            self.assertEqual(read(), '1')
            advertiser.return_value.close.assert_called_once_with()


if __name__ == '__main__':
    unittest.main()
