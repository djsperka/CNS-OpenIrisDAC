"""Command-line tool for operating on binary .dat recordings made by gui.py.

Usage:
    python cvtbindat.py <command> [options...]
    python cvtbindat.py -h              # list available commands
    python cvtbindat.py <command> -h    # help for one command

Commands:
    bits [-e N] FILE BIT [BIT ...]
                              List frames where any of the given bits (0-7)
                              in extra ints[N] are set (N = 0-8, default 8).
    when_bits_change [-e N] FILE BIT [BIT ...]
                              List the first record, then each frame where any of
                              the given bits in extra ints[N] changes value
                              (same output format).

Adding a new command:
    1. Write a function  cmd_<name>(args) -> int  (return 0 on success).
    2. In build_parser(), add a subparser with its arguments and
       sp.set_defaults(func=cmd_<name>).
    Use recorder.read_recording(path) to load the file; it returns
    (header dict, numpy structured array with recorder.RECORD_DTYPE).
"""
import argparse
import sys

import numpy as np

from recorder import read_recording

DEFAULT_INT_ELEMENT = 8   # extra.ints index holding the DIO byte (see data_pipeline.py)
N_INT_ELEMENTS = 9


def int_element(text: str) -> int:
    """argparse type: an extra-ints element index 0-8."""
    try:
        e = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid element: {text!r}")
    if not 0 <= e < N_INT_ELEMENTS:
        raise argparse.ArgumentTypeError(f"element must be 0-{N_INT_ELEMENTS - 1}, got {e}")
    return e


def bit_list(text: str) -> list[int]:
    """argparse type: a bit number 0-7, or a comma-separated list of them."""
    bits = []
    for part in text.split(','):
        part = part.strip()
        if not part:
            continue
        try:
            b = int(part)
        except ValueError:
            raise argparse.ArgumentTypeError(f"invalid bit number: {part!r}")
        if not 0 <= b <= 7:
            raise argparse.ArgumentTypeError(f"bit must be 0-7, got {b}")
        bits.append(b)
    if not bits:
        raise argparse.ArgumentTypeError(f"no bit numbers in {text!r}")
    return bits


def _selected_bits(args) -> list[int]:
    """Flatten and de-duplicate args.bits, preserving order."""
    return list(dict.fromkeys(b for group in args.bits for b in group))


def _print_rows(frames, dio, bits, idx):
    """Print a header line, then frame number and 0/1 per bit for each record index in idx."""
    print(f"{'frame':>10} " + ' '.join(f"b{b}" for b in bits))
    for i in idx:
        v = int(dio[i])
        print(f"{int(frames[i]):>10} " + ' '.join(f"{(v >> b) & 1:>2}" for b in bits))


def cmd_bits(args) -> int:
    bits = _selected_bits(args)
    _, recs = read_recording(args.file)
    dio = recs['ints'][:, args.element]
    frames = recs['left']['frame_number']
    mask = sum(1 << b for b in bits)
    hits = np.nonzero(dio & mask)[0]

    _print_rows(frames, dio, bits, hits)
    print(f"{len(hits)} of {len(recs)} records had any of bits {bits} set in ints[{args.element}]")
    return 0


def cmd_when_bits_change(args) -> int:
    bits = _selected_bits(args)
    _, recs = read_recording(args.file)
    dio = recs['ints'][:, args.element]
    frames = recs['left']['frame_number']
    mask = sum(1 << b for b in bits)
    masked = dio & mask
    changes = np.nonzero(masked[1:] != masked[:-1])[0] + 1
    # always show the first record as the starting state
    idx = np.concatenate(([0], changes)) if len(recs) else changes

    _print_rows(frames, dio, bits, idx)
    print(f"{len(changes)} changes of bits {bits} in ints[{args.element}] in {len(recs)} records")
    return 0


def _add_file_bits_args(sp):
    sp.add_argument('file', help=".dat recording file")
    sp.add_argument('bits', nargs='+', type=bit_list,
                    help="bit numbers 0-7 (space- or comma-separated)")
    sp.add_argument('-e', '--element', type=int_element, default=DEFAULT_INT_ELEMENT,
                    help=f"extra ints element to examine, 0-{N_INT_ELEMENTS - 1} (default {DEFAULT_INT_ELEMENT})")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog='cvtbindat',
                                description="Operations on binary .dat recordings made by gui.py")
    sub = p.add_subparsers(dest='command', required=True, metavar='command')

    sp = sub.add_parser('bits', help="list frames where any given bit in extra ints[ELEMENT] is set")
    _add_file_bits_args(sp)
    sp.set_defaults(func=cmd_bits)

    sp = sub.add_parser('when_bits_change',
                        help="list frames where any given bit in extra ints[ELEMENT] changes "
                             "(first record always shown)")
    _add_file_bits_args(sp)
    sp.set_defaults(func=cmd_when_bits_change)

    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except BrokenPipeError:     # e.g. piped into `head`
        return 0
    except (OSError, ValueError) as e:
        print(f"cvtbindat: error: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
