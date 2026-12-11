def checksum_helper(data: bytes) -> int:
    """returns modular sum of words as a helper function"""
    if len(data) % 2:
        data += bytes(1)

    checksum = 0

    for i in range (0, len(data), 2):
        word = (data[i] << 8) + data[i + 1]
        checksum += word

    if checksum != 0: # Хотим получить представление из [1, 2^16 - 1]
        checksum = (checksum - 1) % ((1 << 16) - 1) + 1

    return checksum

def compute_checksum(data: bytes) -> int:
    """takes arbitrary data and computes it's checksum"""
    checksum = checksum_helper(data)

    return checksum ^ 0xFFFF

def verify_checksum(data: bytes, checksum: int) -> bool:
    raw_sum = checksum_helper(data) + checksum
    while raw_sum > 0xFFFF:
        raw_sum = (raw_sum & 0xFFFF) + (raw_sum >> 16)

    return raw_sum == 0xFFFF