#!/usr/bin/env python3
"""
Task 3: Mininet cloud-services emulation.
Topology: H1 -- S1 -- S2 -- S3 -- H2, with a NAT node attached to S1.
H1 and H2 use the 10.0.0.0/8 emulated network. NAT provides outbound access.
Run: sudo python3 task3_mininet.py
"""
from os import environ, path
from mininet.net import Mininet
from mininet.topo import Topo
from mininet.node import OVSBridge
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.term import makeTerm


class CloudTopo(Topo):
    def build(self):
        s1 = self.addSwitch("s1")
        s2 = self.addSwitch("s2")
        s3 = self.addSwitch("s3")

        h1 = self.addHost("h1", ip="10.0.0.1/8",
                          defaultRoute="via 10.0.0.254",
                          privateDirs=["/run/systemd/resolve"])
        h2 = self.addHost("h2", ip="10.0.0.2/8",
                          defaultRoute="via 10.0.0.254",
                          privateDirs=["/run/systemd/resolve"])

        self.addLink(h1, s1)
        self.addLink(s1, s2)
        self.addLink(s2, s3)
        self.addLink(s3, h2)


def run():
    topo = CloudTopo()
    net = Mininet(topo=topo, switch=OVSBridge, controller=None,
                  autoSetMacs=True)
    # Mininet's NAT node connects to the first switch and configures
    # forwarding/NAT on the host system for outbound connectivity.
    # configDefault() is required because Mininet(topo=...) already built hosts.
    net.addNAT(name="nat0", ip="10.0.0.254/8").configDefault()
    try:
        info("*** Starting cloud-services emulation\n")
        net.start()
        # Use public DNS inside each host's private mount namespace when the
        # host's /etc/resolv.conf points to systemd-resolved's 127.0.0.53 stub.
        resolv_target = path.realpath("/etc/resolv.conf")
        if resolv_target.startswith("/run/systemd/resolve/"):
            for host_name in ("h1", "h2"):
                net.get(host_name).cmd(
                    'printf "nameserver 8.8.8.8\\nnameserver 1.1.1.1\\n" > %s'
                    % resolv_target
                )
        info("*** Hosts and switch connections\n")
        info(net)
        info("\n*** Testing H1-to-H2 connectivity\n")
        net.ping([net.get("h1"), net.get("h2")])
        if environ.get("DISPLAY"):
            info("*** Opening H1 and H2 terminals\n")
            makeTerm(net.get("h1"), title="H1 - Cloud Website Client")
            makeTerm(net.get("h2"), title="H2 - Secondary Host")
        info("*** Useful CLI commands:\n")
        info("    h1 ip addr\n")
        info("    h1 ip route\n")
        info("    h1 ping -c 3 10.0.0.2\n")
        info("    h1 curl -I https://task3-cloud-website.onrender.com/\n")
        CLI(net)
    finally:
        info("*** Stopping network\\n")
        net.stop()


if __name__ == "__main__":
    setLogLevel("info")
    run()
