import ipaddress
import argparse
import socket


def free_ports(lower_bound: int, upper_bound: int, ipv4: ipaddress.IPv4Address) -> list[int]:
    if not 1 <= lower_bound <= upper_bound <= 65535:
        raise ValueError("Invalid port range")

    result = []

    for port in range(lower_bound, upper_bound + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind((str(ipv4), port))
            except OSError:
                continue

            result.append(port)

    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ipv4", type=ipaddress.IPv4Address)
    parser.add_argument("lower_bound", type=int)
    parser.add_argument("upper_bound", type=int)
    args = parser.parse_args()

    for port in free_ports(args.lower_bound, args.upper_bound, args.ipv4):
        print(port)


if __name__ == "__main__":
    main()