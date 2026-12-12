GENERATOR = 0b100000111
CRC_BITS = 8
PACKET_SIZE = 5


def crc_remainder(value: int) -> int:
    while value.bit_length() >= GENERATOR.bit_length(): #  делим с остатком многочлены
        shift = value.bit_length() - GENERATOR.bit_length()
        value ^= GENERATOR << shift

    return value


def calculate_crc(data: bytes) -> int:
    value = int.from_bytes(data, "big")
    return crc_remainder(value << CRC_BITS)


def encode_packet(data: bytes) -> bytes:
    crc = calculate_crc(data)
    return data + crc.to_bytes(1, "big")


def check_packet(packet: bytes) -> bool:
    value = int.from_bytes(packet, "big")
    return crc_remainder(value) == 0


def corrupt_packet(packet: bytes, bit_positions: list[int]) -> bytes:
    value = int.from_bytes(packet, "big")

    for position in bit_positions:
        if not 0 <= position < len(packet) * 8:
            raise ValueError("Invalid bit position")

        value ^= 1 << position

    return value.to_bytes(len(packet), "big")


def split_into_packets(data: bytes) -> list[bytes]:
    return [data[i:i + PACKET_SIZE] for i in range(0, len(data), PACKET_SIZE)]


def to_binary(data: bytes) -> str:
    return " ".join(f"{byte:08b}" for byte in data)


def run_tests():
    assert calculate_crc(b"123456789") == 0xF4

    packet = encode_packet(b"Hello")

    assert check_packet(packet)

    for position in range(len(packet) * 8):
        assert not check_packet(corrupt_packet(packet, [position]))

    assert not check_packet(corrupt_packet(packet, [8, 9]))
    assert not check_packet(corrupt_packet(packet, [8, 15, 23]))

    print("All tests passed.\n")


def main():
    run_tests()

    text = input("Enter text: ")
    packets = split_into_packets(text.encode("utf-8"))

    for i, data in enumerate(packets):
        encoded = encode_packet(data)
        received = encoded

        if i % 3 == 1:
            received = corrupt_packet(encoded, [8])
        elif i % 3 == 2:
            received = corrupt_packet(encoded, [8, 9])

        print(f"\nPacket {i + 1}")
        print(f"Payload:         {data}")
        print(f"Payload bits:    {to_binary(data)}")
        print(f"CRC:             {encoded[-1]:08b}")
        print(f"Encoded packet:  {to_binary(encoded)}")
        print(f"Received packet: {to_binary(received)}")
        print(f"Status:          {'OK' if check_packet(received) else 'ERROR'}")


if __name__ == "__main__":
    main()