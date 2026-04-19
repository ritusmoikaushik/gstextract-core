import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils.text_cleaner import clean_text


class TestCleanTextUppercase:
    def test_converts_to_uppercase(self):
        assert clean_text("hello world") == "HELLO WORLD"

    def test_mixed_case(self):
        assert clean_text("Invoice No: ABC-123") == "INVOICE NO: ABC-123"


class TestCleanTextLineBreaks:
    def test_preserves_newlines(self):
        result = clean_text("line1\nline2\nline3")
        assert result == "LINE1\nLINE2\nLINE3"

    def test_preserves_multiple_newlines(self):
        result = clean_text("line1\n\nline3")
        assert result == "LINE1\n\nLINE3"


class TestCleanTextSpaces:
    def test_collapses_multiple_spaces(self):
        assert clean_text("hello    world") == "HELLO WORLD"

    def test_collapses_tabs_and_spaces(self):
        result = clean_text("hello\t  world")
        assert result == "HELLO WORLD"

    def test_strips_leading_trailing_spaces_per_line(self):
        result = clean_text("  hello  \n  world  ")
        assert result == "HELLO\nWORLD"


class TestCleanTextControlChars:
    def test_removes_null_bytes(self):
        assert clean_text("hel\x00lo") == "HELLO"

    def test_removes_bell_char(self):
        assert clean_text("hel\x07lo") == "HELLO"

    def test_removes_0x7f(self):
        assert clean_text("hel\x7flo") == "HELLO"

    def test_removes_0x80_range(self):
        assert clean_text("hel\x8flo") == "HELLO"


class TestCleanTextUnicode:
    def test_curly_quotes_to_straight(self):
        result = clean_text("\u201chello\u201d")
        assert result == '"HELLO"'

    def test_em_dash_to_hyphen(self):
        result = clean_text("hello\u2014world")
        assert result == "HELLO-WORLD"

    def test_en_dash_to_hyphen(self):
        result = clean_text("hello\u2013world")
        assert result == "HELLO-WORLD"

    def test_non_breaking_space(self):
        result = clean_text("hello\u00a0world")
        assert result == "HELLO WORLD"


class TestCleanTextCurrencyPreservation:
    def test_preserves_rupee_symbol(self):
        result = clean_text("Total: ₹1,500.00")
        assert "₹" in result

    def test_preserves_dollar_symbol(self):
        result = clean_text("Total: $500.00")
        assert "$" in result

    def test_preserves_rs(self):
        result = clean_text("Total: Rs. 1500")
        assert "RS." in result


class TestCleanTextEmpty:
    def test_empty_string(self):
        assert clean_text("") == ""

    def test_none_like(self):
        assert clean_text("") == ""
