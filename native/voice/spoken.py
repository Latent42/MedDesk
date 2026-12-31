"""Pronunciation helpers. Keep the original text on screen."""
import re

DIGITS = "零一二三四五六七八九"


def digits(value):
    return "".join(DIGITS[int(d)] for d in value)


def integer(value):
    if len(value) > 4 or value.startswith("0"):
        return digits(value)
    words = ""
    for i, digit in enumerate(value):
        if digit == "0":
            if not words.endswith("零"):
                words += "零"
        else:
            words += DIGITS[int(digit)] + "千百十个"[4-len(value)+i].replace("个", "")
    words = words.rstrip("零")
    return words[1:] if words.startswith("一十") else words


def spoken_chinese(text):
    def expand(m):
        whole, fraction, suffix = m.groups()
        number = digits(whole) if suffix == "年" and len(whole) == 4 else integer(whole)
        if fraction:
            number += "点" + digits(fraction)
        if suffix in ("%", "％"):
            return "百分之" + number
        return number + suffix
    return re.sub(r"([0-9]+)(?:\.([0-9]+))?([%％年]?)", expand, text)
