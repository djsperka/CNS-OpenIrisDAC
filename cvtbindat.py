"""Command-line tool for operating on binary .dat recordings made by gui.py,
or on the live data stream from OpenIrisDPI.

Usage:
    python cvtbindat.py <command> [options...]
    python cvtbindat.py -h              # list available commands
    python cvtbindat.py <command> -h    # help for one command
    python cvtbindat.py when_bits_change --live --address 127.0.0.1 --port 9003 -e 0 0  # check frame signal bit, looking for changes

Commands:
    bits [-e N] FILE BIT [BIT ...]
    bits [-e N] --live [--address A] [--port P] BIT [BIT ...]
                              List frames where any of the given bits (0-7)
                              in extra ints[N] are set (N = 0-8, default 8).
    when_bits_change [-e N] FILE BIT [BIT ...]
    when_bits_change [-e N] --live [--address A] [--port P] BIT [BIT ...]
                              List the first record, then each frame where any of
                              the given bits in extra ints[N] changes value
                              (same output format).

    With --live, frames are read from an OpenIrisDPI server over UDP (default
    localhost:9003) until Ctrl-C, which prints the summary line. Note that the
    live stream carries the extra ints exactly as OpenIrisDPI sends them: the DIO
    bits found in ints[8] of a .dat recording are added by gui.py, not by
    OpenIrisDPI.

Adding a new command:
    1. Write a function  cmd_<name>(args) -> int  (return 0 on success).
    2. In build_parser(), add a subparser with its arguments and
       sp.set_defaults(func=cmd_<name>).
    For a file-only command, use recorder.read_recording(path); it returns
    (header dict, numpy structured array with recorder.RECORD_DTYPE). For a command
    that also works live, reuse _add_source_bits_args() / _open_source().
"""
import argparse
import sys
import time

from recorder import read_recording

DEFAULT_INT_ELEMENT = 8   # extra.ints index holding the DIO byte (see data_pipeline.py)
N_INT_ELEMENTS = 9
DEFAULT_ADDRESS = 'localhost'
DEFAULT_PORT = 9003
LIVE_SILENCE_SEC = 2.0    # report "waiting for data" after this long without a frame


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
    """A bit number 0-7, or a comma-separated list of them."""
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


# ---------------------------------------------------------------------------
# Record sources: iterators of (frame_number, int value of the chosen element)

def _file_values(path, element):
    _, recs = read_recording(path)     # read now, so file errors surface before any output
    frames = recs['left']['frame_number'].tolist()
    vals = recs['ints'][:, element].tolist()
    return zip(frames, vals)


def _live_values(address, port, element):
    from open_iris_client import OpenIrisClient
    last_frame_time = time.monotonic()
    warned = False
    client = OpenIrisClient(server_address=address, port=port)
    # Not using `with client:` because OpenIrisClient.__exit__ prints Ctrl-C as an exception.
    client.sock.connect(client.server_address)
    try:
        while True:
            data = client.fetch_next_data()
            if data.error:
                # timeout, or an immediate error such as no server on the port
                now = time.monotonic()
                if not warned and now - last_frame_time >= LIVE_SILENCE_SEC:
                    print(f"waiting for data from {address}:{port}...", file=sys.stderr, flush=True)
                    warned = True
                time.sleep(0.05)
                continue
            last_frame_time = time.monotonic()
            warned = False
            yield int(data.left.frame_number), int(data.extra.ints[element])
    finally:
        client.sock.close()


def _open_source(args):
    """Return an iterator of (frame_number, value) for the source selected by args."""
    if args.live:
        return _live_values(args.address, args.port, args.element)
    return _file_values(args.file, args.element)


# ---------------------------------------------------------------------------
# Output

def _print_header(bits, flush=False):
    print(f"{'frame':>10} " + ' '.join(f"b{b}" for b in bits), flush=flush)


def _print_row(frame, v, bits, flush=False):
    print(f"{frame:>10} " + ' '.join(f"{(v >> b) & 1:>2}" for b in bits), flush=flush)


# ---------------------------------------------------------------------------
# Commands

