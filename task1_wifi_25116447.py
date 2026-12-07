#!/usr/bin/env python3
""" 
7COM2008 - Wireless Mobile and Cloud Networking
Task 1: Mininet-WiFi network emulation

Student ID / SSID / WPA2 passphrase: 25116447
Allocated UDP port: 5585

Topology: AP1 -- physical Ethernet link -- AP2
          STA1 and UDP are wireless stations.

IMPORTANT:
- Run this script in a Mininet-WiFi installation as root.
- The DI524 model is recorded in the assignment table; Mininet-WiFi
  emulates the access points rather than reproducing that hardware model.
- Verify roaming in your installed Mininet-WiFi version using the commands
  listed in the comments near the end of this file.
"""

from mininet.log import setLogLevel, info
from mininet.node import Controller
from mininet.link import TCLink
from mn_wifi.net import Mininet_wifi
from mn_wifi.node import OVSKernelAP
from mn_wifi.cli import CLI
from os import environ
from time import sleep

STUDENT_ID = "25116447"
UDP_PORT = 5585


def enable_station_network(station, bssid=None):
    intf = station.wintfs[0].name
    if bssid:
        result = station.cmd(
            "wpa_cli -i %s set_network 0 bssid %s" % (intf, bssid)
        ).strip()
        if result != "OK":
            info("*** WARNING: %s could not select AP %s: %s\n"
                 % (station.name, bssid, result))
            return

    result = station.cmd(
        "wpa_cli -i %s enable_network 0" % intf
    ).strip()
    if result != "OK":
        info("*** WARNING: %s could not enable WPA network 0: %s\n"
             % (station.name, result))
        return

    result = station.cmd(
        "wpa_cli -i %s reassociate" % intf
    ).strip()
    if result != "OK":
        info("*** WARNING: %s could not request reassociation: %s\n"
             % (station.name, result))
        return

    status = ""
    for _ in range(10):
        status = station.cmd("wpa_cli -i %s status" % intf)
        if "wpa_state=COMPLETED" in status:
            info("*** %s connected with WPA2\n" % station.name)
            return
        sleep(1)

    info("*** WARNING: %s WPA status after retry:\n%s\n"
         % (station.name, status.strip()))


def topology():
    net = Mininet_wifi(
        controller=Controller,
        accessPoint=OVSKernelAP,
        autoAssociation=True
    )

    info("*** Adding controller\n")
    c0 = net.addController("c0", port=6654)

    info("*** Adding access points\n")
    ap1 = net.addAccessPoint(
        "ap1",
        cls=OVSKernelAP,
        datapath="user",
        ssid=STUDENT_ID,
        mode="g",
        channel="1",
        position="10,50,0",
        range=116,
        mac="02:00:00:00:00:01",
        encrypt="wpa2",
        passwd=STUDENT_ID,
        hostapd_flags="-dd > /tmp/task1_ap1_hostapd.log 2>&1",
        failMode="standalone"
    )

    ap2 = net.addAccessPoint(
        "ap2",
        cls=OVSKernelAP,
        datapath="user",
        ssid=STUDENT_ID,
        mode="g",
        channel="6",
        position="90,50,0",
        range=116,
        mac="02:00:00:00:00:02",
        encrypt="wpa2",
        passwd=STUDENT_ID,
        hostapd_flags="-dd > /tmp/task1_ap2_hostapd.log 2>&1",
        failMode="standalone"
    )

    info("*** Adding wireless stations\n")
    sta1 = net.addStation(
        "sta1",
        ip="192.168.10.1/24",
        mac="02:00:00:00:00:03",
        encrypt="wpa2",
        passwd=STUDENT_ID,
        wpasup_flags="-dd -f /tmp/task1_sta1_wpa.log",
        position="15,50,0"
    )

    udp = net.addStation(
        "udp",
        ip="192.168.10.2/24",
        mac="02:00:00:00:00:04",
        encrypt="wpa2",
        passwd=STUDENT_ID,
        config='ssid="%s",psk="%s",proto=WPA2,pairwise=CCMP,key_mgmt=WPA-PSK,bssid=02:00:00:00:00:02'
               % (STUDENT_ID, STUDENT_ID),
        wpasup_flags="-dd -f /tmp/task1_udp_wpa.log",
        position="90,20,0"
    )

    info("*** Configuring WiFi nodes\n")
    net.configureWifiNodes()

    info("*** Connecting stations to their initial access points\n")
    net.addLink(sta1, ap1)
    net.addLink(udp, ap2)

    # Physical Ethernet connection between the two access points.
    info("*** Connecting AP1 to AP2 with a physical link\n")
    net.addLink(ap1, ap2, cls=TCLink)

    # Draw the topology for the Mininet-WiFi GUI when a display is available.
    if environ.get("DISPLAY"):
        net.plotGraph(max_x=100, max_y=100)

    # STA1 starts near AP1, then roams toward AP2 during 10-20 seconds.
    # Must be configured before net.build() so check_if_mob() starts Tracked mobility.
    info("*** Configuring STA1 mobility (10s to 20s)\n")
    net.startMobility(time=0)
    net.mobility(sta1, "start", time=10, position="15,50,0")
    net.mobility(sta1, "stop", time=20, position="85,50,0")
    net.stopMobility(time=21)

    info("*** Building network\n")
    net.build()
    c0.start()
    ap1.start([c0])
    ap2.start([c0])

    info("*** Enabling WPA profiles\n")
    info("*** WPA debug logs:\n")
    info("    /tmp/task1_ap1_hostapd.log\n")
    info("    /tmp/task1_ap2_hostapd.log\n")
    info("    /tmp/task1_sta1_wpa.log\n")
    info("    /tmp/task1_udp_wpa.log\n")
    enable_station_network(sta1)
    enable_station_network(udp, "02:00:00:00:00:02")

    info("*** Initial positions\n")
    try:
        sta1_position = sta1.getPosition()
    except (AttributeError, KeyError):
        sta1_position = sta1.params.get("position", "15,50,0")

    try:
        udp_position = udp.getPosition()
    except (AttributeError, KeyError):
        udp_position = udp.params.get("position", "90,20,0")

    info("STA1 position: %s\n" % sta1_position)
    info("UDP position: %s\n" % udp_position)

    info("*** Network is ready. Use the Mininet-WiFi CLI.\n")
    info("*** Student ID / SSID: %s\n" % STUDENT_ID)
    info("*** Allocated UDP port: %s\n" % UDP_PORT)
    info("*** Useful CLI commands:\n")
    info("    sta1 iw dev sta1-wlan0 link\n")
    info("    sta1 ping -c 10 192.168.10.2\n")
    info("    udp ping -c 10 192.168.10.1\n")
    info("    xterm sta1 udp\n")
    info("    UDP server: iperf -s -u -p 5585\n")
    info("    STA1 client: iperf -c 192.168.10.2 -u -b 10M -t 120 -i 1 -p 5585\n")

    CLI(net)
    info("*** Stopping network\n")
    net.stop()


if __name__ == "__main__":
    setLogLevel("info")
    topology()
