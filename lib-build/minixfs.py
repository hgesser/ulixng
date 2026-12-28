#!/usr/bin/env python3
"""Create, inspect and modify Minix (version 2) filesystem images without mounting them.

  minixfs.py IMAGE mkfs KBYTES         create an empty filesystem (30 char. filenames)
  minixfs.py IMAGE ls [PATH]           list files recursively
  minixfs.py IMAGE check               look for damaged files, change nothing
  minixfs.py IMAGE repair              same, and repair them (the lost data are lost)
  minixfs.py IMAGE cat PATH            write file contents to stdout
  minixfs.py IMAGE mkdir PATH...       create directories
  minixfs.py IMAGE put FILE PATH       copy one file into the image
  minixfs.py IMAGE sync DIRECTORY      copy a complete directory tree into the image

"put" and "sync" keep owner, group and permissions of files which already exist.
"""

import os
import struct
import sys
import time

BLOCK = 1024
ROOT_INODE = 1
MAGIC = {0x2468: 14, 0x2478: 30}          # Minix V2: magic number -> max. filename length
S_IFMT, S_IFDIR, S_IFREG = 0o170000, 0o040000, 0o100000
INODE = struct.Struct("<HHHHIIII10I")     # mode nlinks uid gid size atime mtime ctime zones
PTRS = BLOCK // 4


class MinixError(Exception):
    pass


