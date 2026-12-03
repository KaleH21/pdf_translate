import re
import unicodedata
from collections import Counter
from typing import Literal

from pydantic import BaseModel, Field, model_validator

Domain = Literal[
    "general",
    "machine_learning",
    "deep_learning",
    "software_engineering",
    "computer_science",
    "mathematics",
    "finance",
    "engineering",
    "medical",
    "legal",
]
Mode = Literal["translate", "preserve", "bilingual"]
RULE_VERSION = "technical-v1"


class Term(BaseModel):
    source: str = Field(min_length=1, max_length=160)
    target: str = Field(default="", max_length=320)
    mode: Mode = "translate"
    verified: bool = False

    @model_validator(mode="after")
    def validate_term(self) -> "Term":
        self.source = self.source.strip()
        self.target = self.target.strip()
        if (
            not self.source
            or "\n" in self.source
            or any(ord(c) < 32 for c in self.target)
        ):
            raise ValueError("Use a single-line term")
        if self.mode != "preserve" and not self.target:
            raise ValueError("Provide a Vietnamese term")
        return self


DEFAULTS: dict[str, dict[str, str]] = {
    "general": {"technical specification": "đặc tả kỹ thuật"},
    "machine_learning": {
        "machine learning": "học máy",
        "training data": "dữ liệu huấn luyện",
        "feature vector": "vectơ đặc trưng",
        "random forest": "rừng ngẫu nhiên",
    },
    "deep_learning": {
        "deep learning": "học sâu",
        "neural network": "mạng nơ-ron",
        "backpropagation": "lan truyền ngược",
        "attention mechanism": "cơ chế chú ý",
    },
    "software_engineering": {
        "software engineering": "kỹ nghệ phần mềm",
        "source code": "mã nguồn",
        "unit test": "kiểm thử đơn vị",
        "version control": "quản lý phiên bản",
    },
    "computer_science": {
        "computer science": "khoa học máy tính",
        "data structure": "cấu trúc dữ liệu",
        "hash table": "bảng băm",
        "time complexity": "độ phức tạp thời gian",
    },
    "mathematics": {
        "linear algebra": "đại số tuyến tính",
        "eigenvalue": "trị riêng",
        "probability distribution": "phân phối xác suất",
        "integral equation": "phương trình tích phân",
    },
    "finance": {
        "cash flow": "dòng tiền",
        "interest rate": "lãi suất",
        "balance sheet": "bảng cân đối kế toán",
        "net present value": "giá trị hiện tại ròng",
    },
    "engineering": {
        "mechanical stress": "ứng suất cơ học",
        "tensile strength": "độ bền kéo",
        "heat transfer": "truyền nhiệt",
        "engineering design": "thiết kế kỹ thuật",
    },
    "medical": {
        "clinical trial": "thử nghiệm lâm sàng",
        "adverse event": "biến cố bất lợi",
        "blood pressure": "huyết áp",
        "placebo group": "nhóm giả dược",
    },
    "legal": {
        "governing law": "luật điều chỉnh",
        "legal liability": "trách nhiệm pháp lý",
        "breach of contract": "vi phạm hợp đồng",
        "intellectual property": "sở hữu trí tuệ",
    },
}


def term_key(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def term_pattern(value: str) -> str:
    return (
        r"(?<!\w)" + r"\s+".join(re.escape(word) for word in value.split()) + r"(?!\w)"
    )


def detect_domain(text: str) -> tuple[str, dict[str, int]]:
    counts = Counter()
    text = unicodedata.normalize("NFC", text[:32_000])
    for domain, glossary in DEFAULTS.items():
        if domain != "general":
            counts[domain] = sum(
                min(3, len(re.findall(term_pattern(term), text, re.I)))
                for term in glossary
            )
    ranked = counts.most_common()
    selected = ranked[0][0] if ranked[0][1] > ranked[1][1] else "general"
    return selected, dict(counts)


def effective_terms(domain: str, custom: list[Term]) -> list[Term]:
    available = DEFAULTS["general"] | DEFAULTS[domain]
    merged = {
        term_key(source): Term(source=source, target=target)
        for source, target in available.items()
    }
    merged.update({term_key(term.source): term for term in custom})
    return sorted(
        merged.values(),
        key=lambda term: (-len(term_key(term.source)), term_key(term.source)),
    )


def term_output(term: Term, original: str) -> str:
    if term.mode == "preserve":
        return original
    if term.mode == "bilingual":
        return f"{term.target} ({original})"
    return term.target
