import random
import socket
import time
from collections import deque

from checksum import compute_checksum, verify_checksum

DATA = 0
ACK = 1

HEADER_SIZE = 4
MAX_PAYLOAD_SIZE = 1024
MAX_PACKET_SIZE = HEADER_SIZE + MAX_PAYLOAD_SIZE


def apply_checksum(packet: bytes) -> bytes:
    return (
        packet[:2] + compute_checksum(packet[:2] + b"\x00\x00" + packet[4:]).to_bytes(2, "big") + packet[4:]
    )


def data_to_bytes(msg_type: int, seq: int, payload: bytes = b"") -> bytes:
    if msg_type not in (DATA, ACK) or seq not in (0, 1):
        raise ValueError("Invalid msg_type or seq")

    if len(payload) > MAX_PAYLOAD_SIZE:
        raise ValueError(f"Payload must not exceed {MAX_PAYLOAD_SIZE} bytes")

    if msg_type == ACK and payload:
        raise ValueError("ACK must not contain payload")

    header = (
        msg_type.to_bytes(1, "big")
        + seq.to_bytes(1, "big")
        + b"\x00\x00"
    )

    packet = header + payload
    secured_packet = apply_checksum(packet)

    return secured_packet


def bytes_to_data(data: bytes) -> tuple[bool, int, int, bytes]:
    if not HEADER_SIZE <= len(data) <= MAX_PACKET_SIZE:
        return False, 0, 0, b""

    if not verify_checksum(data[:2] + b"\x00\x00" + data[4:], (data[2] << 8) + data[3]):
        return False, 0, 0, b""

    msg_type = data[0]
    seq = data[1]
    payload = data[4:]

    if msg_type not in (DATA, ACK):
        return False, 0, 0, b""

    if seq not in (0, 1):
        return False, 0, 0, b""

    if msg_type == ACK and payload:
        return False, 0, 0, b""

    return True, msg_type, seq, payload


class StopAndWait:
    def __init__(
        self,
        sock: socket.socket,
        peer_addr: tuple[str, int] | None = None,
        timeout: float = 0.5,
        loss_rate: float = 0.3
    ):
        if timeout <= 0:
            raise ValueError("Timeout must be positive")
        if not 0 <= loss_rate <= 1:
            raise ValueError("Invalid loss rate")

        self.sock = sock
        self.peer_addr = peer_addr
        self.timeout = timeout
        self.loss_rate = loss_rate

        self.send_seq = 0
        self.recv_seq = 0
        self.incoming = deque()

    def _send_packet(self, packet: bytes) -> None:
        if self.peer_addr is None:
            raise RuntimeError("Peer address is unknown")

        msg_type = "DATA" if packet[0] == DATA else "ACK"
        seq = packet[1]

        if random.random() < self.loss_rate:
            print(f"[DROP] {msg_type} {seq}")
            return

        self.sock.sendto(packet, self.peer_addr)
        print(f"[SEND] {msg_type} {seq}")

    def _recv_packet(
            self, deadline: float | None = None
    ) -> tuple[int, int, bytes]:
        while True:
            if deadline is None:
                self.sock.settimeout(None)
            else:
                remaining = deadline - time.monotonic()

                if remaining <= 0:
                    raise TimeoutError("Receive timeout")

                self.sock.settimeout(remaining)

            data, addr = self.sock.recvfrom(65535)

            if self.peer_addr is not None and addr != self.peer_addr:
                continue

            valid, msg_type, seq, payload = bytes_to_data(data)

            if not valid:
                print("[RECV] Invalid packet")
                continue

            if self.peer_addr is None:
                if msg_type != DATA or seq != self.recv_seq:
                    continue

                self.peer_addr = addr

            type_name = "DATA" if msg_type == DATA else "ACK"
            print(f"[RECV] {type_name} {seq}")

            return msg_type, seq, payload

    def _handle_data(self, seq: int, payload: bytes) -> None:
        if seq == self.recv_seq:
            self.incoming.append(payload)
            self.recv_seq = 1 - self.recv_seq
        else:
            print(f"Received duplicate data of {seq}")

        self._send_packet(data_to_bytes(ACK, seq)) # даже если номер не ожидаемый надо отправить ACK, ведь возможно его и ждут

    def send(self, payload: bytes) -> None:
        packet = data_to_bytes(DATA, self.send_seq, payload)

        while True:
            self._send_packet(packet)
            deadline = time.monotonic() + self.timeout

            while True:
                try:
                    msg_type, seq, received_payload = self._recv_packet(deadline)
                except TimeoutError:
                    print("Timeout. Retrying")
                    break

                if msg_type == ACK and seq == self.send_seq:
                    self.send_seq = 1 - self.send_seq
                    return

                if msg_type == DATA:
                    self._handle_data(seq, received_payload)

    def recv(self) -> bytes:
        while not self.incoming:
            msg_type, seq, payload = self._recv_packet()

            if msg_type == DATA:
                self._handle_data(seq, payload)

        return self.incoming.popleft()

    def send_file(self, filename: str) -> None:
        with open(filename, "rb") as file:
            while True:
                chunk = file.read(MAX_PAYLOAD_SIZE)
                self.send(chunk)

                if not chunk:
                    break

    def recv_file(self, filename: str) -> None:
        with open(filename, "wb") as file:
            while True:
                chunk = self.recv()

                if not chunk:
                    break

                file.write(chunk)

    def linger(self) -> None:
        while True:
            deadline = time.monotonic() + 5 * self.timeout # ну как-то как-то, пусть 5 стандартных таймаутов

            try:
                msg_type, seq, payload = self._recv_packet(deadline)
            except TimeoutError:
                return

            if msg_type == DATA and seq != self.recv_seq:
                self._send_packet(data_to_bytes(ACK, seq))