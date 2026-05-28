"""
sql_lexer.py
Re-tokenizes a generated SQL string into SQL-standard tokens.
Token types: SELECT, FROM, WHERE, JOIN, ON, AND, OR,
             IDENTIFIER, LITERAL, OPERATOR, STAR, COMMA, SEMICOLON
"""
import re
from dataclasses import dataclass
from typing import List

SQL_KEYWORDS = {
    "select", "from", "where", "join", "on",
    "and", "or", "not", "group", "by", "order",
    "having", "as", "inner", "left", "right",
    "outer", "cross", "count", "distinct",
}


@dataclass
class SQLToken:
    type: str
    value: str

    def to_dict(self):
        return {"type": self.type, "value": self.value}


def sql_tokenize(sql: str) -> List[SQLToken]:
    """Tokenize a SQL string into a list of SQLTokens."""
    tokens: List[SQLToken] = []

    token_patterns = [
        ("OPERATOR",   r">=|<=|!=|<>|>|<|="),
        ("LITERAL",    r"'[^']*'|\d+(?:\.\d+)?"),
        ("STAR",       r"\*"),
        ("COMMA",      r","),
        ("SEMICOLON",  r";"),
        ("WORD",       r"[A-Za-z_][A-Za-z0-9_.]*"),
        ("SKIP",       r"\s+"),
        ("MISMATCH",   r"."),
    ]

    master = "|".join(f"(?P<{n}>{p})" for n, p in token_patterns)

    for m in re.finditer(master, sql):
        kind = m.lastgroup
        val  = m.group()

        if kind in ("SKIP", "MISMATCH", "SEMICOLON"):
            continue
        elif kind == "STAR":
            tokens.append(SQLToken(type="STAR", value="*"))
        elif kind == "COMMA":
            tokens.append(SQLToken(type="COMMA", value=","))
        elif kind == "OPERATOR":
            tokens.append(SQLToken(type="OPERATOR", value=val))
        elif kind == "LITERAL":
            tokens.append(SQLToken(type="LITERAL", value=val.strip("'")))
        elif kind == "WORD":
            lower = val.lower()
            if lower in SQL_KEYWORDS:
                tokens.append(SQLToken(type=lower.upper(), value=lower.upper()))
            else:
                tokens.append(SQLToken(type="IDENTIFIER", value=val))

    return tokens