class MinixFS:
    def __init__(self, image):
        self.image = image
        with open(image, "rb") as f:
            self.data = bytearray(f.read())
        if len(self.data) < 2 * BLOCK:
            raise MinixError("%s: not a Minix V2 filesystem" % image)
        (self.ninodes, _, self.imap_blocks, self.zmap_blocks, self.first_zone,
         log_zone, self.max_size, magic, _, self.nzones) = struct.unpack_from(
            "<HHHHHHIHHI", self.data, BLOCK)
        if magic not in MAGIC or log_zone != 0:
            raise MinixError("%s: not a Minix V2 filesystem" % image)
        if self.nzones * BLOCK > len(self.data):
            raise MinixError("%s: image is shorter than its filesystem" % image)
        self.namelen = MAGIC[magic]
        self.imap = 2 * BLOCK
        self.zmap = self.imap + self.imap_blocks * BLOCK
        self.itable = self.zmap + self.zmap_blocks * BLOCK

    @staticmethod
    def mkfs(image, kbytes):
        ninodes = (kbytes // 3 + 15) // 16 * 16
        imap = (ninodes + 1 + 8191) // 8192
        zmap = (kbytes + 8191) // 8192
        first = 2 + imap + zmap + (ninodes * INODE.size + BLOCK - 1) // BLOCK
        data = bytearray(kbytes * BLOCK)
        struct.pack_into("<HHHHHHIHHI", data, BLOCK, ninodes, 0, imap, zmap, first, 0,
                         0x7FFFFFFF, 0x2478, 1, kbytes)
        # bit 0 of both maps is reserved; bits behind the end are marked as used
        for start, blocks, used in ((2, imap, ninodes + 1), (2 + imap, zmap, kbytes - first + 1)):
            data[start * BLOCK] |= 1
            for bit in range(used, blocks * BLOCK * 8):
                data[start * BLOCK + bit // 8] |= 1 << (bit % 8)
        with open(image, "wb") as f:
            f.write(data)
        fs = MinixFS(image)
        root = fs.alloc(fs.imap, fs.ninodes)
        assert root == ROOT_INODE
        fs.write_inode(root, [S_IFDIR | 0o755, 2, 0, 0, 0] + [int(time.time())] * 3 + [0] * 10)
        fs.write_file(root, fs.dirent(root, ".") + fs.dirent(root, ".."))
        fs.save()

    def save(self):
        with open(self.image, "r+b") as f:
            f.write(self.data)

    # --- bitmaps
    def alloc(self, start, count):
        for bit in range(1, count + 1):
            if not self.data[start + bit // 8] & (1 << (bit % 8)):
                self.data[start + bit // 8] |= 1 << (bit % 8)
                return bit
        raise MinixError("%s: no space left on device" % self.image)

    def alloc_zone(self):
        zone = self.alloc(self.zmap, self.nzones - self.first_zone) + self.first_zone - 1
        self.data[zone * BLOCK:(zone + 1) * BLOCK] = bytes(BLOCK)
        return zone

    def free_zone(self, zone):
        bit = zone - self.first_zone + 1
        self.data[self.zmap + bit // 8] &= ~(1 << (bit % 8)) & 0xFF

    def free_zones(self):
        return sum(not self.data[self.zmap + b // 8] & (1 << (b % 8))
                   for b in range(1, self.nzones - self.first_zone + 1))

    # --- inodes: [mode, nlinks, uid, gid, size, atime, mtime, ctime, zone0 ... zone9]
    def read_inode(self, ino):
        return list(INODE.unpack_from(self.data, self.itable + (ino - 1) * INODE.size))

    def write_inode(self, ino, inode):
        INODE.pack_into(self.data, self.itable + (ino - 1) * INODE.size, *inode)

    def pointers(self, zone):
        return struct.unpack_from("<%dI" % PTRS, self.data, zone * BLOCK)

    def tree(self, zone, depth):
        """yields (zone, is_data) for a zone and everything below it; holes are (0, True)"""
        if zone == 0:
            for _ in range(PTRS ** depth):
                yield 0, True
        elif depth == 0:
            yield zone, True
        else:
            yield zone, False
            for z in self.pointers(zone):
                yield from self.tree(z, depth - 1)

    def zones(self, inode):
        for i, zone in enumerate(inode[8:18]):
            yield from self.tree(zone, max(0, i - 6))

    def read_file(self, ino):
        inode = self.read_inode(ino)
        out, size = bytearray(), inode[4]
        for zone, is_data in self.zones(inode):
            if len(out) >= size:
                break
            if is_data:
                out += self.data[zone * BLOCK:(zone + 1) * BLOCK] if zone else bytes(BLOCK)
        return bytes(out[:size])

    def write_file(self, ino, content):
        inode = self.read_inode(ino)
        for i, zone in enumerate(inode[8:18]):
            if zone:                                # don't walk through holes
                for z, _ in self.tree(zone, max(0, i - 6)):
                    if z:
                        self.free_zone(z)
        blocks = [content[i:i + BLOCK] for i in range(0, len(content), BLOCK)]

        def build(depth):
            if not blocks:
                return 0
            zone = self.alloc_zone()
            if depth == 0:
                block = blocks.pop(0)
                self.data[zone * BLOCK:zone * BLOCK + len(block)] = block
            else:
                for i in range(PTRS):
                    if not blocks:
                        break
                    struct.pack_into("<I", self.data, zone * BLOCK + 4 * i, build(depth - 1))
            return zone

        inode[8:18] = [build(max(0, i - 6)) for i in range(10)]
        inode[4] = len(content)
        inode[6] = inode[7] = int(time.time())
        self.write_inode(ino, inode)

    # --- consistency check
    def check(self, repair=False):
        """finds block pointers which point outside the filesystem or to a block that
        also belongs to another file, and used/free blocks with a wrong bitmap entry"""
        files = []
        for ino in range(1, self.ninodes + 1):
            if self.data[self.imap + ino // 8] & (1 << (ino % 8)):
                if self.read_inode(ino)[0] & S_IFMT in (S_IFREG, S_IFDIR):
                    files.append(ino)
        valid = range(self.first_zone, self.nzones)
        used, problems = set(), {}

        def walk(zone, depth, first, blocks, visit):
            """calls visit for every pointer that is needed to reach the file's blocks"""
            if first >= blocks or zone == 0:
                return 0
            zone = visit(zone)
            if depth and zone in valid:
                for i in range(PTRS):
                    pos = zone * BLOCK + 4 * i
                    old = struct.unpack_from("<I", self.data, pos)[0]
                    new = walk(old, depth - 1, first + i * PTRS ** (depth - 1), blocks, visit)
                    if repair and new != old:
                        struct.pack_into("<I", self.data, pos, new)
            return zone

        def walk_file(ino, visit):
            inode = self.read_inode(ino)
            blocks, first = (inode[4] + BLOCK - 1) // BLOCK, 0
            for i in range(10):
                depth = max(0, i - 6)
                inode[8 + i] = walk(inode[8 + i], depth, first, blocks, visit)
                first += PTRS ** depth
            return inode

        def claim(zone):
            """every zone belongs to the first file which uses it"""
            if zone in valid and zone not in used:
                used.add(zone)
                return zone
            problems[ino] = problems.get(ino, 0) + 1
            if not repair:
                return zone if zone not in valid else -1    # don't descend
            new = self.alloc_zone()
            used.add(new)
            if zone in valid:
                self.data[new * BLOCK:(new + 1) * BLOCK] = \
                    self.data[zone * BLOCK:(zone + 1) * BLOCK]
            return new

        # which zones are in use? (Don't change anything yet)
        referenced, fix, repair = set(), repair, False

        def collect(zone):
            if zone in referenced:
                return -1
            if zone in valid:
                referenced.add(zone)
            return zone
        for ino in files:
            walk_file(ino, collect)
        wrong = 0
        repair = fix
        for zone in valid:
            bit = zone - self.first_zone + 1
            old = self.data[self.zmap + bit // 8]
            new = old | 1 << (bit % 8) if zone in referenced else old & ~(1 << (bit % 8))
            wrong += old != new
            if repair:
                self.data[self.zmap + bit // 8] = new

        for ino in files:
            inode = walk_file(ino, claim)
            if repair:
                self.write_inode(ino, inode)
        for ino, count in problems.items():
            print("inode %d: %d bad block pointers" % (ino, count))
        if wrong:
            print("%d wrong entries in the zone bitmap" % wrong)
        if problems or wrong:
            print("repaired" if repair else "not repaired")
        return not (problems or wrong)

    # --- directories
    def dirent(self, ino, name):
        raw = name.encode()
        if len(raw) > self.namelen:
            raise MinixError("filename too long: " + name)
        return struct.pack("<H%ds" % self.namelen, ino, raw)

    def entries(self, ino):
        content, size = self.read_file(ino), self.namelen + 2
        for pos in range(0, len(content), size):
            number = struct.unpack_from("<H", content, pos)[0]
            if number:
                name = content[pos + 2:pos + size].split(b"\0")[0].decode("latin-1")
                yield name, number

    def lookup(self, path):
        ino = ROOT_INODE
        for part in [p for p in path.split("/") if p]:
            if self.read_inode(ino)[0] & S_IFMT != S_IFDIR:
                return None
            ino = dict(self.entries(ino)).get(part)
            if ino is None:
                return None
        return ino

    def add_entry(self, parent, name, ino):
        content, size = bytearray(self.read_file(parent)), self.namelen + 2
        for pos in range(0, len(content), size):
            if content[pos:pos + 2] == b"\0\0":     # reuse deleted entry
                content[pos:pos + size] = self.dirent(ino, name)
                break
        else:
            content += self.dirent(ino, name)
        self.write_file(parent, bytes(content))

    def create(self, path, mode):
        parent_path, name = os.path.split("/" + path.strip("/"))
        parent = self.lookup(parent_path)
        if parent is None:
            raise MinixError("no such directory: " + parent_path)
        ino = self.alloc(self.imap, self.ninodes)
        self.write_inode(ino, [mode, 1, 0, 0, 0] + [int(time.time())] * 3 + [0] * 10)
        if mode & S_IFMT == S_IFDIR:
            self.write_file(ino, self.dirent(ino, ".") + self.dirent(parent, ".."))
            for i in (ino, parent):
                inode = self.read_inode(i)
                inode[1] += 1
                self.write_inode(i, inode)
        self.add_entry(parent, name, ino)
        return ino

    def put(self, source, path):
        with open(source, "rb") as f:
            content = f.read()
        ino = self.lookup(path)
        if ino is None:
            ino = self.create(path, S_IFREG | (os.stat(source).st_mode & 0o777))
        elif self.read_inode(ino)[0] & S_IFMT != S_IFREG:
            raise MinixError("not a regular file: " + path)
        elif self.read_file(ino) == content:
            return
        self.write_file(ino, content)

    def sync(self, directory):
        for base, dirs, files in os.walk(directory):
            dirs.sort()
            target = os.path.relpath(base, directory).replace(os.sep, "/")
            target = "" if target == "." else target
            if self.lookup(target) is None:
                self.create(target, S_IFDIR | 0o755)
            for name in sorted(files):
                source = os.path.join(base, name)
                if name != ".DS_Store" and not os.path.islink(source):
                    self.put(source, target + "/" + name)

    def ls(self, path="/", ino=None):
        ino = ino or self.lookup(path)
        if ino is None:
            raise MinixError("no such file: " + path)
        for name, number in sorted(self.entries(ino)):
            if name in (".", ".."):
                continue
            mode, _, uid, gid, size = self.read_inode(number)[:5]
            full = path.rstrip("/") + "/" + name
            print("%06o %4d %4d %8d %s" % (mode, uid, gid, size, full))
            if mode & S_IFMT == S_IFDIR:
                self.ls(full, number)


def main(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    image, command, args = argv[1], argv[2], argv[3:]
    if command == "mkfs" and len(args) == 1:
        MinixFS.mkfs(image, int(args[0]))
        return
    fs = MinixFS(image)
    if command == "ls" and len(args) <= 1:
        fs.ls(*args)
        print("%d KByte free" % fs.free_zones())
    elif command == "check" and not args:
        sys.exit(0 if fs.check() else 1)
    elif command == "repair" and not args:
        fs.check(repair=True)
        fs.save()
    elif command == "cat" and len(args) == 1:
        ino = fs.lookup(args[0])
        if ino is None:
            raise MinixError("no such file: " + args[0])
        sys.stdout.buffer.write(fs.read_file(ino))
    elif command == "mkdir" and args:
        for path in args:
            if fs.lookup(path) is None:
                fs.create(path, S_IFDIR | 0o755)
        fs.save()
    elif command == "put" and len(args) == 2:
        fs.put(*args)
        fs.save()
    elif command == "sync" and len(args) == 1:
        fs.sync(*args)
        fs.save()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    try:
        main(sys.argv)
    except (MinixError, OSError) as error:
        sys.exit("minixfs.py: %s" % error)
