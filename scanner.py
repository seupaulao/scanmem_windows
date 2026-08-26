import struct
from memory import (
    get_memory_regions,
    read_memory,
    write_memory,
    pack_value,
    unpack_value,
    value_size,
    TYPE_MAP,
)

CHUNK_SIZE = 64 * 1024


class Scanner:
    def __init__(self, handle, data_type="int32"):
        self.handle = handle
        self.data_type = data_type
        self.results = {}
        self.scan_count = 0

    def set_type(self, data_type):
        if data_type not in TYPE_MAP:
            raise ValueError(f"Tipo invalido: {data_type}. Use: {', '.join(TYPE_MAP.keys())}")
        self.data_type = data_type

    def initial_scan(self, value, debug=False):
        self.results.clear()
        self.scan_count = 0
        regions = get_memory_regions(self.handle, debug=debug)
        size = value_size(self.data_type)
        fmt = TYPE_MAP[self.data_type][0]
        target_bytes = pack_value(value, self.data_type)

        if debug:
            print(f"[DEBUG] Scanning {len(regions)} regions for {self.data_type} value={value}")
            print(f"[DEBUG] Target bytes: {target_bytes.hex()}")

        read_ok = 0
        read_fail = 0
        for base, region_size, protect in regions:
            offset = 0
            while offset < region_size:
                to_read = min(CHUNK_SIZE, region_size - offset)
                data = read_memory(self.handle, base + offset, to_read)
                if data is None:
                    read_fail += 1
                    offset += to_read
                    continue

                read_ok += 1
                pos = 0
                while pos + size <= len(data):
                    if data[pos:pos + size] == target_bytes:
                        self.results[base + offset + pos] = data[pos:pos + size]
                    pos += size

                offset += to_read

        if debug:
            print(f"[DEBUG] Reads OK: {read_ok}, failed: {read_fail}")
            print(f"[DEBUG] Matches found: {len(self.results)}")

        self.scan_count += 1
        return len(self.results)

    def next_scan(self, operator, value=None):
        new_results = {}
        size = value_size(self.data_type)

        for addr, old_bytes in list(self.results.items()):
            data = read_memory(self.handle, addr, size)
            if data is None:
                self.results.pop(addr, None)
                continue

            old_val = unpack_value(old_bytes, self.data_type)
            new_val = unpack_value(data, self.data_type)

            if old_val is None or new_val is None:
                self.results.pop(addr, None)
                continue

            match = False
            if operator == "==":
                match = new_val == value if value is not None else new_val == old_val
            elif operator == "!=":
                match = new_val != value if value is not None else new_val != old_val
            elif operator == ">":
                match = new_val > value if value is not None else new_val > old_val
            elif operator == "<":
                match = new_val < value if value is not None else new_val < old_val
            elif operator == ">=":
                match = new_val >= value if value is not None else new_val >= old_val
            elif operator == "<=":
                match = new_val <= value if value is not None else new_val <= old_val
            elif operator == "changed":
                match = new_val != old_val
            elif operator == "unchanged":
                match = new_val == old_val

            if match:
                new_results[addr] = data
            else:
                self.results.pop(addr, None)

        self.results.update(new_results)
        self.scan_count += 1
        return len(self.results)

    def write_value(self, address, value):
        data = pack_value(value, self.data_type)
        return write_memory(self.handle, address, data)

    def write_all(self, value):
        count = 0
        for addr in list(self.results.keys()):
            if self.write_value(addr, value):
                count += 1
        return count

    def get_results(self, limit=20):
        items = list(self.results.items())[:limit]
        return items

    def reset(self):
        self.results.clear()
        self.scan_count = 0
