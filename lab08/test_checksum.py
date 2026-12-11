from checksum import compute_checksum, verify_checksum

def test_even_length():
    data = b"\xff\xff\x00\x03"
    assert compute_checksum(data) == 0xFFFC

def test_odd_length():
    data = b"\x12\x34\x56"
    assert compute_checksum(data) == 0x97CB
    assert verify_checksum(data, 0x97CB)

def test_corrupted():
    data = b"\x12\x34"
    checksum = compute_checksum(data)
    corrupted = b"\x12\x35"
    assert not verify_checksum(corrupted, checksum)