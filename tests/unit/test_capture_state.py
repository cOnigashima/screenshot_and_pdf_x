import time

from capture.state import StopFlag


def test_stop_flag_wait_returns_early():
    sf = StopFlag()

    start = time.monotonic()
    sf.stop()
    sf.wait(2.0)
    elapsed = time.monotonic() - start
    assert elapsed < 0.2

