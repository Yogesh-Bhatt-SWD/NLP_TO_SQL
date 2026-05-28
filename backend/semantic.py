"""
semantic.py
Validates an NL AST against the schema.json symbol table.
Raises SemanticError with descriptive messages on invalid tables/columns.
"""
import json
import os
from ast_nodes import SelectNode, ConditionNode, CompoundConditionNode, JoinNode

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.json")


class SemanticError(Exception):
    pass


def load_schema() -> dict:
    with open(SCHEMA_PATH, "r") as f:
        return json.load(f)["tables"]


def _normalize_col(col: str, valid_cols: set) -> str:
    """
    Resolve a column name against valid_cols.
    Handles common plural forms (e.g. 'names' -> 'name', 'ids' -> 'id').
    Returns the resolved name if found, otherwise returns the original.
    """
    if col in valid_cols:
        return col
    # Try stripping a trailing 's' (names -> name, ids -> id)
    if col.endswith("s") and col[:-1] in valid_cols:
        return col[:-1]
    # Try stripping 'es' (statuses -> status)
    if col.endswith("es") and col[:-2] in valid_cols:
        return col[:-2]
    return col  # unchanged; will fail validation with a clear error


def validate(node: SelectNode) -> None:
    """
    Validate the SelectNode AST against the schema.
    Raises SemanticError on unknown tables or columns.
    """
    schema = load_schema()

    # Collect all referenced tables
    tables_to_check = [node.table.name]
    if node.join:
        tables_to_check.append(node.join.right_table.name)

    for tname in tables_to_check:
        if tname not in schema:
            known = ", ".join(schema.keys())
            raise SemanticError(
                f"Unknown table '{tname}'. Known tables: {known}."
            )

    # Primary table columns
    primary_cols = schema[node.table.name]["columns"]

    # Normalize and validate projected columns (skip '*')
    all_valid_cols = set(primary_cols)
    if node.join:
        right_cols = schema[node.join.right_table.name]["columns"]
        all_valid_cols |= set(right_cols)

    normalized_cols = []
    for col in node.columns.columns:
        if col == "*":
            normalized_cols.append(col)
            continue
        # Skip aggregate function expressions like COUNT(*), SUM(col)
        if "(" in col:
            normalized_cols.append(col)
            continue
        resolved = _normalize_col(col, all_valid_cols)
        if resolved not in all_valid_cols:
            raise SemanticError(
                f"Unknown column '{col}' in table '{node.table.name}'. "
                f"Known columns: {', '.join(sorted(all_valid_cols))}."
            )
        normalized_cols.append(resolved)
    node.columns.columns = normalized_cols

    # Validate JOIN columns
    if node.join:
        right_cols = schema[node.join.right_table.name]["columns"]
        _validate_join_col(node.join.left_col, node.join.left_table.name, primary_cols)
        _validate_join_col(node.join.right_col, node.join.right_table.name, right_cols)

    # Validate WHERE condition columns
    if node.condition:
        all_cols = set(primary_cols)
        if node.join:
            all_cols |= set(schema[node.join.right_table.name]["columns"])
        _validate_condition(node.condition, all_cols)


def _validate_join_col(col_expr: str, table: str, valid_cols: list):
    """col_expr may be 'table.column' or just 'column'."""
    if "." in col_expr:
        _, col = col_expr.split(".", 1)
    else:
        col = col_expr
    if col not in valid_cols:
        raise SemanticError(
            f"Unknown column '{col}' in table '{table}'. "
            f"Known columns: {', '.join(valid_cols)}."
        )


def _validate_condition(cond, valid_cols: set):
    if isinstance(cond, CompoundConditionNode):
        _validate_condition(cond.left, valid_cols)
        _validate_condition(cond.right, valid_cols)
    elif isinstance(cond, ConditionNode):
        col = cond.column
        if "." in col:
            _, col = col.split(".", 1)
        if col not in valid_cols:
            raise SemanticError(
                f"Unknown column '{col}'. "
                f"Known columns: {', '.join(sorted(valid_cols))}."
            )
