import csv
import hashlib
import json
import re
from collections import Counter
from enum import StrEnum
from io import StringIO
from typing import Literal

from pydantic import BaseModel, Field, TypeAdapter, ValidationError, model_validator
from rapidfuzz import fuzz, process
from sqlalchemy import Connection, delete, select, update
from sqlalchemy.dialects.sqlite import insert

from docutranslate.contracts import Problem
from docutranslate.repository import new_id, now, require
from docutranslate.technical_schema import glossaries, memory, profiles, reviews, terms
from docutranslate.translation.protection import missing_technical, spans
from docutranslate.translation.terminology import (
    RULE_VERSION,
    Domain,
    Term,
    effective_terms,
    term_key,
    term_pattern,
)

MAX_TERMS = 400
MAX_TRANSFER = 2000
MAX_TEXT = 16_000
Format = Literal["csv", "json"]
_CSV_SENSITIVE = frozenset("=+-@'\t\r\n")


class Origin(StrEnum):
    MODEL = "MODEL"
    MEMORY = "MEMORY"
    HUMAN = "HUMAN"


class GlossaryInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    domain: Domain
    terms: list[Term] = Field(default_factory=list, max_length=MAX_TERMS)

    @model_validator(mode="after")
    def check_keys(self) -> "GlossaryInput":
        self.name = self.name.strip()
        if not self.name or len({term_key(item.source) for item in self.terms}) != len(
            self.terms
        ):
            raise ValueError("Provide a name and unique source terms")
        return self


class Glossary(GlossaryInput):
    id: str
    version: int


class ProfileChoice(BaseModel):
    domain: Domain | None = None
    glossary_id: str | None = Field(default=None, max_length=64)


class Profile(BaseModel):
    domain: Domain | None = None
    glossary_id: str | None = None
    glossary_version: int = 0
    model_revision: str = ""
    context_key: str | None = None
    effective_terms: list[Term] = Field(default_factory=list)


class Transfer(BaseModel):
    format: Format
    data: str = Field(max_length=4_000_000)


class MemoryInput(BaseModel):
    source: str = Field(min_length=1, max_length=MAX_TEXT)
    target: str = Field(min_length=1, max_length=MAX_TEXT)
    source_language: Literal["en"] = "en"
    target_language: Literal["vi"] = "vi"
    domain: Domain
    context_key: str = Field(pattern=r"^[a-f0-9]{64}$")
    model_revision: str = Field(min_length=1, max_length=100)
    glossary_version: int = Field(ge=0)
    kind: str = Field(min_length=1, max_length=25)
    verified: bool = False

    @model_validator(mode="after")
    def check_literals(self) -> "MemoryInput":
        if not self.source.strip() or not self.target.strip():
            raise ValueError("Source and translation must contain text")
        if self.verified and missing_technical(self.source, self.target):
            raise ValueError("Verified entries must preserve technical spans")
        return self


class Suggestion(BaseModel):
    id: str
    source: str
    target: str
    score: float
    verified: bool
    exact: bool
    context_matches: bool


class SegmentEdit(BaseModel):
    revision: int = Field(ge=0)
    translated_text: str = Field(min_length=1, max_length=MAX_TEXT)
    verify: bool = True


def read_terms(connection: Connection, glossary_id: str) -> list[Term]:
    return [
        Term.model_validate(dict(row))
        for row in connection.execute(
            select(terms)
            .where(terms.c.glossary_id == glossary_id)
            .order_by(terms.c.key)
        ).mappings()
    ]


def read_glossary(connection: Connection, identifier: str) -> Glossary:
    row = require(
        connection.execute(select(glossaries).where(glossaries.c.id == identifier))
        .mappings()
        .one_or_none()
    )
    return Glossary(**row, terms=read_terms(connection, identifier))


