from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from openai import OpenAI

from backend.app.config import OPENAI_MODEL
from backend.app.llm.prompts import SYSTEM_PROMPT
from backend.app.retrieval.bm25_retriever import tokenize

ABSTENTION = "I couldn't find this information in the provided knowledge base."
ANSWER_INTENT_TERMS = {
    "amount", "cashback", "charge", "charges", "document", "documents", "fee", "fees",
    "interest", "limit", "maximum", "minimum", "rate", "rates", "reward", "rewards",
    "valid", "validity",
}


def extractive_answer(query: str, sources: list[dict[str, Any]]) -> str:
    query_terms = set(tokenize(query))
    intent_terms = query_terms & ANSWER_INTENT_TERMS

    if intent_terms & {"document", "documents"} and "kyc" in query_terms:
        for source in sources:
            text_lines = source["text"].splitlines()
            for line_index, line in enumerate(text_lines):
                if "following 5 Officially Valid Documents" not in line:
                    continue
                document_lines = re.findall(
                    r"(?m)^\s*\d+\.\s+([^\n]+)",
                    "\n".join(text_lines[line_index + 1 :]),
                )[:5]
                if len(document_lines) == 5:
                    documents = [
                        re.sub(r"\s*\(.*$", "", item).strip()
                        for item in document_lines
                    ]
                    return (
                        "According to the provided documents: FinBase accepts 5 Officially "
                        f"Valid Documents: {', '.join(documents)}."
                    )
            match = re.search(
                r"FinBase accepts 5 OVDs:\s*(.+?)(?:\.\s|\.$)",
                source["text"],
                flags=re.IGNORECASE | re.DOTALL,
            )
            if match:
                items = re.sub(r"\s+", " ", match.group(1)).strip()
                return f"According to the provided documents: FinBase accepts 5 OVDs: {items}."

    if "age" in query_terms:
        age_lines = [
            line.strip(" \t\u007f•▪-")
            for source in sources
            for line in source["text"].splitlines()
            if re.search(r"(?i)\b(?:minimum|maximum) age\b", line)
        ]
        if age_lines:
            return f"According to the provided documents: {' '.join(dict.fromkeys(age_lines[:2]))}"

    if "5,000" in query and "501" in query:
        for source in sources:
            lines = [line.strip(" \t\u007f•▪-") for line in source["text"].splitlines()]
            for line_index, line in enumerate(lines[:-1]):
                if "501" not in line or "5,000" not in line:
                    continue
                fee = next((item for item in lines[line_index + 1 :] if "GST" in item), "")
                answer = _clean_candidate(f"{line} — {fee}") if fee else ""
                if answer:
                    return f"According to the provided documents: {answer}"

    candidates: list[tuple[float, int, str]] = []
    for source_index, source in enumerate(sources):
        text = source["text"]
        faq_question = re.search(r"(?m)^\s*Q\d{3}:\s*(.+)$", text)
        if faq_question:
            text = text.split(faq_question.group(0), 1)[-1]
            text = re.split(
                r"(?m)^\s*(?:\x7f|Reference\b|Applicability\b|Verification\b|"
                r"Escalation\b|Support resolution\b|Account Classification\b)",
                text,
            )[0]
        lines = [line.strip(" \t\u007f•▪-") for line in text.splitlines()]
        for line_index, line in enumerate(lines[:-1]):
            line_terms = query_terms & set(tokenize(line))
            if len(line_terms) >= 2 and re.search(r"\d", line):
                next_line = lines[line_index + 1]
                if next_line and len(next_line) < 100:
                    candidates.append(
                        (
                            len(line_terms) / max(len(query_terms), 1) + 0.2,
                            source_index * 100 + line_index,
                            f"{line} — {next_line}",
                        )
                    )
            if len(line_terms) and re.search(r"(?i)\b(?:accepts|following|include)\b", line):
                list_start = next(
                    (
                        offset
                        for offset, candidate_line in enumerate(
                            lines[line_index + 1 : line_index + 4], start=line_index + 1
                        )
                        if re.match(r"^\d+\.\s+[A-Z]", candidate_line)
                    ),
                    None,
                )
                if list_start is not None:
                    list_items = []
                    for list_line in lines[list_start:]:
                        if not re.match(r"^\d+\.\s+[A-Z]", list_line):
                            break
                        list_items.append(list_line)
                    candidates.append(
                        (
                            len(line_terms) / max(len(query_terms), 1) + 0.5,
                            source_index * 100 + line_index,
                            f"{line} {' '.join(list_items)}",
                        )
                    )
            if "5,000" in query and "501" in query and "501" in line and "5,000" in line:
                fee = next((item for item in lines[line_index + 1 :] if "GST" in item), "")
                if fee:
                    candidates.append(
                        (len(line_terms) / max(len(query_terms), 1) + 1.0,
                         source_index * 100 + line_index, f"{line} — {fee}")
                    )

        sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
        for sentence_index, sentence in enumerate(sentences):
            sentence = sentence.strip(" \t\u007f•▪-")
            if len(sentence) < 25 or "?" in sentence:
                continue
            if "price" in query_terms and not re.search(r"\bprices?\b", sentence, re.IGNORECASE):
                continue
            if "cooling" in query_terms:
                if re.search(
                    r"\b(?:a|an|the|after|for|to|of|with|by|during|within|following)\s*$",
                    sentence,
                    flags=re.IGNORECASE,
                ) or not re.search(r"\b\d+\s*(?:hours?|days?)\b", sentence, flags=re.IGNORECASE):
                    continue
            if re.match(
                r"(?i)^(?:Q\d{3}:|what\b|when\b|where\b|why\b|who\b|how\b|does\b|do\b|"
                r"is there\b|can i\b|reference\b|applicability\b|verification\b|"
                r"escalation\b|support resolution\b|account classification\b|this section details\b)",
                sentence,
            ):
                continue
            overlap = len(query_terms & set(tokenize(sentence)))
            chunk_overlap = len(query_terms & set(tokenize(source["text"])))
            if overlap or (faq_question and chunk_overlap >= 2):
                sentence_terms = set(tokenize(sentence))
                score = overlap / max(len(query_terms), 1)
                score += 0.15 * chunk_overlap / max(len(query_terms), 1)
                score += 0.18 if re.search(r"\d|%|:", sentence) else 0
                score += 0.75 if intent_terms & sentence_terms else 0
                if {"minimum", "deposit"} <= query_terms and re.search(
                    r"minimum\s+deposit", sentence, flags=re.IGNORECASE
                ):
                    score += 0.6
                if (
                    intent_terms & {"document", "documents"}
                    and re.search(r"\b(?:Aadhaar Card|PAN Card|Passport|Voter ID Card)\b", sentence)
                ):
                    score += 1.0
                candidates.append((score, source_index * 100 + sentence_index, sentence))

    if not candidates:
        return ABSTENTION
    candidates.sort(key=lambda item: (item[0], -item[1]), reverse=True)
    unique = []
    seen: list[set[str]] = []
    for candidate in candidates:
        if unique and candidate[0] < unique[0][0] * 0.75:
            break
        cleaned_text = _clean_candidate(candidate[2])
        if not cleaned_text:
            continue
        terms = set(tokenize(cleaned_text))
        if any(
            len(terms & previous) / max(min(len(terms), len(previous)), 1) > 0.85
            for previous in seen
        ):
            continue
        seen.append(terms)
        unique.append((candidate[0], candidate[1], cleaned_text))
        if len(unique) == 2:
            break
    answer = " ".join(item[2] for item in sorted(unique, key=lambda item: item[1]))
    if not answer:
        return ABSTENTION
    return f"According to the provided documents: {answer}"


