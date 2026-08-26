import ctypes
from ctypes import wintypes
import struct

kernel32 = ctypes.windll.kernel32

PAGE_READWRITE = 0x04
PAGE_READONLY = 0x02
PAGE_WRITECOPY = 0x08
PAGE_EXECUTE_READWRITE = 0x40
PAGE_EXECUTE_READ = 0x20
MEM_COMMIT = 0x1000

readable_pages = (
    PAGE_READWRITE | PAGE_READONLY | PAGE_WRITECOPY
    | PAGE_EXECUTE_READWRITE | PAGE_EXECUTE_READ
)


class MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p),
        ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wintypes.DWORD),
        ("RegionSize", ctypes.c_size_t),
        ("State", wintypes.DWORD),
        ("Protect", wintypes.DWORD),
        ("Type", wintypes.DWORD),
    ]


def get_memory_regions(handle, debug=False):
    regions = []
    skipped = 0
    address = 0
    mbi = MEMORY_BASIC_INFORMATION()
    mbi_size = ctypes.sizeof(mbi)

    if debug:
        print(f"[DEBUG] struct size: {mbi_size} bytes")

    while True:
        result = kernel32.VirtualQueryEx(
            handle, ctypes.c_void_p(address), ctypes.byref(mbi), mbi_size
        )
        if not result:
            if debug:
                print(f"[DEBUG] VirtualQueryEx returned 0 at 0x{address:016X}")
            break

        base = mbi.BaseAddress if mbi.BaseAddress is not None else 0

        if debug and skipped + len(regions) < 5:
            print(f"[DEBUG] addr=0x{base:016X} size={mbi.RegionSize} state=0x{mbi.State:X} protect=0x{mbi.Protect:X}")

        if mbi.State == MEM_COMMIT and mbi.Protect & readable_pages:
            regions.append((base, mbi.RegionSize, mbi.Protect))
        else:
            skipped += 1

        next_address = base + mbi.RegionSize
        if next_address <= address:
            break
        address = next_address
        if address >= 0x7FFFFFFFFFFFFFFF:
            break

    if debug:
        print(f"[DEBUG] Total regions: {len(regions)}, skipped: {skipped}")

    return regions


def read_memory(handle, address, size):
    buf = ctypes.create_string_buffer(size)
    bytes_read = ctypes.c_size_t(0)

    success = kernel32.ReadProcessMemory(
        handle, ctypes.c_void_p(address), buf, size, ctypes.byref(bytes_read)
    )
    if not success:
        return None

    return buf.raw[: bytes_read.value]


def write_memory(handle, address, data):
    size = len(data)
    old_protect = wintypes.DWORD(0)

    success = kernel32.VirtualProtectEx(
        handle, ctypes.c_void_p(address), size,
        PAGE_READWRITE, ctypes.byref(old_protect)
    )
    if not success:
        return False

    buf = ctypes.create_string_buffer(data)
    bytes_written = ctypes.c_size_t(0)

    result = kernel32.WriteProcessMemory(
        handle, ctypes.c_void_p(address), buf, size, ctypes.byref(bytes_written)
    )

    kernel32.VirtualProtectEx(
        handle, ctypes.c_void_p(address), size,
        old_protect, ctypes.byref(old_protect)
    )

    return result


TYPE_MAP = {
    "int8": ("b", 1),
    "int16": ("<h", 2),
    "int32": ("<i", 4),
    "int64": ("<q", 8),
    "uint8": ("B", 1),
    "uint16": ("<H", 2),
    "uint32": ("<I", 4),
    "uint64": ("<Q", 8),
    "float": ("<f", 4),
    "double": ("<d", 8),
}


def pack_value(value, data_type):
    fmt, _ = TYPE_MAP[data_type]
    return struct.pack(fmt, value)


def unpack_value(data, data_type):
    fmt, size = TYPE_MAP[data_type]
    if len(data) < size:
        return None
    return struct.unpack(fmt, data[:size])[0]


def value_size(data_type):
    _, size = TYPE_MAP[data_type]
    return size
