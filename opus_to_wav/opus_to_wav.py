#!/usr/bin/env python3
"""
opus_to_wav.py - Convert .opus files to .wav format using ffmpeg.

Usage:
    python opus_to_wav.py input.opus
    python opus_to_wav.py input.opus output.wav
    python opus_to_wav.py /path/to/folder          # converts all .opus files in folder
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def check_ffmpeg():
    """Ensure ffmpeg is available on the system."""
    if shutil.which("ffmpeg") is None:
        sys.exit(
            "Error: ffmpeg not found. Install it first:\n"
            "  macOS:   brew install ffmpeg\n"
            "  Ubuntu:  sudo apt install ffmpeg\n"
            "  Windows: https://ffmpeg.org/download.html"
        )


def convert_opus_to_wav(input_path: Path, output_path: Path, overwrite: bool = False):
    """Convert a single .opus file to .wav using ffmpeg."""
    if output_path.exists() and not overwrite:
        print(f"Skipping (already exists): {output_path}")
        return False

    cmd = [
        "ffmpeg",
        "-y" if overwrite else "-n",
        "-i", str(input_path),
        "-acodec", "pcm_s16le",   # 16-bit PCM
        "-ar", "48000",           # 48 kHz sample rate (opus native)
        "-ac", "2",               # stereo (adjust if needed)
        str(output_path),
    ]

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        print(f"Converted: {input_path} -> {output_path}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Failed to convert {input_path}:\n{e.stderr.decode()}", file=sys.stderr)
        return False


def main():
    parser = argparse.ArgumentParser(description="Convert .opus files to .wav format.")
    parser.add_argument("input", help="Input .opus file or directory containing .opus files")
    parser.add_argument("output", nargs="?", help="Output .wav file (only for single-file mode)")
    parser.add_argument("-f", "--force", action="store_true", help="Overwrite existing output files")
    args = parser.parse_args()

    check_ffmpeg()

    input_path = Path(args.input)

    if input_path.is_dir():
        if args.output:
            parser.error("Output argument is not allowed when input is a directory.")
        opus_files = sorted(input_path.glob("*.opus"))
        if not opus_files:
            print(f"No .opus files found in {input_path}")
            return
        print(f"Found {len(opus_files)} .opus file(s).")
        for opus_file in opus_files:
            wav_file = opus_file.with_suffix(".wav")
            convert_opus_to_wav(opus_file, wav_file, overwrite=args.force)

    elif input_path.is_file():
        if args.output:
            output_path = Path(args.output)
        else:
            output_path = input_path.with_suffix(".wav")
        convert_opus_to_wav(input_path, output_path, overwrite=args.force)

    else:
        sys.exit(f"Error: {input_path} does not exist.")


if __name__ == "__main__":
    main()