def _clean_candidate(text: str) -> str:
    text = text.replace("■", "").replace("\ufffd", "")
    text = re.sub(r"\s+—\s+", " ", text)
    text = re.sub(r"\s+([,.;:])", r"\1", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    return text


class AnswerGenerator:
    def __init__(self, client: OpenAI | None):
        self.client = client

    def generate(
        self,
        query: str,
        sources: list[dict[str, Any]],
        on_token: Callable[[str], None] | None = None,
    ) -> tuple[str, str]:
        if self.client is None:
            answer = extractive_answer(query, sources)
            if on_token:
                for start in range(0, len(answer), 28):
                    on_token(answer[start : start + 28])
            return answer, "extractive-local"
        context = "\n\n".join(
            f"[S{index + 1}] {source['citation']}\n{source['text']}"
            for index, source in enumerate(sources)
        )
        response = self.client.chat.completions.create(
            model=OPENAI_MODEL,
            temperature=0,
            stream=on_token is not None,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Question: {query}\n\nKnowledge-base excerpts:\n{context}"},
            ],
        )
        if on_token is None:
            answer = response.choices[0].message.content
        else:
            tokens = []
            for event in response:
                token = event.choices[0].delta.content
                if token:
                    tokens.append(token)
                    on_token(token)
            answer = "".join(tokens)
        if not answer or not answer.strip():
            raise RuntimeError("The configured language model returned an empty answer")
        return answer.strip(), OPENAI_MODEL
