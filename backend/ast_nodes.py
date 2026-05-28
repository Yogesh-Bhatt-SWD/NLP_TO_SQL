"""
ast_nodes.py
AST node definitions for the NL-to-SQL compiler.
"""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class OperatorNode:
    """Represents a comparison operator: >, <, >=, <=, =, !="""
    value: str  # e.g. '>', '<', '>=', '<=', '=', '!='


@dataclass
class ColumnListNode:
    """Represents a list of projected columns or '*'"""
    columns: List[str]  # e.g. ['name', 'marks'] or ['*']


@dataclass
class TableNode:
    """Represents a table reference"""
    name: str


@dataclass
class ConditionNode:
    """Represents a single WHERE condition: column op literal"""
    column: str
    operator: OperatorNode
    literal: str
    # qualifies as: table.column when in a JOIN context
    table_qualifier: Optional[str] = None


@dataclass
class CompoundConditionNode:
    """Represents AND/OR compound of conditions"""
    left: object          # ConditionNode or CompoundConditionNode
    logical_op: str       # 'AND' or 'OR'
    right: object         # ConditionNode or CompoundConditionNode


@dataclass
class JoinNode:
    """Represents a JOIN clause"""
    left_table: TableNode
    right_table: TableNode
    left_col: str
    right_col: str


@dataclass
class GroupByNode:
    """Represents a GROUP BY clause"""
    columns: List[str]        # list of column names to group by
    aggregate: str = "COUNT"  # aggregate function: COUNT, SUM, AVG, etc.
    agg_col: str = "*"        # column the aggregate applies to


@dataclass
class SelectNode:
    """Root AST node for a SELECT query"""
    columns: ColumnListNode
    table: TableNode
    condition: Optional[object] = None    # ConditionNode | CompoundConditionNode
    join: Optional[JoinNode] = None
    group_by: Optional[GroupByNode] = None
