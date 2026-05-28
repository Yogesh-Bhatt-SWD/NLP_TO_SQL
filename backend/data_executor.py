"""
data_executor.py
Executes a validated SelectNode AST against the embedded data in schema.json.

Supports:
  - Column projection  (π)
  - WHERE filtering    (σ)  – single and compound (AND / OR)
  - INNER JOIN         (⋈)  – equi-join on a shared key
  - GROUP BY + COUNT   (γ)
Returns a dict with keys:
  rows    – list of dicts  (each dict is one result row)
  columns – ordered list of column names for the result
"""
import json
import os
from ast_nodes import (
    SelectNode, ConditionNode, CompoundConditionNode, JoinNode, GroupByNode,
)

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.json")

# ──────────────────────────────────────────────────────────────────────────────

def _load_data() -> dict:
    """Return the full schema dict (tables → {columns, data, ...})."""
    with open(SCHEMA_PATH, "r") as f:
        return json.load(f)["tables"]


def _get_table_rows(schema: dict, table_name: str) -> list[dict]:
    """Return the list of row-dicts for *table_name*."""
    tbl = schema.get(table_name)
    if tbl is None:
        raise KeyError(f"Table '{table_name}' not found in schema data.")
    return [dict(row) for row in tbl.get("data", [])]


# ──────────────────────────── Condition evaluation ───────────────────────────

def _cast(value, ref):
    """Try to cast *value* to the same type as *ref* for comparison."""
    if isinstance(ref, (int, float)):
        try:
            return float(value)
        except (ValueError, TypeError):
            pass
    return str(value).lower() if isinstance(ref, str) else value


def _eval_condition(row: dict, cond) -> bool:
    """Recursively evaluate a ConditionNode / CompoundConditionNode against *row*."""
    if isinstance(cond, CompoundConditionNode):
        l = _eval_condition(row, cond.left)
        r = _eval_condition(row, cond.right)
        return (l and r) if cond.logical_op == "AND" else (l or r)

    if isinstance(cond, ConditionNode):
        # column may be qualified as table.column
        col = cond.column.split(".")[-1]
        raw_val = row.get(col)
        if raw_val is None:
            return False

        # Cast the literal to match the stored type
        lit = _cast(cond.literal, raw_val)
        row_val = _cast(raw_val, raw_val)

        op = cond.operator.value
        try:
            if op == "=":   return row_val == lit
            if op == "!=":  return row_val != lit
            if op == ">":   return float(row_val) >  float(lit)
            if op == ">=":  return float(row_val) >= float(lit)
            if op == "<":   return float(row_val) <  float(lit)
            if op == "<=":  return float(row_val) <= float(lit)
        except (TypeError, ValueError):
            pass
        return False

    return True


# ──────────────────────────── Projection ─────────────────────────────────────

def _project(row: dict, columns: list[str]) -> dict:
    """Project *row* onto *columns*.  '*' → return full row."""
    if columns == ["*"]:
        return dict(row)
    return {col: row.get(col) for col in columns if not col.startswith("COUNT")}


# ──────────────────────────── Main executor ───────────────────────────────────

def execute(node: SelectNode) -> dict:
    """
    Execute the validated SelectNode against schema.json data.

    Returns:
        {
          "columns": [...],   # ordered list of result-column names
          "rows":    [...],   # list of row dicts
        }
    """
    schema = _load_data()

    # 1. Load primary table
    rows = _get_table_rows(schema, node.table.name)

    # 2. INNER JOIN
    if node.join:
        j: JoinNode = node.join
        right_rows = _get_table_rows(schema, j.right_table.name)

        # Build a lookup on the right side keyed by the join column value
        left_col  = j.left_col.split(".")[-1]
        right_col = j.right_col.split(".")[-1]

        right_index: dict[str, list[dict]] = {}
        for rr in right_rows:
            key = str(rr.get(right_col))
            right_index.setdefault(key, []).append(rr)

        # Merge: for each left row find matching right rows
        merged: list[dict] = []
        for lr in rows:
            key = str(lr.get(left_col))
            for rr in right_index.get(key, []):
                # Prefix right-side columns with <table>. on collision
                combined = dict(lr)
                for k, v in rr.items():
                    if k in combined:
                        combined[f"{j.right_table.name}.{k}"] = v
                    else:
                        combined[k] = v
                merged.append(combined)
        rows = merged

    # 3. WHERE filter
    if node.condition:
        rows = [r for r in rows if _eval_condition(r, node.condition)]

    # 4. GROUP BY + COUNT
    if node.group_by:
        gb_cols = node.group_by.columns
        groups: dict[tuple, int] = {}
        for r in rows:
            key = tuple(r.get(c) for c in gb_cols)
            groups[key] = groups.get(key, 0) + 1

        result_rows = []
        for key, cnt in sorted(groups.items(), key=lambda x: -x[1]):
            row_dict = {gb_cols[i]: key[i] for i in range(len(gb_cols))}
            row_dict["COUNT(*)"] = cnt
            result_rows.append(row_dict)

        result_cols = ["COUNT(*)"] + gb_cols
        return {"columns": result_cols, "rows": result_rows}

    # 5. Column projection
    proj_cols = node.columns.columns
    result_rows = [_project(r, proj_cols) for r in rows]

    # Determine output column names
    if proj_cols == ["*"] and rows:
        result_cols = list(rows[0].keys())
    else:
        result_cols = [c for c in proj_cols if not c.startswith("COUNT")]

    return {"columns": result_cols, "rows": result_rows}
