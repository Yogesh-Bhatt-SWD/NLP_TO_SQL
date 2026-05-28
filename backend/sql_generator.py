"""
sql_generator.py
Traverses the validated NL AST and emits a clean SQL string.
"""
from ast_nodes import (
    SelectNode, ConditionNode, CompoundConditionNode, JoinNode, ColumnListNode,
)


def generate_sql(node: SelectNode) -> str:
    """Return a formatted SQL string from a SelectNode AST."""
    parts = []

    # SELECT clause
    cols = ", ".join(node.columns.columns)
    parts.append(f"SELECT {cols}")

    # FROM clause
    parts.append(f"FROM {node.table.name}")

    # JOIN clause
    if node.join:
        j = node.join
        parts.append(
            f"JOIN {j.right_table.name} ON {j.left_col} = {j.right_col}"
        )

    # WHERE clause
    if node.condition:
        parts.append(f"WHERE {_emit_condition(node.condition)}")

    # GROUP BY clause
    if node.group_by:
        gb_cols = ", ".join(node.group_by.columns)
        parts.append(f"GROUP BY {gb_cols}")

    return "\n".join(parts) + ";"


def _emit_condition(cond) -> str:
    if isinstance(cond, CompoundConditionNode):
        left  = _emit_condition(cond.left)
        right = _emit_condition(cond.right)
        return f"{left} {cond.logical_op} {right}"
    elif isinstance(cond, ConditionNode):
        literal = cond.literal
        # Wrap non-numeric literals in single quotes
        if not _is_numeric(literal):
            literal = f"'{literal}'"
        return f"{cond.column} {cond.operator.value} {literal}"
    return ""


def _is_numeric(val: str) -> bool:
    try:
        float(val)
        return True
    except ValueError:
        return False
