import psutil
import socket
import ipaddress

def get_ip_and_mask():
    inet_configs = psutil.net_if_addrs()
    inet_stats = psutil.net_if_stats()

    for adapter_name, adapter in inet_configs.items():
        if not inet_stats[adapter_name].isup:
            continue
        for snicaddr in adapter:
            if snicaddr.family != socket.AF_INET:
                continue
            ipv4 = ipaddress.IPv4Address(snicaddr.address)
            if ipv4.is_loopback or ipv4.is_link_local:
                continue
            print(adapter_name)
            print(ipv4)
            print(snicaddr.netmask)
            print()

if __name__ == "__main__":
    get_ip_and_mask()