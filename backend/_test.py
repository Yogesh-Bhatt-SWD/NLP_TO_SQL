import sys
sys.path.insert(0, '.')
from nl_lexer import nl_tokenize
from nl_parser import parse_nl
from semantic import validate
from sql_generator import generate_sql
from sql_lexer import sql_tokenize
from sql_parser import parse_sql
from query_plan import build_plan

queries = [
    "show me all students where marks greater than 80",
    "get name from employees where salary >= 50000",
    "show students join orders on students.id = orders.customer_id",
    "show planets where aliens > 1",   # Should raise SemanticError
    "find name age from students where marks = 90 and department = engineering",  # compound WHERE
]

results = []
for q in queries:
    entry = {"query": q}
    try:
        nl_toks = nl_tokenize(q)
        nl_ast  = parse_nl(nl_toks)
        validate(nl_ast)
        sql     = generate_sql(nl_ast)
        sql_toks = sql_tokenize(sql)
        sql_ast  = parse_sql(sql_toks)
        plan     = build_plan(sql_ast)
        entry["sql"]  = sql
        entry["plan"] = plan
        entry["ok"]   = True
    except Exception as e:
        entry["error"] = str(e)
        entry["ok"]    = False
    results.append(entry)

for r in results:
    print("="*60)
    print("QUERY:", r["query"])
    if r["ok"]:
        print("SQL:")
        for line in r["sql"].split("\n"):
            print("  " + line)
        print("PLAN:")
        for line in r["plan"].split("\n"):
            print("  " + line)
        print("STATUS: PASS")
    else:
        print("ERROR:", r["error"])
        expected_err = "planets" in r["query"] or "aliens" in r["error"]
        status = "PASS (expected error)" if expected_err else "FAIL"
        print("STATUS:", status)
