import socket
import time
import random

HOST = "0.0.0.0"
PORT = 8080
BUFFER_SIZE = 4096
LOSS_RATE = 0.2
CLIENT_TIMEOUT = 5.0
CHECK_INTERVAL = 0.2


def main():
    clients = {}

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind((HOST, PORT))
        sock.settimeout(CHECK_INTERVAL)

        print(f"Heartbeat server listening on {HOST}:{PORT}")

        while True:
            try:
                data, addr = sock.recvfrom(BUFFER_SIZE)
            except socket.timeout:
                pass
            else:
                if random.random() >= LOSS_RATE:
                    seq, timestamp = data.decode().split()
                    seq = int(seq)
                    timestamp = float(timestamp)

                    delay = time.time() - timestamp

                    if addr not in clients:
                        print(f"Client {addr} connected")

                    last_seq, _ = clients.get(addr, (0, 0))
                    lost = seq - (last_seq + 1)

                    if lost > 0:
                        print(f"Client {addr}: lost {lost} packets")

                    print(
                        f"Client {addr}: Heartbeat {seq}, "
                        f"delay: {delay:.6f} s"
                    )

                    clients[addr] = (seq, time.monotonic())

            now = time.monotonic()

            for addr, (_, last_seen) in list(clients.items()):
                if now - last_seen >= CLIENT_TIMEOUT:
                    print(f"Client {addr} disconnected")
                    del clients[addr]


if __name__ == "__main__":
    main()