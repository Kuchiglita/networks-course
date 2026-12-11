import socket
import random

HOST = "0.0.0.0"
PORT = 8080
BUFFER_SIZE = 4096
LOSS_RATE = 0.2


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind((HOST, PORT))
        print(f"Server listening on {HOST}:{PORT}")

        while True:
            data, addr = sock.recvfrom(BUFFER_SIZE)

            if random.random() < LOSS_RATE:
                continue

            sock.sendto(data.upper(), addr)


if __name__ == "__main__":
    main()