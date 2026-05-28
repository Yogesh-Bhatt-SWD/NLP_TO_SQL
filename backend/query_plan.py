"""
query_plan.py
Traverses the SQL AST and produces a relational algebra query plan string.

Operators used:
  σ  — Selection (WHERE)
  π  — Projection (SELECT columns)
  ⋈  — Natural / equi-join (JOIN)
"""


def build_plan(sql_ast: dict) -> str:
    """Return a pretty-printed relational algebra plan tree as a string."""
    lines = []
    _build(sql_ast, lines, indent=0)
    return "\n".join(lines)


def _build(ast: dict, lines: list, indent: int):
    pad = "    " * indent

    cols = ", ".join(ast["columns"])
    # π — Projection
    lines.append(f"{pad}π {cols}")

    inner_pad = pad + "└── "

    if ast.get("group_by"):
        # γ — Grouping / Aggregation
        gb = ", ".join(ast["group_by"])
        lines.append(f"{inner_pad}γ GROUP BY {gb}")
        inner_pad = pad + "    └── "

    if ast.get("where"):
        # σ — Selection
        cond_str = _fmt_condition(ast["where"])
        lines.append(f"{inner_pad}σ {cond_str}")
        deep_pad = pad + "    " + "    └── "
    else:
        deep_pad = inner_pad

    if ast.get("join"):
        j = ast["join"]
        # ⋈ — Join
        lines.append(f"{deep_pad}⋈  {j['left_col']} = {j['right_col']}")
        join_pad = deep_pad + "    ├── "
        join_rpad = deep_pad + "    └── "
        lines.append(f"{join_pad}{ast['from']}")
        lines.append(f"{join_rpad}{j['table']}")
    else:
        # Leaf table
        lines.append(f"{deep_pad}{ast['from']}")


def _fmt_condition(cond: dict) -> str:
    if cond["type"] == "CONDITION":
        return f"{cond['col']} {cond['op']} {cond['val']}"
    elif cond["type"] == "COMPOUND":
        left  = _fmt_condition(cond["left"])
        right = _fmt_condition(cond["right"])
        return f"({left} {cond['op']} {right})"
    return ""
