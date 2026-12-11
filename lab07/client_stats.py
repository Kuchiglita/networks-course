import socket
import time

HOST = "127.0.0.1"
PORT = 8080
BUFFER_SIZE = 4096
TIMEOUT = 1.0
PING_COUNT = 10


def main():
    rtts = []

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(TIMEOUT)

        for seq in range(1, PING_COUNT + 1):
            message = f"Ping {seq} {time.time()}".encode()

            start = time.perf_counter()
            sock.sendto(message, (HOST, PORT))

            try:
                data, addr = sock.recvfrom(BUFFER_SIZE)
                rtt = time.perf_counter() - start
                rtts.append(rtt)

                print(f"{data.decode()} | RTT: {rtt:.6f} s")

            except socket.timeout:
                print("Request timed out")

    received = len(rtts)
    lost = PING_COUNT - received
    loss_rate = lost / PING_COUNT * 100

    print(f"\n--- {HOST} ping statistics ---")
    print(
        f"{PING_COUNT} packets transmitted, "
        f"{received} received, "
        f"{loss_rate:.1f}% packet loss"
    )

    if rtts:
        min_rtt = min(rtts)
        avg_rtt = sum(rtts) / received
        max_rtt = max(rtts)

        print(
            f"RTT min/avg/max = "
            f"{min_rtt:.6f}/{avg_rtt:.6f}/{max_rtt:.6f} s"
        )


if __name__ == "__main__":
    main()