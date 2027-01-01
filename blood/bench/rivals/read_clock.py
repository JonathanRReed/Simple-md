"""python3 read_clock.py start-01.mov [output directory]. Needs ffmpeg and ffprobe."""
import argparse
import csv
from pathlib import Path
import subprocess


def decode(strip, stride, scale):
    # Check the inner four pixels of every square, away from compression at the edges.
    def square(x, y):
        start = (stride*y + x)*scale
        pixels = b''.join(strip[start+i*stride:start+i*stride+4*scale] for i in range(4*scale))
        if max(pixels) <= 40:
            return 1
        if min(pixels) >= 215:
            return 0
        return None

    bits = []
    for i in range(42):
        x = 26 + 8*i
        bit = square(x, 3)
        if (bit is None or square(x, 13) != 1-bit or
                square(x+496, 3) != bit or square(x+496, 13) != 1-bit):
            return None
        bits.append(bit)
    if not bits[0] or sum(bits[1:]) % 2:
        return None
    ms = 0
    for bit in reversed(bits[1:-1]):
        ms = (ms << 1) | ((ms ^ bit) & 1)
    return ms


def dimensions(movie):
    size = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                                    '-show_entries', 'stream=width,height', '-of', 'csv=p=0', movie])
    return tuple(map(int, size.strip().split(b',')))


def frames(movie, output=None):
    width, height = dimensions(movie)
    if width < 856 or height < 40:
        raise ValueError('Movie too small for the clock')
    stride = min(width, 1712)
    args = ['ffmpeg', '-v', 'error', '-nostdin', '-xerror', '-i', movie]
    if output:
        args += ['-map', '0:v:0', '-fps_mode', 'passthrough', output/'%06d.png']
    args += ['-map', '0:v:0', '-vf', f'crop={stride}:40:0:0', '-fps_mode', 'passthrough',
             '-pix_fmt', 'gray', '-f', 'rawvideo', '-']
    with subprocess.Popen(args, stdout=subprocess.PIPE) as proc:
        while strip := proc.stdout.read(stride*40):
            if len(strip) != stride*40:
                raise ValueError('Incomplete clock strip')
            ms = decode(strip, stride, 1)
            if ms is None and stride == 1712:
                ms = decode(strip, stride, 2)
            yield ms
        if proc.wait():
            raise ValueError('Could not read movie')


def extract(movie, output):
    output.mkdir()
    with (output/'index.csv').open('w', newline='') as file:
        index = csv.writer(file)
        index.writerow(['frame', 'clock_ms', 'parity_ok'])
        for i, ms in enumerate(frames(movie, output), 1):
            index.writerow([i, ms, int(ms is not None)])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('movie', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    args = parser.parse_args()
    extract(args.movie, args.output or args.movie.with_suffix(''))
