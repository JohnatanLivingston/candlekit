import io
import os
import shutil
import tempfile

import can

from candlekit import logfmt


def _msg(ident=0x123, data=b"\xDE\xAD", ts=1.5):
    return can.Message(arbitration_id=ident, data=data, is_extended_id=False, timestamp=ts)


def test_candump_line():
    stream = io.StringIO()
    writer = logfmt.LogWriter(fmt="candump", stream=stream, channel="can1")
    writer.write(_msg())
    assert stream.getvalue() == "(1.500000) can1 123#DEAD\n"
    assert writer.count == 1


def test_asc_header_and_line():
    stream = io.StringIO()
    writer = logfmt.LogWriter(fmt="asc", stream=stream)
    writer.write(_msg(ident=0x1A0, data=b"\x01\x02", ts=2.25))
    text = stream.getvalue()
    assert "base hex  timestamps absolute" in text
    assert "2.250000 1  1A0" in text
    assert "Rx   d 2 01 02" in text


def test_unknown_format_rejected():
    try:
        logfmt.LogWriter(fmt="blf")
    except ValueError as exc:
        assert "blf" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_open_writer_creates_file():
    root = tempfile.mkdtemp()
    try:
        target = os.path.join(root, "log.txt")
        writer = logfmt.open_writer(target, "candump")
        writer.write(_msg())
        writer.stream.close()
        with io.open(target, encoding="utf-8") as handle:
            assert "123#DEAD" in handle.read()
    finally:
        shutil.rmtree(root, ignore_errors=True)
