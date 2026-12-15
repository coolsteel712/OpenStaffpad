#!/usr/bin/env python3
"""
extract.py - Extract Muse Staffpad .sts files to valid .opus files.

Usage:
    python extract.py <sts_file_path> <output_dir>
"""

import os
import struct
import sys
from pathlib import PurePosixPath, PureWindowsPath

STS_HEADER = b"\x14\x00\x00\x00StaffPad Sample File"

class StsFileExtractor:
    # Extracts the .sts file's .opus files and saves them to the specified output directory.
    def __init__(self, sts_file_path, output_dir):
        self.sts_file_path = sts_file_path
        self.output_dir = output_dir
        self.sts_entries = []
        
    def extract_opus_files(self):
        os.makedirs(self.output_dir, exist_ok=True)

        try:
            file_size = os.path.getsize(self.sts_file_path)
            with open(self.sts_file_path, "rb") as sts_file:
                if sts_file.read(len(STS_HEADER)) != STS_HEADER:
                    raise ValueError("Invalid .sts file header.")

                count_data = sts_file.read(4)
                if len(count_data) != 4:
                    raise ValueError("Truncated .sts file table.")
                entry_count = struct.unpack("<i", count_data)[0]
                if entry_count < 0 or entry_count > (file_size - 28) // 21:
                    raise ValueError("Invalid .sts file entry count.")

                entries = []
                for _ in range(entry_count):
                    name_length_data = sts_file.read(4)
                    if len(name_length_data) != 4:
                        raise ValueError("Truncated .sts file table.")
                    name_length = struct.unpack("<i", name_length_data)[0]
                    if name_length <= 0 or name_length > file_size:
                        raise ValueError("Invalid filename length in .sts file.")

                    name_data = sts_file.read(name_length)
                    range_data = sts_file.read(16)
                    if len(name_data) != name_length or len(range_data) != 16:
                        raise ValueError("Truncated .sts file table.")
                    name = name_data.decode("utf-8")
                    begin, end = struct.unpack("<qq", range_data)
                    entries.append((name, begin, end))

                table_end = sts_file.tell()
                for name, begin, end in entries:
                    posix_path = PurePosixPath(name)
                    windows_path = PureWindowsPath(name)
                    if (
                        not name
                        or "\0" in name
                        or "\\" in name
                        or posix_path.is_absolute()
                        or windows_path.is_absolute()
                        or windows_path.drive
                        or ".." in posix_path.parts
                    ):
                        raise ValueError(f"Invalid filename in .sts file: {name}")
                    if begin < table_end or end < begin or end > file_size:
                        raise ValueError(f"Invalid data range in .sts file: {name}")

                self.sts_entries = entries
        except (OSError, ValueError, UnicodeDecodeError, struct.error) as e:
            print(f"Error reading .sts file: {e}")
            return False

        return True
        
    def save_opus_files(self):
        with open(self.sts_file_path, "rb") as sts_file:
            for name, begin, end in self.sts_entries:
                if not name.lower().endswith(".opus") or end - begin < 4:
                    continue

                sts_file.seek(begin)
                if sts_file.read(4) != b"OggS":
                    continue

                opus_file_path = os.path.join(self.output_dir, *PurePosixPath(name).parts)
                os.makedirs(os.path.dirname(opus_file_path), exist_ok=True)
                sts_file.seek(begin)
                remaining = end - begin
                with open(opus_file_path, "wb") as opus_file:
                    while remaining:
                        chunk = sts_file.read(min(1024 * 1024, remaining))
                        if not chunk:
                            raise OSError(f"Unexpected end of .sts data for {name}")
                        opus_file.write(chunk)
                        remaining -= len(chunk)
                print(f"Saved {opus_file_path}")
                
    def run(self):
        if self.extract_opus_files():
            self.save_opus_files()
        
def main():
    if len(sys.argv) != 3:
        print("Usage: python extract.py <sts_file_path> <output_dir>")
        sys.exit(1)

    sts_file_path = sys.argv[1]
    output_dir = sys.argv[2]

    extractor = StsFileExtractor(sts_file_path, output_dir)
    extractor.run()
    
if __name__ == "__main__":
    main()