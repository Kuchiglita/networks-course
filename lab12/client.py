import socket
import struct
import os
import time
import threading
import tkinter as tk
from tkinter import ttk


HEADER = struct.Struct("!dII")


def send_tcp(host, port, count, size):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.connect((host, port))

        started = time.time()
        sock.sendall(HEADER.pack(started, count, size))

        for _ in range(count):
            sock.sendall(os.urandom(size))


def send_udp(host, port, count, size):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        started = time.time()

        for seq in range(count):
            packet = HEADER.pack(started, count, seq)
            packet += os.urandom(size)

            sock.sendto(packet, (host, port))


def main():
    root = tk.Tk()
    root.title("Speed Test — Client")
    root.resizable(False, False)

    protocol = tk.StringVar(value="TCP")
    host = tk.StringVar(value="127.0.0.1")
    port = tk.StringVar(value="5000")
    count = tk.StringVar(value="1000")
    size = tk.StringVar(value="1024")
    status = tk.StringVar(value="Ready")

    fields = [
        ("Server IP", host),
        ("Server port", port),
        ("Packet count", count),
        ("Packet size (bytes)", size)
    ]

    ttk.Label(root, text="Protocol").grid(row=0, column=0, padx=10, pady=5)

    ttk.Combobox(root, textvariable=protocol, values=["TCP", "UDP"], state="readonly").grid(row=0, column=1, padx=10, pady=5)

    for row, (label, variable) in enumerate(fields, start=1):
        ttk.Label(root, text=label).grid(row=row, column=0, padx=10, pady=5)

        ttk.Entry(root, textvariable=variable).grid(row=row, column=1, padx=10, pady=5)

    def finish():
        status.set("Transmission completed")
        button.config(state="normal")

    def worker(proto, addr, p, n, s):
        if proto == "TCP":
            send_tcp(addr, p, n, s)
        else:
            send_udp(addr, p, n, s)

        root.after(0, finish)

    def start():
        args = (protocol.get(), host.get(), int(port.get()), int(count.get()), int(size.get()))

        status.set("Sending...")
        button.config(state="disabled")

        threading.Thread(target=worker, args=args, daemon=True).start()

    button = ttk.Button(root, text="Start", command=start)
    button.grid(row=5, column=0, columnspan=2, pady=10)

    ttk.Label(root, textvariable=status).grid(row=6, column=0, columnspan=2, pady=10)

    root.mainloop()


if __name__ == "__main__":
    main()
