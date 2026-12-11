import socket

HOST = "::"
PORT = 8080
BUFFER_SIZE = 4096


def main():
    with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        sock.bind((HOST, PORT))
        sock.listen(1)

        print(f"Server listening on [{HOST}]:{PORT}")

        while True:
            conn, addr = sock.accept()

            with conn:
                chunks = []

                while True:
                    chunk = conn.recv(BUFFER_SIZE)
                    if not chunk:
                        break
                    chunks.append(chunk)

                message = b"".join(chunks).decode("utf-8")
                conn.sendall(message.upper().encode("utf-8"))


if __name__ == "__main__":
    main()