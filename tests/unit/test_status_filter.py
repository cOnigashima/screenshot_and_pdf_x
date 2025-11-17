from utils.status import filter_and_color_log

def test_filter_and_color_log_basic():
    content = """[INFO] ok
[WARNING] warn
[ERROR] boom"""
    filtered, tags = filter_and_color_log(content, "")
    assert filtered.splitlines() == content.splitlines()
    assert (1, "INFO") in tags and (2, "WARNING") in tags and (3, "ERROR") in tags


def test_filter_and_color_log_with_filter():
    content = """[INFO] first
[WARNING] warn
[ERROR] boom"""
    filtered, tags = filter_and_color_log(content, "warn")
    assert filtered == "[WARNING] warn"
    assert tags == [(1, "WARNING"), (1, "FILT")]
