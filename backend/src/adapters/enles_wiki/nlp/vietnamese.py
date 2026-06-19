import logging
import re
from typing import List

logger = logging.getLogger(__name__)

try:
    from unidecode import unidecode as _unidecode

    UNIDECODE_AVAILABLE = True
except ImportError:
    UNIDECODE_AVAILABLE = False
    logger.warning("unidecode not available; falling back to manual diacritics map")

try:
    from underthesea import word_tokenize as _uts_word_tokenize

    UNDERTHESEA_AVAILABLE = True
except ImportError:
    UNDERTHESEA_AVAILABLE = False
    logger.warning("underthesea not available; word segmentation disabled")

_DIACRITICS_MAP = {
    "à": "a",
    "á": "a",
    "ả": "a",
    "ã": "a",
    "ạ": "a",
    "ă": "a",
    "ằ": "a",
    "ắ": "a",
    "ẳ": "a",
    "ẵ": "a",
    "ặ": "a",
    "â": "a",
    "ầ": "a",
    "ấ": "a",
    "ẩ": "a",
    "ẫ": "a",
    "ậ": "a",
    "è": "e",
    "é": "e",
    "ẻ": "e",
    "ẽ": "e",
    "ẹ": "e",
    "ê": "e",
    "ề": "e",
    "ế": "e",
    "ể": "e",
    "ễ": "e",
    "ệ": "e",
    "ì": "i",
    "í": "i",
    "ỉ": "i",
    "ĩ": "i",
    "ị": "i",
    "ò": "o",
    "ó": "o",
    "ỏ": "o",
    "õ": "o",
    "ọ": "o",
    "ô": "o",
    "ồ": "o",
    "ố": "o",
    "ổ": "o",
    "ỗ": "o",
    "ộ": "o",
    "ơ": "o",
    "ờ": "o",
    "ớ": "o",
    "ở": "o",
    "ỡ": "o",
    "ợ": "o",
    "ù": "u",
    "ú": "u",
    "ủ": "u",
    "ũ": "u",
    "ụ": "u",
    "ư": "u",
    "ừ": "u",
    "ứ": "u",
    "ử": "u",
    "ữ": "u",
    "ự": "u",
    "ỳ": "y",
    "ý": "y",
    "ỷ": "y",
    "ỹ": "y",
    "ỵ": "y",
    "đ": "d",
    "À": "A",
    "Á": "A",
    "Ả": "A",
    "Ã": "A",
    "Ạ": "A",
    "Ă": "A",
    "Ằ": "A",
    "Ắ": "A",
    "Ẳ": "A",
    "Ẵ": "A",
    "Ặ": "A",
    "Â": "A",
    "Ầ": "A",
    "Ấ": "A",
    "Ẩ": "A",
    "Ẫ": "A",
    "Ậ": "A",
    "È": "E",
    "É": "E",
    "Ẻ": "E",
    "Ẽ": "E",
    "Ẹ": "E",
    "Ê": "E",
    "Ề": "E",
    "Ế": "E",
    "Ể": "E",
    "Ễ": "E",
    "Ệ": "E",
    "Ì": "I",
    "Í": "I",
    "Ỉ": "I",
    "Ĩ": "I",
    "Ị": "I",
    "Ò": "O",
    "Ó": "O",
    "Ỏ": "O",
    "Õ": "O",
    "Ọ": "O",
    "Ô": "O",
    "Ồ": "O",
    "Ố": "O",
    "Ổ": "O",
    "Ỗ": "O",
    "Ộ": "O",
    "Ơ": "O",
    "Ờ": "O",
    "Ớ": "O",
    "Ở": "O",
    "Ỡ": "O",
    "Ợ": "O",
    "Ù": "U",
    "Ú": "U",
    "Ủ": "U",
    "Ũ": "U",
    "Ụ": "U",
    "Ư": "U",
    "Ừ": "U",
    "Ứ": "U",
    "Ử": "U",
    "Ữ": "U",
    "Ự": "U",
    "Ỳ": "Y",
    "Ý": "Y",
    "Ỷ": "Y",
    "Ỹ": "Y",
    "Ỵ": "Y",
    "Đ": "D",
}

_VI_DIACRITIC_PATTERN = re.compile(r"[\u01a0-\u01b0\u1ea0-\u1eff]")

_VI_DETECTION_THRESHOLD = 0.3

_VI_COMMON_WORDS = frozenset(
    {
        "cua",
        "trong",
        "voi",
        "cho",
        "duoc",
        "la",
        "va",
        "cac",
        "mot",
        "nhung",
        "tu",
        "den",
        "ve",
        "khi",
        "neu",
        "thi",
        "bao",
        "nhieu",
        "cung",
        "nhu",
        "hay",
        "da",
        "dang",
        "se",
        "phai",
        "khong",
        "nen",
        "co",
        "len",
        "xuong",
        "vao",
        "ra",
        "o",
        "tai",
        "tung",
        "moi",
        "tim",
        "kiem",
        "nguoi",
        "dung",
        "nhap",
        "xuat",
        "tao",
        "sua",
        "xoa",
        "ham",
        "lop",
        "loi",
        "gia",
        "tri",
        "he",
        "thong",
        "chuc",
        "nang",
        "du",
        "lieu",
        "trang",
        "tin",
        "tac",
        "pham",
        "quyen",
        "ma",
        "hang",
        "dau",
        "cuoi",
        "phan",
        "mang",
        "file",
        "bien",
        "so",
        "hien",
        "thuc",
        "tien",
        "trinh",
        "ket",
        "noi",
        "ban",
    }
)


class VietnameseNLP:
    def strip_diacritics(self, text: str) -> str:
        if not text:
            return text
        if UNIDECODE_AVAILABLE:
            try:
                return _unidecode(text)
            except Exception as exc:
                logger.warning("unidecode failed: %s", exc)
        return "".join(_DIACRITICS_MAP.get(ch, ch) for ch in text)

    def normalize(self, text: str) -> str:
        return self.strip_diacritics(text).lower()

    def is_vietnamese(self, text: str) -> bool:
        if not text:
            return False
        if _VI_DIACRITIC_PATTERN.search(text):
            return True
        words = text.lower().split()
        if not words:
            return False
        matches = sum(
            1
            for w in words
            if w in _VI_COMMON_WORDS or self.strip_diacritics(w) in _VI_COMMON_WORDS
        )
        return (matches / len(words)) >= _VI_DETECTION_THRESHOLD

    def segment(self, text: str) -> List[str]:
        if not text:
            return []
        if UNDERTHESEA_AVAILABLE:
            try:
                tokenized = _uts_word_tokenize(text, format="text")
                return tokenized.split()
            except Exception as exc:
                logger.warning("underthesea segmentation failed: %s", exc)
        return text.split()

    def expand_variants(self, word: str) -> List[str]:
        stripped = self.strip_diacritics(word)
        if stripped != word:
            return [word, stripped]
        return [word]

    def tokenize_for_search(self, text: str) -> List[str]:
        if not text:
            return []
        tokens = self.segment(text)
        result = []
        seen = set()
        for token in tokens:
            normalized = self.normalize(token)
            for variant in (token, normalized):
                if variant and len(variant) >= 1 and variant not in seen:
                    seen.add(variant)
                    result.append(variant)
        return result