def save_glossary(
    connection: Connection,
    payload: GlossaryInput,
    identifier: str | None = None,
) -> Glossary:
    if identifier is None:
        identifier = new_id()
        connection.execute(
            glossaries.insert().values(
                id=identifier,
                name=payload.name,
                domain=payload.domain,
                version=1,
            )
        )
    else:
        read_glossary(connection, identifier)
        connection.execute(
            update(glossaries)
            .where(glossaries.c.id == identifier)
            .values(
                name=payload.name,
                domain=payload.domain,
                version=glossaries.c.version + 1,
            )
        )
        connection.execute(delete(terms).where(terms.c.glossary_id == identifier))
    if payload.terms:
        connection.execute(
            terms.insert(),
            [
                {
                    "glossary_id": identifier,
                    "key": term_key(item.source),
                    **item.model_dump(),
                }
                for item in payload.terms
            ],
        )
    return read_glossary(connection, identifier)


def create_profile(connection: Connection, job_id: str, choice: ProfileChoice) -> None:
    glossary = (
        read_glossary(connection, choice.glossary_id) if choice.glossary_id else None
    )
    connection.execute(
        profiles.insert().values(
            job_id=job_id,
            domain=choice.domain,
            glossary_id=choice.glossary_id,
            glossary_version=glossary.version if glossary else 0,
            terms_json=json.dumps(
                [item.model_dump() for item in glossary.terms] if glossary else []
            ),
        )
    )


def profile_for(connection: Connection, job_id: str, model_revision: str) -> Profile:
    row = (
        connection.execute(select(profiles).where(profiles.c.job_id == job_id))
        .mappings()
        .first()
    )
    if row is None:
        return Profile(model_revision=model_revision)
    return Profile(
        **row,
        model_revision=model_revision,
        effective_terms=TypeAdapter(list[Term]).validate_json(row["terms_json"]),
    )


def freeze_profile(profile: Profile, domain: str) -> dict:
    effective = effective_terms(domain, profile.effective_terms)
    serialized = [item.model_dump() for item in effective]
    context = [
        RULE_VERSION,
        "en",
        "vi",
        profile.model_revision,
        domain,
        profile.glossary_id,
        profile.glossary_version,
        serialized,
    ]
    return {
        "domain": domain,
        "terms_json": json.dumps(serialized),
        "context_key": hashlib.sha256(
            json.dumps(context, sort_keys=True).encode()
        ).hexdigest(),
    }


def quality(source: str, target: str, kind: str, glossary: list[Term]) -> list[str]:
    if not target.strip():
        return ["EMPTY_TRANSLATION"]
    if kind in ("code", "formula") or kind.startswith("running_"):
        return [] if source == target else ["PROTECTED_CONTENT_MISMATCH"]
    issues = []
    if missing_technical(source, target):
        issues.append("PROTECTED_CONTENT_MISMATCH")
    expected = Counter(
        span.replacement for span in spans(source, glossary) if not span.technical
    )
    if any(
        len(re.findall(term_pattern(term), target, re.I)) < count
        for term, count in expected.items()
    ):
        issues.append("TERMINOLOGY_MISMATCH")
    numeric_literal = re.compile(r"[-+−]?\d")
    source_numbers = Counter(
        span.original for span in spans(source) if numeric_literal.match(span.original)
    )
    target_numbers = Counter(
        span.original for span in spans(target) if numeric_literal.match(span.original)
    )
    if target_numbers - source_numbers:
        issues.append("ADDED_QUANTITY")
    if len(source.strip()) >= 45 and len(target.strip()) < len(source.strip()) * 0.35:
        issues.append("POSSIBLE_OMISSION")
    if len(source.split()) >= 4 and term_key(source) == term_key(target):
        issues.append("UNCHANGED_TEXT")
    return issues


def save_review(
    connection: Connection,
    segment_id: str,
    origin: Origin,
    issues: list[str],
    revision: int = 0,
) -> None:
    values = {
        "origin": origin.value,
        "revision": revision,
        "issues_json": json.dumps(issues),
    }
    connection.execute(
        insert(reviews)
        .values(segment_id=segment_id, **values)
        .on_conflict_do_update(index_elements=[reviews.c.segment_id], set_=values)
    )


