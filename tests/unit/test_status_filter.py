import re
from utils.status import filter_and_color_log

def test_filter_and_color_log_basic():
    content = """[INFO] ok
[WARNING] warn
[ERROR] boom"""
    filtered, tags = filter_and_color_log(content, "", None, False)
    assert filtered.splitlines() == content.splitlines()
    assert (1, "INFO") in tags and (2, "WARNING") in tags and (3, "ERROR") in tags

def test_filter_and_color_log_with_filter():
    content = """[INFO] first
[WARNING] warn
[ERROR] boom"""
    filtered, tags = filter_and_color_log(content, "warn", None, False)
    assert filtered == "[WARNING] warn"
    assert tags == [(1, "WARNING"), (1, "FILT")]

def test_filter_and_color_log_level_filter():
    content = """[INFO] a
[WARNING] b
[ERROR] c"""
    filtered, tags = filter_and_color_log(content, "", ["ERROR"], False)
    assert filtered == "[ERROR] c"
    assert tags == [(1, "ERROR")]

def test_filter_and_color_log_regex():
    content = """[INFO] alpha
[INFO] beta
[WARNING] betamax"""
    filtered, tags = filter_and_color_log(content, r"beta.*", None, True)
    assert "alpha" not in filtered
    assert filtered.count("beta") == 2
    assert any(t[1] == "WARNING" for t in tags)
    assert any(t[1] == "INFO" for t in tags)
