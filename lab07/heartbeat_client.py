import socket
import time

HOST = "127.0.0.1"
PORT = 8080
INTERVAL = 1.0


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        seq = 1

        while True:
            timestamp = time.time()
            message = f"{seq} {timestamp}".encode()

            sock.sendto(message, (HOST, PORT))
            print(f"Heartbeat {seq} sent")

            seq += 1
            time.sleep(INTERVAL)

if __name__ == "__main__":
    main()