def cmd_bits(args) -> int:
    bits = args.bits
    mask = sum(1 << b for b in bits)
    n = hits = 0
    source = _open_source(args)
    _print_header(bits, flush=args.live)
    try:
        for frame, v in source:
            n += 1
            if v & mask:
                hits += 1
                _print_row(frame, v, bits, flush=args.live)
    except KeyboardInterrupt:
        pass
    print(f"{hits} of {n} records had any of bits {bits} set in ints[{args.element}]")
    return 0


def cmd_when_bits_change(args) -> int:
    bits = args.bits
    mask = sum(1 << b for b in bits)
    n = changes = 0
    prev = None
    source = _open_source(args)
    _print_header(bits, flush=args.live)
    try:
        for frame, v in source:
            n += 1
            m = v & mask
            if prev is None or m != prev:
                if prev is not None:
                    changes += 1
                _print_row(frame, v, bits, flush=args.live)   # first record = starting state
                prev = m
    except KeyboardInterrupt:
        pass
    print(f"{changes} changes of bits {bits} in ints[{args.element}] in {n} records")
    return 0


# ---------------------------------------------------------------------------
# Argument parsing

def _add_source_bits_args(sp):
    # FILE is omitted with --live, and BIT is variable-length, so both are collected
    # in one positional list and split by _resolve_source_bits() after parsing.
    sp.add_argument('items', nargs='+', metavar='FILE|BIT',
                    help=".dat recording file (omit with --live), then bit numbers 0-7 "
                         "(space- or comma-separated)")
    sp.add_argument('-e', '--element', type=int_element, default=DEFAULT_INT_ELEMENT,
                    help=f"extra ints element to examine, 0-{N_INT_ELEMENTS - 1} (default {DEFAULT_INT_ELEMENT})")
    live = sp.add_argument_group('live input',
                                 "read from a running OpenIrisDPI server instead of a file "
                                 "(Ctrl-C to stop). The live ints are as sent by OpenIrisDPI; "
                                 "the DIO bits in recorded ints[8] are added by gui.py.")
    live.add_argument('--live', action='store_true', help="read live data instead of FILE")
    live.add_argument('--address', default=DEFAULT_ADDRESS,
                      help=f"OpenIrisDPI server address (default {DEFAULT_ADDRESS})")
    live.add_argument('--port', type=int, default=DEFAULT_PORT,
                      help=f"OpenIrisDPI server port (default {DEFAULT_PORT})")
    sp.set_defaults(parser=sp, resolve=_resolve_source_bits)


def _resolve_source_bits(args):
    """Split args.items into args.file (None with --live) and args.bits (flat, de-duplicated)."""
    sp = args.parser
    items = list(args.items)
    if args.live:
        args.file = None
    else:
        args.file = items.pop(0)
    if not items:
        sp.error("at least one bit number is required")
    bits = []
    for item in items:
        try:
            bits.extend(bit_list(item))
        except argparse.ArgumentTypeError as e:
            sp.error(str(e))
    args.bits = list(dict.fromkeys(bits))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog='cvtbindat',
                                description="Operations on binary .dat recordings made by gui.py, "
                                            "or on live OpenIrisDPI data")
    sub = p.add_subparsers(dest='command', required=True, metavar='command')

    usage = "%(prog)s [-h] [-e ELEMENT] (FILE | --live [--address A] [--port P]) BIT [BIT ...]"

    sp = sub.add_parser('bits', usage=usage,
                        help="list frames where any given bit in extra ints[ELEMENT] is set")
    _add_source_bits_args(sp)
    sp.set_defaults(func=cmd_bits)

    sp = sub.add_parser('when_bits_change', usage=usage,
                        help="list frames where any given bit in extra ints[ELEMENT] changes "
                             "(first record always shown)")
    _add_source_bits_args(sp)
    sp.set_defaults(func=cmd_when_bits_change)

    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if getattr(args, 'resolve', None):
        args.resolve(args)
    try:
        return args.func(args)
    except BrokenPipeError:     # e.g. piped into `head`
        return 0
    except (OSError, ValueError) as e:
        print(f"cvtbindat: error: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
