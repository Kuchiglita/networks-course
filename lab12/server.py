import socket
import struct
import time
import select
import threading
import tkinter as tk
from tkinter import ttk


HEADER = struct.Struct("!dII")


def receive_tcp(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("0.0.0.0", port))
        sock.listen(1)

        conn, _ = sock.accept()

        with conn:
            with conn.makefile("rb") as stream:
                started, count, size = HEADER.unpack(stream.read(HEADER.size))

                received = 0
                finished = time.time()

                while True:
                    data = stream.read1(65536)

                    if not data:
                        break

                    received += len(data)
                    finished = time.time()

        lost = count - received // size
        duration = finished - started

        return received, duration, count, lost


def receive_udp(port):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("0.0.0.0", port))

        packet, _ = sock.recvfrom(65535)
        finished = time.time()

        started, count, seq = HEADER.unpack(packet[:HEADER.size])

        sequences = {seq}
        received = len(packet) - HEADER.size

        while len(sequences) < count:
            readable, _, _ = select.select([sock], [], [], 1.0)

            if not readable:
                break

            packet, _ = sock.recvfrom(65535)
            finished = time.time()

            _, _, seq = HEADER.unpack(packet[:HEADER.size])

            if seq not in sequences:
                sequences.add(seq)
                received += len(packet) - HEADER.size

        lost = count - len(sequences)
        duration = finished - started

        return received, duration, count, lost


def main():
    root = tk.Tk()
    root.title("Speed Test — Server")
    root.resizable(False, False)

    protocol = tk.StringVar(value="TCP")
    port = tk.StringVar(value="5000")
    status = tk.StringVar(value="Ready")
    result = tk.StringVar(value="")

    ttk.Label(root, text="Protocol").grid(row=0, column=0, padx=10, pady=5)

    ttk.Combobox(root, textvariable=protocol, values=["TCP", "UDP"], state="readonly").grid(row=0, column=1, padx=10, pady=5)

    ttk.Label(root, text="Listen port").grid(row=1, column=0, padx=10, pady=5)

    ttk.Entry(root, textvariable=port).grid(row=1, column=1, padx=10, pady=5)

    def finish(proto, received, duration, count, lost):
        speed = received * 8 / duration / 1_000_000

        loss_label = (
            "Lost packets" if proto == "UDP"
            else "Missing data blocks"
        )

        result.set(
            f"Received: {received} bytes\n"
            f"Duration: {duration:.6f} s\n"
            f"Speed: {speed:.3f} Mbps\n"
            f"{loss_label}: {lost} / {count}\n"
            f"Loss: {lost / count * 100:.2f}%"
        )

        status.set("Transmission completed")
        button.config(state="normal")

    def worker(proto, p):
        if proto == "TCP":
            data = receive_tcp(p)
        else:
            data = receive_udp(p)

        root.after(0, finish, proto, *data)

    def start():
        proto = protocol.get()
        p = int(port.get())

        status.set("Waiting for data...")
        result.set("")
        button.config(state="disabled")

        threading.Thread(target=worker, args=(proto, p), daemon=True).start()

    button = ttk.Button(root, text="Start listening", command=start)
    button.grid(row=2, column=0, columnspan=2, pady=10)

    ttk.Label(root, textvariable=status).grid(row=3, column=0, columnspan=2, pady=5)

    ttk.Label(root, textvariable=result, justify="left").grid(row=4, column=0, columnspan=2, padx=10, pady=10)

    root.mainloop()


if __name__ == "__main__":
    main()
