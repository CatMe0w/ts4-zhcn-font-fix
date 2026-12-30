import struct
import zlib

HEADER_SIZE = 96
ZLIB = 0x5A42


def name_hash(name):
    value = 0xCBF29CE484222325
    for byte in name.lower().encode():
        value = (value * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
        value ^= byte
    return value


def read(path, key):
    with path.open("rb") as file:
        header = file.read(HEADER_SIZE)
        (count,) = struct.unpack_from("<I", header, 36)
        (index_size,) = struct.unpack_from("<I", header, 44)
        (index_offset,) = struct.unpack_from("<Q", header, 64)
        file.seek(index_offset)
        index = file.read(index_size)

        position = 4
        for _ in range(count):
            fields = struct.unpack_from("<8I", index, position)
            resource_type, group, high, low, offset, size, _, _ = fields
            position += 32
            if (resource_type, group, high << 32 | low) == key:
                file.seek(offset)
                return zlib.decompress(file.read(size & 0x7FFFFFFF))
    raise KeyError(key)


def write(path, resources):
    body, index = b"", struct.pack("<I", 0)
    for (resource_type, group, instance), data in resources.items():
        compressed = zlib.compress(data, 9)
        index += struct.pack(
            "<7I2H",
            resource_type,
            group,
            instance >> 32,
            instance & 0xFFFFFFFF,
            HEADER_SIZE + len(body),
            len(compressed) | 0x80000000,
            len(data),
            ZLIB,
            1,
        )
        body += compressed
    header = bytearray(HEADER_SIZE)
    header[:4] = b"DBPF"
    struct.pack_into("<2I", header, 4, 2, 1)
    struct.pack_into("<I", header, 36, len(resources))
    struct.pack_into("<I", header, 44, len(index))
    struct.pack_into("<I", header, 60, 3)
    struct.pack_into("<Q", header, 64, HEADER_SIZE + len(body))
    path.write_bytes(header + body + index)
