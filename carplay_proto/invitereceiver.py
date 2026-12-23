"""Reach a receiver that waits to discover the phone before it serves CarPlay.

The AAWireless Nano speaks mDNS to a phone that announces _carplay-ctrl._tcp,
invites it, and advertises its AirPlay port. ConnMan leaves IPv6 disabled on the
receiver's network, so it is enabled for the length of the handover.
"""
import socket
import time

from .airplaydiscovery import discover, interface_address
from .carplayctrl import CarPlayCtrlAdvertiser


def needs_invite(session):
    head_unit = session.get('head_unit') or {}
    return head_unit.get('manufacturer') == 'AAWireless' and not session.get('addresses')


def link_local(interface, table='/proc/net/if_inet6'):
    with open(table) as source:
        for line in source:
            fields = line.split()
            if fields[5] == interface and fields[0].startswith('fe80'):
                return socket.inet_ntop(socket.AF_INET6, bytes.fromhex(fields[0]))
    return None


class InviteReceiver:
    def __init__(self, interface, bluetooth_address, log=print,
                 proc='/proc/sys/net/ipv6/conf', table='/proc/net/if_inet6'):
        self.interface, self.bluetooth_address, self.log = interface, bluetooth_address, log
        self.setting = '{}/{}/disable_ipv6'.format(proc, interface)
        self.table = table
        self.previous = None
        self.advertiser = None

    def _enable_ipv6(self):
        try:
            with open(self.setting) as source:
                previous = source.read().strip()
            if previous != '0':
                with open(self.setting, 'w') as output:
                    output.write('0')
                self.previous = previous
            for _ in range(30):
                address = link_local(self.interface, self.table)
                if address:
                    return address
                time.sleep(.1)
        except OSError as error:
            self.log('CarPlay invite IPv6 unavailable errno={}'.format(error.errno))
        return None

    def endpoints(self, timeout=10):
        """Announce the phone and return the advertised receivers, IPv6 first."""
        address6 = self._enable_ipv6()
        self.advertiser = CarPlayCtrlAdvertiser(
            self.bluetooth_address, ipv4_address=interface_address(self.interface),
            ipv6_address=address6, interface=self.interface,
            on_invite=lambda peer: self.log('CarPlay invite received peer={}'.format(peer)))
        self.advertiser.start()
        self.log('CarPlay phone announced port={} ipv6={}'.format(self.advertiser.port, address6))
        found = discover(self.interface, timeout=timeout, log=self.log, listen=True)
        return sorted(found, key=lambda endpoint: ':' not in endpoint[0])

    def close(self):
        if self.advertiser is not None:
            self.advertiser.close()
            self.advertiser = None
        if self.previous is not None:
            try:
                with open(self.setting, 'w') as output:
                    output.write(self.previous)
            except OSError as error:
                self.log('CarPlay invite IPv6 restore failed errno={}'.format(error.errno))
            self.previous = None
