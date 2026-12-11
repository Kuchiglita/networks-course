import socket
from typing import BinaryIO
from contextlib import contextmanager
from getpass import getpass

from ftp_protocol import (
    recv_reply,
    send_command,
    format_address,
)

CHUNK_SIZE = 65536


class FTPClient:
    def __init__(self, timeout: float = 10.0):
        self.sock: socket.socket | None = None
        self.buffer: BinaryIO | None = None
        self.timeout = timeout

    def _ensure_connected(self) -> tuple[socket.socket, BinaryIO]:
        if self.sock is None or self.buffer is None:
            raise ConnectionError("not connected")

        return self.sock, self.buffer

    def connect(self, host: str, port: int = 21) -> None:
        self.close()

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)

        try:
            self.sock.connect((host, port))
            self.buffer = self.sock.makefile("rb")
            self._expect_reply({220})
        except Exception:
            self.close()
            raise

    def _command(self, command: str, expected: set[int]) -> tuple[int, str]:
        sock, _ = self._ensure_connected()
        send_command(sock, command)
        return self._expect_reply(expected)

    def _expect_reply(self, expected: set[int]) -> tuple[int, str]:
        _, buffer = self._ensure_connected()

        code, text = recv_reply(buffer)
        if code not in expected:
            raise ValueError(f"expected {expected}, got {code}: {text}")

        return code, text

    def login(self, user: str, password: str) -> None:
        code, _ = self._command(f"USER {user}", {230, 331})

        if code == 331:
            self._command(f"PASS {password}", {230})  # тут нас просто выкинет если мы неправильно введем пароль

        self._command("TYPE I", {200})

    def pwd(self) -> str:
        _, text = self._command("PWD", {257})
        return text

    def cwd(self, path: str) -> None:
        self._command(f"CWD {path}", {250})

    def delete(self, path: str) -> None:
        self._command(f"DELE {path}", {250})

    def _open_data_listener(self) -> socket.socket:
        sock, _ = self._ensure_connected()

        host = sock.getsockname()[0]
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        try:
            listener.bind((host, 0))
            listener.listen(1)
            listener.settimeout(self.timeout)

            host, port = listener.getsockname()
            address = format_address(host, port)

            self._command(f"PORT {address}", {200})
        except Exception:
            listener.close()
            raise

        return listener

    @contextmanager
    def _data_connection(self, command: str):
        sock, _ = self._ensure_connected()

        with self._open_data_listener() as listener:
            self._command(command, {125, 150})

            try:
                data_sock, addr = listener.accept()

                with data_sock:
                    data_sock.settimeout(self.timeout)

                    if addr[0] != sock.getpeername()[0]:
                        raise ConnectionError("unexpected data peer")

                    yield data_sock

                self._expect_reply({226, 250})

            except Exception:
                self.close()
                raise

    def list_files(self) -> list[str]:
        data = bytearray()

        with self._data_connection("NLST") as data_sock:
            while chunk := data_sock.recv(CHUNK_SIZE):
                data.extend(chunk)

        return data.decode("utf-8", errors="replace").splitlines()

    def download(self, remote: str, local: str) -> None:
        with self._data_connection(f"RETR {remote}") as data_sock:
            with open(local, "wb") as file:
                while chunk := data_sock.recv(CHUNK_SIZE):
                    file.write(chunk)

    def upload(self, local: str, remote: str) -> None:
        with open(local, "rb") as file:
            with self._data_connection(f"STOR {remote}") as data_sock:
                while chunk := file.read(CHUNK_SIZE):
                    data_sock.sendall(chunk)

    def quit(self) -> None:
        try:
            self._command("QUIT", {221})
        finally:
            self.close()

    def close(self) -> None:
        """cleanup of resources: buffer and socket"""
        if self.buffer is not None:
            self.buffer.close()
            self.buffer = None

        if self.sock is not None:
            self.sock.close()
            self.sock = None


def main():
    client = FTPClient()

    try:
        host = input("Host: ")
        port = int(input("Port [21]: ") or "21")
        user = input("Username: ")
        password = getpass("Password: ")

        client.connect(host, port)
        client.login(user, password)

        print("Available commands: ls, pwd, cd, get, put, delete, quit")

        while client.sock is not None:
            command = input("ftp> ").strip().lower()

            try:
                match command:
                    case "ls":
                        for name in client.list_files():
                            print(name)

                    case "pwd":
                        print(client.pwd())

                    case "cd":
                        client.cwd(input("Remote directory: "))

                    case "get":
                        remote = input("Remote file: ")
                        local = input("Local file: ")
                        client.download(remote, local)

                    case "put":
                        local = input("Local file: ")
                        remote = input("Remote file: ")
                        client.upload(local, remote)

                    case "delete":
                        client.delete(input("Remote file: "))

                    case "quit":
                        client.quit()
                        break

                    case _:
                        print("Unknown command")

            except (OSError, ValueError) as error:
                print(f"Error: {error}")

    except (OSError, ValueError) as error:
        print(f"Error: {error}")

    finally:
        client.close()


if __name__ == "__main__":
    main()
