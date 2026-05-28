"""
sql_parser.py
Parses SQL tokens into a SQL AST (dict-based representation).

AST structure:
{
  "type": "SELECT",
  "columns": ["*"] | ["col1", "col2"],
  "from": "table_name",
  "join": { "table": "...", "left_col": "...", "right_col": "..." } | None,
  "where": condition_node | None,
}

condition_node:
  {"type": "CONDITION", "col": "...", "op": "...", "val": "..."}
  {"type": "COMPOUND", "left": ..., "op": "AND"|"OR", "right": ...}
"""
from typing import List, Optional
from sql_lexer import SQLToken


class SQLParseError(Exception):
    pass


class SQLParser:
    def __init__(self, tokens: List[SQLToken]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Optional[SQLToken]:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def advance(self) -> SQLToken:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def expect(self, type_: str) -> SQLToken:
        tok = self.peek()
        if tok and tok.type == type_:
            return self.advance()
        got = tok.type if tok else "EOF"
        raise SQLParseError(f"Expected token type '{type_}' but got '{got}'")

    def match(self, *types) -> bool:
        tok = self.peek()
        return tok is not None and tok.type in types

    def parse(self) -> dict:
        self.expect("SELECT")

        # Column list
        columns = self._parse_column_list()

        self.expect("FROM")

        from_tok = self.expect("IDENTIFIER")
        from_table = from_tok.value

        # JOIN
        join = None
        if self.match("JOIN"):
            self.advance()
            join_table_tok = self.expect("IDENTIFIER")
            self.expect("ON")
            left_col_tok  = self.expect("IDENTIFIER")
            self.expect("OPERATOR")   # '='
            right_col_tok = self.expect("IDENTIFIER")
            join = {
                "table": join_table_tok.value,
                "left_col": left_col_tok.value,
                "right_col": right_col_tok.value,
            }

        # WHERE
        where = None
        if self.match("WHERE"):
            self.advance()
            where = self._parse_condition()

        # GROUP BY
        group_by = None
        if self.match("GROUP"):
            self.advance()          # consume GROUP
            if self.match("BY"):
                self.advance()      # consume BY
            gb_cols = []
            while self.match("IDENTIFIER"):
                gb_cols.append(self.advance().value)
                if not self.match("COMMA"):
                    break
                self.advance()      # consume comma
            group_by = gb_cols if gb_cols else None

        return {
            "type": "SELECT",
            "columns": columns,
            "from": from_table,
            "join": join,
            "where": where,
            "group_by": group_by,
        }

    def _parse_column_list(self) -> list:
        cols = []
        if self.match("STAR"):
            self.advance()
            return ["*"]
        # Handle COUNT(*) — tokenized as COUNT STAR
        if self.match("COUNT"):
            self.advance()          # consume COUNT
            # Consume optional (*)
            if self.match("STAR"):
                self.advance()
                cols.append("COUNT(*)")
            elif self.match("IDENTIFIER"):
                col = self.advance().value
                cols.append(f"COUNT({col})")
            else:
                cols.append("COUNT(*)")
            # Optional comma + more columns
            while self.match("COMMA"):
                self.advance()
                if self.match("IDENTIFIER"):
                    cols.append(self.advance().value)
            return cols if cols else ["COUNT(*)"]
        if self.match("IDENTIFIER"):
            cols.append(self.advance().value)
            while self.match("COMMA"):
                self.advance()
                if self.match("IDENTIFIER"):
                    cols.append(self.advance().value)
        return cols if cols else ["*"]

    def _parse_condition(self) -> dict:
        left = self._parse_expr()
        while self.match("AND", "OR"):
            op_tok = self.advance()
            right = self._parse_expr()
            left = {
                "type": "COMPOUND",
                "left": left,
                "op": op_tok.type,
                "right": right,
            }
        return left

    def _parse_expr(self) -> dict:
        col_tok = self.expect("IDENTIFIER")
        op_tok  = self.expect("OPERATOR")
        # Literal can be LITERAL or IDENTIFIER token
        val_tok = self.peek()
        if val_tok and val_tok.type in ("LITERAL", "IDENTIFIER"):
            self.advance()
        else:
            raise SQLParseError("Expected literal in WHERE clause")
        return {
            "type": "CONDITION",
            "col": col_tok.value,
            "op": op_tok.value,
            "val": val_tok.value,
        }


def parse_sql(tokens) -> dict:
    return SQLParser(tokens).parse()
