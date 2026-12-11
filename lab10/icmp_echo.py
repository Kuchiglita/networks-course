import struct
import socket
import random
import time
import argparse
from lab08.checksum import compute_checksum
import math


def construct_header(icmp_type: int, icmp_code: int, checksum: int, identifier: int, sequence: int) -> bytes:
    return struct.pack("!BBHHH", icmp_type, icmp_code, checksum, identifier, sequence)


def parse_icmp_packet(packet: bytes):
    if len(packet) < 20:
        raise ValueError("Incomplete IPv4 header")

    version = packet[0] >> 4  # первые 4 бита
    ip_header_len = (packet[0] & 0x0F) * 4  # вторые 4 бита (измеряется в 32-битных словах, поэтому *4)

    if version != 4 or ip_header_len < 20:
        raise ValueError("Invalid IPv4 header")

    ttl = packet[8]
    icmp_packet = packet[ip_header_len:]

    if len(icmp_packet) < 8:
        raise ValueError("Incomplete ICMP header")

    if compute_checksum(icmp_packet) != 0:
        raise ValueError("Invalid ICMP checksum")

    icmp_type, code, checksum, identifier, sequence = struct.unpack(
        "!BBHHH", icmp_packet[:8]
    )

    data = icmp_packet[8:]

    return icmp_type, code, identifier, sequence, ttl, data


def echo(sock: socket.socket, destination: str, identifier: int, sequence: int):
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
            icmp_type, code, reply_id, reply_seq, ttl, reply_data = parse_icmp_packet(packet)
        except ValueError:
            continue

        if (
            icmp_type != 0
            or code != 0
            or reply_id != identifier
            or reply_seq != sequence
            or address[0] != destination
            or reply_data != data
        ):
            continue

        rtt = (received_at - sent_at) * 1000

        return rtt, ttl, len(reply_data)


def ping(destination: str, count: int):
    destination_ip = socket.gethostbyname(destination)
    identifier = random.randint(1, 65535)

    rtts: list[float] = []

    print(f"PING {destination} ({destination_ip})")

    with socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP) as sock:
        for i in range(count):
            started_at = time.monotonic()
            sequence = i

            result = echo(sock, destination_ip, identifier, sequence)

            if result is None:
                print(f"icmp_seq={sequence}: Request timed out")
            else:
                rtt, ttl, size = result
                rtts.append(rtt)
                print(
                    f"{size} bytes from {destination_ip}: "
                    f"icmp_seq={sequence} ttl={ttl} time={rtt:.3f} ms"
                )

            if i + 1 < count:
                time.sleep(max(0.0, 1.0 - (time.monotonic() - started_at)))

    if len(rtts) > 0:
        print(f"Rate of successfully traveled pings: {100* len(rtts)/count:.1f}%")
        print(f"Ping rtt stats: (max) {max(rtts):.3f}, (min) {min(rtts):.3f}, (mean) {sum(rtts)/count if count else 0.0:.3f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("destination")
    parser.add_argument("-c", "--count", type=int, default=4)
    args = parser.parse_args()

    if args.count <= 0:
        parser.error("Count must be positive")

    ping(args.destination, args.count)


if __name__ == "__main__":
    main()