import socket

def serve_forever(listener: socket.socket, heartbeat_interval: float) -> None:
    host, port = listener.getsockname()[:2]
    print(f"Listening on {host}:{port}")
    while True:
        try:
            conn, addr = listener.accept()
        except TimeoutError:
            continue
        with conn:
            try:
                pass
            except (ValueError, OSError) as error:
                print(f"[{addr[0]}:{addr[1]}] error: {error}")

def create_listening_socket(host: str, port: int) -> socket.socket:
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind((host, port))
    listener.listen()
    listener.settimeout(1.0)  # иначе accept не прерывается по Ctrl+C
    return listener