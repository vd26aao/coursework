#!/usr/bin/env python3
"""
Task 2 - University of Hertfordshire ring topology
Student ID: 25116447

Topology:
  Lecture Room A: H1 -- S_A
  Lecture Room B: H2 -- S_B
  Lecture Room C: H3 -- S_C
  Lecture Room D: H4 -- S_D
  Lecture Room E: H5 -- S_E
  Lecture Room F: H6 -- S_F
  Server Room:    Server1, Server2 -- S_SERVER

Switch ring:
  S_A - S_B - S_C - S_D - S_SERVER - S_E - S_F - S_A

ONOS OpenFlow controller defaults to 127.0.0.1:6653.
Override controller address with: ONOS_IP=192.168.x.x sudo -E python3 task2_ring_25116447.py
"""

import os
from mininet.net import Mininet
from mininet.node import RemoteController, OVSKernelSwitch
from mininet.link import TCLink
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.clean import Cleanup

STUDENT_ID = "25116447"
CONTROLLER_IP = os.environ.get("ONOS_IP", "127.0.0.1")
CONTROLLER_PORT = 6653
TCP_PORT = 1129
TCP_CLIENT = "H2"
TCP_SERVER = "Server2"

def build_network():
    net = Mininet(
        controller=None,
        switch=OVSKernelSwitch,
        link=TCLink,
        autoSetMacs=False,
        build=False
    )

    info("*** Adding ONOS remote controller\n")
    net.addController(
        "onos",
        controller=RemoteController,
        ip=CONTROLLER_IP,
        port=CONTROLLER_PORT
    )

    info("*** Adding one OpenFlow switch per lecture room and server room\n")
    switch_specs = [
        ("S_A", "0000000000000001"),
        ("S_B", "0000000000000002"),
        ("S_C", "0000000000000003"),
        ("S_D", "0000000000000004"),
        ("S_SERVER", "0000000000000005"),
        ("S_E", "0000000000000006"),
        ("S_F", "0000000000000007"),
    ]
    switches = {}
    for name, dpid in switch_specs:
        switches[name] = net.addSwitch(
            name, dpid=dpid, protocols="OpenFlow13", failMode="secure"
        )

    info("*** Adding six lecture-room hosts and two servers\n")
    host_specs = [
        ("H1", "172.16.0.1/16", "00:00:00:00:00:01", "S_A"),
        ("H2", "172.16.0.2/16", "00:00:00:00:00:02", "S_B"),
        ("H3", "172.16.0.3/16", "00:00:00:00:00:03", "S_C"),
        ("H4", "172.16.0.4/16", "00:00:00:00:00:04", "S_D"),
        ("H5", "172.16.0.5/16", "00:00:00:00:00:05", "S_E"),
        ("H6", "172.16.0.6/16", "00:00:00:00:00:06", "S_F"),
        ("Server1", "172.16.0.7/16", "00:00:00:00:00:07", "S_SERVER"),
        ("Server2", "172.16.0.8/16", "00:00:00:00:00:08", "S_SERVER"),
    ]
    hosts = {}
    for name, ip, mac, _ in host_specs:
        hosts[name] = net.addHost(name, ip=ip, mac=mac)

    info("*** Connecting each host to its room switch\n")
    for name, _ip, _mac, switch_name in host_specs:
        net.addLink(hosts[name], switches[switch_name], cls=TCLink, bw=100, delay="1ms")

    info("*** Building the seven-switch physical ring\n")
    ring_links = [
        ("S_A", "S_B"),
        ("S_B", "S_C"),
        ("S_C", "S_D"),
        ("S_D", "S_SERVER"),
        ("S_SERVER", "S_E"),
        ("S_E", "S_F"),
        ("S_F", "S_A"),
    ]
    for left, right in ring_links:
        net.addLink(switches[left], switches[right], cls=TCLink, bw=100, delay="2ms")

    info("*** Building and starting the network\n")
    net.build()
    net.start()

    info("*** Network started. Hosts and switches:\n")
    for name, ip, mac, switch_name in host_specs:
        info(f"    {name}: {ip}, MAC {mac}, attached to {switch_name}\n")

    info("*** Assigned TCP test: H2 -> Server2, TCP port 1129, 120 seconds\n")
    info("*** In the Mininet CLI, start server:\n")
    info("    Server2 iperf3 -s -p 1129 > /tmp/task2_iperf_server.log 2>&1 &\n")
    info("*** Then run client:\n")
    info("    H2 iperf3 -c 172.16.0.8 -p 1129 -t 120 -i 1\n")
    info("*** After the test, inspect server log:\n")
    info("    Server2 cat /tmp/task2_iperf_server.log\n")
    info("*** ONOS GUI: open http://127.0.0.1:8181/onos/ui (if ONOS runs locally)\n")

    CLI(net)
    info("*** Stopping network\n")
    net.stop()

if __name__ == "__main__":
    setLogLevel("info")
    build_network()
