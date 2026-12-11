import socket
import time

HOST = "127.0.0.1"
PORT = 8080
BUFFER_SIZE = 4096
TIMEOUT = 1.0
PING_COUNT = 10


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(TIMEOUT)

        for seq in range(1, PING_COUNT + 1):
            message = f"Ping {seq} {time.time()}".encode()

            start = time.perf_counter()
            sock.sendto(message, (HOST, PORT))

            try:
                data, addr = sock.recvfrom(BUFFER_SIZE)
                rtt = time.perf_counter() - start

                print(f"{data.decode()} | RTT: {rtt:.6f} s")

            except socket.timeout:
                print("Request timed out")


if __name__ == "__main__":
    main()