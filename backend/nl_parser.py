"""
nl_parser.py
LL(1) recursive descent parser over the NL token stream.
Produces an AST rooted at SelectNode.

Supported grammar:
  query       → join_stmt | select_stmt
  join_stmt   → SHOW table JOIN table ON col = col (WHERE condition)?
  select_stmt → (SHOW|GET|FIND|SELECT|DISPLAY|LIST|GIVE|FETCH) (ALL)?
                columns? (FROM)? table (WHERE condition)?
  columns     → IDENTIFIER (COMMA IDENTIFIER)* | ALL
  condition   → expr ((AND|OR) expr)*
  expr        → IDENTIFIER OPERATOR LITERAL
"""
from typing import List, Optional
from nl_lexer import NLToken
from ast_nodes import (
    SelectNode, TableNode, ColumnListNode,
    ConditionNode, OperatorNode, JoinNode, CompoundConditionNode, GroupByNode,
)


class ParseError(Exception):
    pass


class NLParser:
    def __init__(self, tokens: List[NLToken]):
        self.tokens = tokens
        self.pos = 0

    # ─── Helpers ─────────────────────────────────────────────────────────────

    def peek(self) -> Optional[NLToken]:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def advance(self) -> NLToken:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def match_keyword(self, *values) -> bool:
        tok = self.peek()
        return tok is not None and tok.type == "KEYWORD" and tok.value in values

    def match_identifier(self) -> bool:
        tok = self.peek()
        return tok is not None and tok.type == "IDENTIFIER"

    def expect_keyword(self, *values) -> NLToken:
        tok = self.peek()
        if tok and tok.type == "KEYWORD" and tok.value in values:
            return self.advance()
        got = tok.value if tok else "EOF"
        raise ParseError(f"Expected keyword {values} but got '{got}'")

    def expect_identifier(self, role="identifier") -> NLToken:
        tok = self.peek()
        if tok and tok.type == "IDENTIFIER":
            return self.advance()
        got = tok.value if tok else "EOF"
        raise ParseError(f"Expected {role} but got '{got}'")

    def skip_keywords(self, *values):
        while self.match_keyword(*values):
            self.advance()

    # Noise words that may appear as IDENTIFIER tokens (not in NL_KEYWORDS)
    _NOISE_IDS = frozenset({"me", "the", "in", "is", "are", "have", "give", "a", "an"})

    def skip_noise_ids(self):
        """Skip low-value IDENTIFIER tokens that are not real table/column refs."""
        while True:
            tok = self.peek()
            if tok and tok.type == "IDENTIFIER" and tok.value.lower() in self._NOISE_IDS:
                self.advance()
            else:
                break

    # ─── Parsing the query ────────────────────────────────────────────────────

    def parse(self) -> SelectNode:
        node = self._parse_query()
        # Remaining tokens are ignorable noise ("please", "for me", etc.)
        return node

    def _parse_query(self) -> SelectNode:
        # Detect query type by looking at all keywords
        kws = [t.value for t in self.tokens if t.type == "KEYWORD"]
        if "join" in kws:
            return self._parse_join_stmt()
        if "count" in kws:
            return self._parse_count_stmt()
        return self._parse_select_stmt()

    # ─── COUNT / GROUP BY statement ──────────────────────────────────────────

    def _parse_count_stmt(self) -> SelectNode:
        """
        Parse queries like:
          'Count orders grouped by status'
          'Count employees group by department'
        """
        # Consume 'count' action keyword
        self.skip_keywords("count", "show", "get", "find", "select", "display", "list", "fetch", "all")
        self.skip_noise_ids()

        # Table name
        table_tok = self.expect_identifier("table name")
        table = TableNode(name=table_tok.value.lower())

        # Optional WHERE before/after GROUP BY
        condition = None
        if self.match_keyword("where"):
            self.advance()
            condition = self._parse_condition()

        # Expect 'grouped by' or 'group by'
        group_by = None
        if self.match_keyword("grouped", "group"):
            self.advance()                   # consume 'grouped' or 'group'
            self.skip_keywords("by")
            self.skip_noise_ids()
            gb_cols = []
            while self.match_identifier():
                gb_col_tok = self.advance()
                gb_cols.append(gb_col_tok.value.lower())
                next_tok = self.peek()
                if next_tok is None or next_tok.type == "KEYWORD":
                    break
            group_by = GroupByNode(columns=gb_cols, aggregate="COUNT", agg_col="*")

        # SELECT clause becomes COUNT(*), group_by_col
        if group_by:
            select_cols = [f"COUNT(*)"] + group_by.columns
        else:
            select_cols = ["COUNT(*)"]

        return SelectNode(
            columns=ColumnListNode(columns=select_cols),
            table=table,
            condition=condition,
            group_by=group_by,
        )

    # ─── SELECT statement ─────────────────────────────────────────────────────

    def _parse_select_stmt(self) -> SelectNode:
        # Consume leading action keyword (show / get / find / select / …)
        self.skip_keywords(
            "show", "get", "find", "select", "display",
            "list", "fetch",
        )
        self.skip_noise_ids()   # skip 'me', 'the', etc.

        # Optional 'all'
        is_all = self.match_keyword("all")
        if is_all:
            self.advance()

        # Parse column list or detect 'from' immediately (select *)
        columns = self._parse_columns(is_all)

        # Optional 'from'
        self.skip_keywords("from", "with")
        self.skip_noise_ids()

        # Table name
        table_tok = self.expect_identifier("table name")
        table = TableNode(name=table_tok.value.lower())

        # Optional WHERE
        condition = None
        self.skip_keywords("that", "which", "having")
        if self.match_keyword("where"):
            self.advance()
            condition = self._parse_condition()

        return SelectNode(columns=columns, table=table, condition=condition)

    def _parse_columns(self, is_all: bool) -> ColumnListNode:
        """
        Returns ColumnListNode.
        If is_all was set, or next token is a keyword / 'from', return ['*'].
        Otherwise collect identifiers until a keyword appears.
        """
        if is_all:
            return ColumnListNode(columns=["*"])

        tok = self.peek()
        # If next token is a keyword, we treat columns as '*'
        if tok is None or tok.type == "KEYWORD":
            return ColumnListNode(columns=["*"])

        # Collect identifiers separated by optional commas
        cols = []
        while self.match_identifier():
            col_tok = self.advance()
            cols.append(col_tok.value.lower())
            # peek: if next is 'from' keyword or another keyword, stop
            next_tok = self.peek()
            if next_tok is None or next_tok.type == "KEYWORD":
                break

        return ColumnListNode(columns=cols if cols else ["*"])

    # ─── JOIN statement ───────────────────────────────────────────────────────

    def _parse_join_stmt(self) -> SelectNode:
        # skip leading actions and noise
        self.skip_keywords(
            "show", "get", "find", "select", "display",
            "list", "fetch", "all",
        )
        self.skip_noise_ids()

        left_tok = self.expect_identifier("left table")
        left_table = TableNode(name=left_tok.value.lower())

        self.expect_keyword("join")

        right_tok = self.expect_identifier("right table")
        right_table = TableNode(name=right_tok.value.lower())

        self.expect_keyword("on")

        # left_col = right_col  (may be table.column or just column)
        left_col_tok  = self.expect_identifier("left join column")
        left_col = left_col_tok.value.lower()

        # Expect '=' operator
        eq_tok = self.peek()
        if eq_tok and eq_tok.type == "OPERATOR" and eq_tok.value == "=":
            self.advance()
        else:
            raise ParseError("Expected '=' in JOIN ON clause")

        right_col_tok = self.expect_identifier("right join column")
        right_col = right_col_tok.value.lower()

        join = JoinNode(
            left_table=left_table,
            right_table=right_table,
            left_col=left_col,
            right_col=right_col,
        )

        # Optional WHERE
        condition = None
        if self.match_keyword("where"):
            self.advance()
            condition = self._parse_condition()

        return SelectNode(
            columns=ColumnListNode(columns=["*"]),
            table=left_table,
            condition=condition,
            join=join,
        )

    # ─── Conditions ───────────────────────────────────────────────────────────

    def _parse_condition(self) -> object:
        """Parse one or more conditions joined by AND/OR."""
        left = self._parse_expr()

        while self.match_keyword("and", "or"):
            op_tok = self.advance()
            right = self._parse_expr()
            left = CompoundConditionNode(
                left=left,
                logical_op=op_tok.value.upper(),
                right=right,
            )

        return left

    def _parse_expr(self) -> ConditionNode:
        """
        Parse a single condition: IDENTIFIER OPERATOR LITERAL
        Handles natural-language operators like 'greater than', 'less than', etc.
        """
        col_tok = self.expect_identifier("column name")
        col = col_tok.value.lower()

        op_str = self._parse_operator()

        # Literal value
        lit_tok = self.peek()
        if lit_tok is None:
            raise ParseError(f"Expected literal value after column '{col}'")
        if lit_tok.type not in ("LITERAL", "IDENTIFIER"):
            raise ParseError(f"Expected literal value but got keyword '{lit_tok.value}'")
        self.advance()
        literal = lit_tok.value

        return ConditionNode(
            column=col,
            operator=OperatorNode(value=op_str),
            literal=literal,
        )

    def _parse_operator(self) -> str:
        """
        Return the operator string, consuming tokens for both symbolic (>, >=)
        and English ('greater than', 'less than', ...) forms.
        """
        tok = self.peek()
        if tok is None:
            raise ParseError("Expected operator")

        # Symbolic operator token
        if tok.type == "OPERATOR":
            return self.advance().value

        # English operator keywords AND identifier-form words (is/are now IDENTIFIER)
        if tok.type == "KEYWORD":
            kw = tok.value
            if kw == "greater":
                self.advance()
                self.skip_keywords("than", "or")
                if self.match_keyword("equal"):
                    self.advance()
                    self.skip_keywords("to")
                    return ">="
                self.skip_keywords("to")
                return ">"
            if kw == "less":
                self.advance()
                self.skip_keywords("than", "or")
                if self.match_keyword("equal"):
                    self.advance()
                    self.skip_keywords("to")
                    return "<="
                self.skip_keywords("to")
                return "<"
            if kw == "equal":
                self.advance()
                self.skip_keywords("to")
                return "="
            if kw == "not":
                self.advance()
                self.skip_keywords("equal")
                self.skip_keywords("to")
                return "!="
        # Handle is/are as IDENTIFIER (no longer keywords)
        if tok.type == "IDENTIFIER" and tok.value.lower() in ("is", "are", "equals"):
            self.advance()
            return "="

        raise ParseError(f"Expected operator, got '{tok.value}'")


def parse_nl(tokens) -> SelectNode:
    parser = NLParser(tokens)
    return parser.parse()
