import sys
import socket
from pathlib import Path

from protocol import StopAndWait

HOST = "0.0.0.0"
PORT = 9000
TIMEOUT = 0.5
LOSS_RATE = 0.3


def main():
    if len(sys.argv) not in (2, 3):
        print("Usage: python server.py <filename> [timeout]")
        return 1

    filename = sys.argv[1]

    try:
        timeout = float(sys.argv[2]) if len(sys.argv) == 3 else TIMEOUT

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind((HOST, PORT))

            protocol = StopAndWait(sock, timeout=timeout, loss_rate=LOSS_RATE)

            print(f"Server listening on {HOST}:{PORT}")

            command = protocol.recv()

            if command == b"PUT":
                protocol.send(b"OK")
                protocol.recv_file(filename)
                protocol.send(b"DONE")

            elif command == b"GET":
                if not Path(filename).is_file():
                    protocol.send(b"ERROR: File not found")
                    protocol.linger()
                    return 1

                protocol.send(b"OK")
                protocol.send_file(filename)

            else:
                protocol.send(b"ERROR: Unknown command")
                protocol.linger()
                return 1

            print("File transfer completed")
            protocol.linger()

    except (OSError, ValueError, RuntimeError) as error:
        print(f"Error: {error}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())