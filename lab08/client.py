import sys
import socket
from pathlib import Path

from protocol import StopAndWait

HOST = "127.0.0.1"
PORT = 9000
TIMEOUT = 0.5
LOSS_RATE = 0.3


def main():
    if len(sys.argv) not in (3, 4):
        print("Usage: python client.py <PUT|GET> <filename> [timeout]")
        return 1

    operation = sys.argv[1]
    filename = sys.argv[2]

    try:
        timeout = float(sys.argv[3]) if len(sys.argv) == 4 else TIMEOUT

        if operation not in ("PUT", "GET"):
            raise ValueError("Invalid operation")

        if operation == "PUT" and not Path(filename).is_file():
            raise FileNotFoundError(filename)

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            protocol = StopAndWait(sock, (HOST, PORT), timeout=timeout, loss_rate=LOSS_RATE)

            protocol.send(operation.encode())

            response = protocol.recv()

            if response != b"OK":
                protocol.linger()
                raise RuntimeError(response.decode())

            if operation == "PUT":
                protocol.send_file(filename)

                response = protocol.recv()

                if response != b"DONE":
                    protocol.linger()
                    raise RuntimeError(response.decode())
            else:
                protocol.recv_file(filename)

            print("File transfer completed")
            protocol.linger()

    except (OSError, ValueError, RuntimeError) as error:
        print(f"Error: {error}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())