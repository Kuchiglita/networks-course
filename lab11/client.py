import socket

HOST = "::1"
PORT = 8080
BUFFER_SIZE = 4096


def main():
    with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as sock:
        sock.connect((HOST, PORT))

        message = input("Enter message: ")
        sock.sendall(message.encode("utf-8"))
        sock.shutdown(socket.SHUT_WR)  # отправляем TCP FIN

        response_chunks = []

        while True:
            chunk = sock.recv(BUFFER_SIZE)
            if not chunk:
                break
            response_chunks.append(chunk)

        full_response = b"".join(response_chunks).decode("utf-8")
        print(full_response)


if __name__ == "__main__":
    main()