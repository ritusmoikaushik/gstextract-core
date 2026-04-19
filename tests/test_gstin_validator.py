import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from validator.gstin_validator import validate_gstin


class TestValidGSTIN:
    def test_known_valid_gstin_29(self):
        assert validate_gstin("29AABCU9603R1ZJ") is True

    def test_valid_gstin_state_07(self):
        assert validate_gstin("07AAACN2082N1ZA") is True

    def test_valid_gstin_state_27(self):
        assert validate_gstin("27AAPFU0939F1ZV") is True

    def test_case_insensitive(self):
        assert validate_gstin("29aabcu9603r1zj") is True


class TestInvalidGSTINLength:
    def test_too_short(self):
        assert validate_gstin("29AABCU9603R1Z") is False

    def test_too_long(self):
        assert validate_gstin("29AABCU9603R1ZJX") is False

    def test_empty(self):
        assert validate_gstin("") is False

    def test_none(self):
        assert validate_gstin(None) is False


class TestInvalidGSTINStateCode:
    def test_state_code_00(self):
        assert validate_gstin("00AABCU9603R1ZJ") is False

    def test_state_code_39(self):
        assert validate_gstin("39AABCU9603R1ZJ") is False

    def test_state_code_99(self):
        assert validate_gstin("99AABCU9603R1ZJ") is False


class TestInvalidGSTINStructure:
    def test_no_z_at_14th(self):
        assert validate_gstin("29AABCU9603R1AJ") is False

    def test_bad_pan_digits(self):
        assert validate_gstin("29AABCUXXXXR1ZJ") is False


class TestInvalidGSTINChecksum:
    def test_wrong_checksum(self):
        assert validate_gstin("29AABCU9603R1ZA") is False

    def test_wrong_checksum_2(self):
        assert validate_gstin("29AABCU9603R1ZZ") is False
