"""
nl_lexer.py
Tokenizes raw English input into typed tokens.
Token types: KEYWORD, IDENTIFIER, OPERATOR, LITERAL
"""
import re
from dataclasses import dataclass
from typing import List

# NL keywords (order matters — longer matches first)
# NOTE: common column/table names (name, id, etc.) are intentionally excluded
# to prevent false classification. Parser handles noise words via skip lists.
NL_KEYWORDS = {
    "show", "get", "find", "select", "display",
    "all", "from", "where", "and", "or",
    "greater", "less", "than", "equal", "not",
    "join", "on", "with",
    "count", "grouped", "group", "by",
    "list", "fetch",
}

# Operator synonyms in natural language
OPERATOR_MAP = {
    ">":   ">",
    "<":   "<",
    ">=":  ">=",
    "<=":  "<=",
    "!=":  "!=",
    "=":   "=",
    "==":  "=",
}


@dataclass
class NLToken:
    type: str   # KEYWORD | IDENTIFIER | OPERATOR | LITERAL
    value: str

    def to_dict(self):
        return {"type": self.type, "value": self.value}


def nl_tokenize(text: str) -> List[NLToken]:
    """
    Tokenize English text into a list of NLTokens.
    """
    tokens: List[NLToken] = []
    # Normalise text but keep original casing for identifiers/literals
    text = text.strip()

    # Token patterns (order matters)
    token_patterns = [
        ("OPERATOR",    r">=|<=|!=|>|<|="),
        ("LITERAL",     r'"[^"]*"|\'[^\']*\'|\d+(?:\.\d+)?'),
        ("WORD",        r"[A-Za-z_][A-Za-z0-9_.]*"),
        ("SKIP",        r"[\s,;]+"),
        ("MISMATCH",    r"."),
    ]

    master_pattern = "|".join(f"(?P<{name}>{pat})" for name, pat in token_patterns)

    for m in re.finditer(master_pattern, text):
        kind = m.lastgroup
        val  = m.group()

        if kind == "SKIP":
            continue
        elif kind == "MISMATCH":
            continue
        elif kind == "OPERATOR":
            tokens.append(NLToken(type="OPERATOR", value=OPERATOR_MAP.get(val, val)))
        elif kind == "LITERAL":
            # strip surrounding quotes if present
            clean = val.strip("'\"`")
            tokens.append(NLToken(type="LITERAL", value=clean))
        elif kind == "WORD":
            lower = val.lower()
            if lower in NL_KEYWORDS:
                tokens.append(NLToken(type="KEYWORD", value=lower))
            else:
                tokens.append(NLToken(type="IDENTIFIER", value=val))

    return tokens