def memory_values(
    profile: Profile, source: str, target: str, kind: str, verified: bool
) -> dict:
    return {
        "domain": profile.domain,
        "context_key": profile.context_key,
        "source": source,
        "target": target,
        "kind": kind,
        "verified": verified,
        "source_language": "en",
        "target_language": "vi",
        "glossary_version": profile.glossary_version,
        "model_revision": profile.model_revision,
        "updated_at": now(),
    }


def remember(
    connection: Connection,
    profile: Profile,
    document_id: str,
    segment_id: str,
    source: str,
    target: str,
    kind: str,
    verified: bool,
) -> None:
    if not profile.context_key or max(len(source), len(target)) > MAX_TEXT:
        return
    values = memory_values(profile, source, target, kind, verified)
    connection.execute(
        insert(memory)
        .values(
            id=new_id(),
            document_id=document_id,
            segment_id=segment_id,
            **values,
        )
        .on_conflict_do_update(index_elements=[memory.c.segment_id], set_=values)
    )


def exact_target(
    connection: Connection, profile: Profile, source: str, kind: str
) -> str | None:
    if not profile.context_key:
        return None
    targets = connection.scalars(
        select(memory.c.target)
        .where(
            memory.c.context_key == profile.context_key,
            memory.c.domain == profile.domain,
            memory.c.model_revision == profile.model_revision,
            memory.c.glossary_version == profile.glossary_version,
            memory.c.source_language == "en",
            memory.c.target_language == "vi",
            memory.c.kind == kind,
            memory.c.source == source,
            memory.c.verified == 1,
        )
        .order_by(memory.c.updated_at.desc(), memory.c.id)
        .limit(10)
    )
    return next(
        (
            target
            for target in targets
            if not quality(source, target, kind, profile.effective_terms)
        ),
        None,
    )


def suggestions(
    connection: Connection, profile: Profile, source: str, kind: str
) -> list[Suggestion]:
    if not profile.domain:
        return []
    rows = (
        connection.execute(
            select(memory)
            .where(
                memory.c.domain == profile.domain,
                memory.c.source_language == "en",
                memory.c.target_language == "vi",
                memory.c.kind == kind,
            )
            .order_by(
                (memory.c.source == source).desc(),
                memory.c.verified.desc(),
                memory.c.updated_at.desc(),
            )
            .limit(300)
        )
        .mappings()
        .all()
    )
    choices = [row["source"] for row in rows]
    matches = process.extract(
        source, choices, scorer=fuzz.ratio, limit=20, score_cutoff=65
    )
    output = []
    seen = set()
    for candidate, score, index in matches:
        row = rows[index]
        key = (candidate, row["target"])
        if key in seen:
            continue
        seen.add(key)
        output.append(
            Suggestion(
                id=row["id"],
                source=candidate,
                target=row["target"],
                score=round(score, 1),
                verified=bool(row["verified"]),
                exact=candidate == source,
                context_matches=row["context_key"] == profile.context_key,
            )
        )
    return output[:5]


def _csv_read(data: str) -> list[dict]:
    rows = csv.DictReader(StringIO(data.lstrip("\ufeff")), strict=True)
    return [
        {
            key: value[1:]
            if isinstance(value, str)
            and value.startswith("'")
            and value[1:2] in _CSV_SENSITIVE
            else value
            for key, value in row.items()
        }
        for row in rows
    ]


def decode_records(transfer: Transfer, model, maximum: int = MAX_TRANSFER) -> list:
    try:
        records = (
            json.loads(transfer.data)
            if transfer.format == "json"
            else _csv_read(transfer.data)
        )
        if not isinstance(records, list) or len(records) > maximum:
            raise ValueError
        return TypeAdapter(list[model]).validate_python(records)
    except (ValidationError, ValueError, TypeError, csv.Error):
        raise Problem(422, "INVALID_TRANSFER") from None


def encode_records(records: list[dict], format: Format) -> str:
    if format == "json":
        return json.dumps(records, ensure_ascii=False, indent=2)
    if not records:
        return ""
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(records[0]))
    writer.writeheader()
    writer.writerows(
        {
            key: f"'{value}"
            if isinstance(value, str) and value[:1] in _CSV_SENSITIVE
            else value
            for key, value in record.items()
        }
        for record in records
    )
    return stream.getvalue()
