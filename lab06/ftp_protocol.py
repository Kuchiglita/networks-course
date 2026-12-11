import socket
from typing import BinaryIO
import re

MAX_LINE = 8192

def recv_line(buffer: BinaryIO) -> str:
    raw = buffer.readline(MAX_LINE + 1)
    if raw == b"":
        raise ConnectionError("connection closed from the other side")
    if not raw.endswith(b"\r\n"):
        raise ValueError(f"line is too long or does not end with CRLF: {raw!r}")
    return raw[:-2].decode("utf-8", errors="replace")


def recv_reply(buffer: BinaryIO) -> tuple[int, str]:
    first = recv_line(buffer)
    code, sep = first[:3], first[3:4]
    if not (len(code) == 3 and code.isascii() and code.isdigit()) or sep not in ("", " ", "-"):
        raise ValueError(f"wrong first line of the reply: {first!r}")

    lines = [first[4:]]
    if sep == "-":
        while True:
            line = recv_line(buffer)
            if line[:3] == code and line[3:4] in ("", " "):
                lines.append(line[4:])
                break
            lines.append(line)

    return int(code), "\n".join(lines)


def send_command(sock: socket.socket, command: str) -> None:
    if "\r" in command or "\n" in command:
        raise ValueError("command must not contain line breaks")

    sock.sendall(command.encode("utf-8") + b"\r\n")


def read_command(buffer: BinaryIO) -> tuple[str, str]:
    line = recv_line(buffer)
    verb, _, arg = line.partition(" ")
    return verb.upper(), arg


def send_reply(sock: socket.socket, code: int, text: str) -> None:
    if "\r" in text or "\n" in text:
        raise ValueError("reply must not contain line breaks(I decided to not support it)")
    sock.sendall(f"{code} {text}\r\n".encode("utf-8"))


def format_address(host: str, port: int) -> str:
    """ Takes 1.1.1.1 32598 and returns h1,h2,h3,h4,p1,p2"""
    p1, p2 = divmod(port, 256)
    return ",".join(host.split(".") + [str(p1), str(p2)])


def parse_address(text: str) -> tuple[str, int]:
    """ Takes h1,h2,h3,h4,p1,p2 and returns 1.1.1.1 32598"""
    match = re.search(r"(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)", text)  # returns the first fit, so we're good
    if match is None:
        raise ValueError(f"no h1,h2,h3,h4,p1,p2 address in {text!r}")

    numbers = [int(n) for n in match.groups()]
    if any(n > 255 for n in numbers):
        raise ValueError(f"address byte out of range in {text!r}")

    host = ".".join(str(n) for n in numbers[:4])
    port = numbers[4] * 256 + numbers[5]
    return host, port