import struct
import socket
import random
import time
import argparse

from lab08.checksum import compute_checksum
from lab10.icmp_echo import construct_header, parse_icmp_packet


def parse_time_exceeded(data: bytes):
    if len(data) < 20:
        raise ValueError("Incomplete embedded IPv4 header")

    version = data[0] >> 4
    ip_header_len = (data[0] & 0x0F) * 4

    if version != 4 or ip_header_len < 20:
        raise ValueError("Invalid embedded IPv4 header")

    if data[9] != socket.IPPROTO_ICMP:
        raise ValueError("Embedded packet is not ICMP")

    destination = socket.inet_ntoa(data[16:20])
    icmp_packet = data[ip_header_len:]

    if len(icmp_packet) < 8:
        raise ValueError("Incomplete embedded ICMP header")

    icmp_type, code, checksum, identifier, sequence = struct.unpack(
        "!BBHHH", icmp_packet[:8]
    )

    if icmp_type != 8 or code != 0:
        raise ValueError("Embedded packet is not an echo request")

    return identifier, sequence, destination


def echo(sock: socket.socket, destination: str, identifier: int, sequence: int, ttl: int):
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_TTL, ttl)

    sent_at = time.monotonic()
    data = struct.pack("!d", sent_at)

    header = construct_header(8, 0, 0, identifier, sequence)
    checksum = compute_checksum(header + data)
    header = construct_header(8, 0, checksum, identifier, sequence)
    packet = header + data

    sock.settimeout(1.0)
    sock.sendto(packet, (destination, 0))

    deadline = sent_at + 1.0

    while True:
        remaining = deadline - time.monotonic()

        if remaining <= 0:
            return None

        sock.settimeout(remaining)

        try:
            packet, address = sock.recvfrom(65535)
        except socket.timeout:
            return None

        received_at = time.monotonic()

        try:
            icmp_type, code, reply_id, reply_seq, reply_ttl, reply_data = (
                parse_icmp_packet(packet)
            )

            if icmp_type == 0 and code == 0:
                if address[0] != destination or reply_data != data:
                    continue

            elif icmp_type == 11 and code == 0:
                reply_id, reply_seq, original_destination = (
                    parse_time_exceeded(reply_data)
                )

                if original_destination != destination:
                    continue

            else:
                continue

        except ValueError:
            continue

        if reply_id != identifier or reply_seq != sequence:
            continue

        rtt = (received_at - sent_at) * 1000

        return address[0], rtt, icmp_type


def resolve_hostname(ip: str) -> str:
    try:
        return socket.gethostbyaddr(ip)[0]
    except OSError:
        return ip


def traceroute(destination: str, count: int, max_hops: int):
    destination_ip = socket.gethostbyname(destination)
    identifier = random.randint(1, 65535)
    sequence = 0

    print(f"Tracing route to {destination} ({destination_ip})")
    print(f"Maximum number of hops: {max_hops}\n")

    hostnames: dict[str, str] = {}

    with socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP) as sock:
        for ttl in range(1, max_hops + 1):
            results = []
            reached = False

            for _ in range(count):
                result = echo(sock, destination_ip, identifier, sequence, ttl)
                sequence += 1

                if result is None:
                    results.append("*")
                    continue

                ip, rtt, icmp_type = result

                if ip not in hostnames:
                    hostnames[ip] = resolve_hostname(ip)

                hostname = hostnames[ip]

                if hostname == ip:
                    results.append(f"{ip}: {rtt:.3f} ms")
                else:
                    results.append(f"{hostname} ({ip}): {rtt:.3f} ms")

                if icmp_type == 0:
                    reached = True

            print(f"{ttl:2}  " + "  |  ".join(results))

            if reached:
                print("\nTrace complete")
                return

    print("\nDestination was not reached")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("destination")
    parser.add_argument("-c", "--count", type=int, default=3)
    parser.add_argument("-m", "--max-hops", type=int, default=30)
    args = parser.parse_args()

    if args.count <= 0:
        parser.error("Count must be positive")

    if not 1 <= args.max_hops <= 255:
        parser.error("Max hops must be between 1 and 255")

    if args.count * args.max_hops > 65536:
        parser.error("Too many packets")

    traceroute(args.destination, args.count, args.max_hops)


if __name__ == "__main__":
    main()