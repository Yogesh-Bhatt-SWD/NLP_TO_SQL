"""
main.py
Flask API that wires all compiler modules together.

Endpoints:
  POST /api/compile   {"query": "..."}  → {tokens, sql, queryPlan, rows, columns}
  GET  /api/schema                      → {tables: [...]}  (includes columns + row counts)
"""
import json
import os
import sys

from flask import Flask, request, jsonify
from flask_cors import CORS

# Make sure the backend/ directory is on the path
sys.path.insert(0, os.path.dirname(__file__))

from nl_lexer    import nl_tokenize
from nl_parser   import parse_nl, ParseError
from semantic    import validate, SemanticError, load_schema
from sql_generator import generate_sql
from sql_lexer   import sql_tokenize
from sql_parser  import parse_sql, SQLParseError
from query_plan    import build_plan
from data_executor import execute as execute_data

app = Flask(__name__)
CORS(app)  # Allow cross-origin requests from the dev frontend


# ─── POST /api/compile ────────────────────────────────────────────────────────

@app.route("/api/compile", methods=["POST"])
def compile_query():
    body = request.get_json(force=True)
    nl_input = (body.get("query") or "").strip()

    if not nl_input:
        return jsonify({"error": "Query cannot be empty."}), 400

    try:
        # ── Module 1: NL Compiler ──────────────────────────────────────────
        # Step 1 — NL Lexer
        nl_tokens = nl_tokenize(nl_input)
        if not nl_tokens:
            return jsonify({"error": "No tokens found in query."}), 400

        tokens_out = [t.to_dict() for t in nl_tokens]

        # Step 2 — NL Parser → AST
        nl_ast = parse_nl(nl_tokens)

        # Step 3 — Semantic Validation
        validate(nl_ast)

        # Step 4 — SQL Code Generation
        sql_string = generate_sql(nl_ast)

        # ── Module 2: SQL Compiler ─────────────────────────────────────────
        # Step 5 — SQL Lexer
        sql_tokens = sql_tokenize(sql_string)

        # Step 6 — SQL Parser → SQL AST
        sql_ast = parse_sql(sql_tokens)

        # Step 7 — Logical Query Plan
        query_plan = build_plan(sql_ast)

        # Step 8 — Data Execution (in-memory JSON store)
        data_result = execute_data(nl_ast)

        return jsonify({
            "tokens":    tokens_out,
            "sql":       sql_string,
            "queryPlan": query_plan,
            "columns":   data_result["columns"],
            "rows":      data_result["rows"],
        })

    except (ParseError, SQLParseError) as e:
        return jsonify({"error": f"Parse error: {e}"}), 422
    except SemanticError as e:
        return jsonify({"error": f"Semantic error: {e}"}), 422
    except Exception as e:
        return jsonify({"error": f"Internal error: {e}"}), 500


# ─── GET /api/schema ─────────────────────────────────────────────────────────

@app.route("/api/schema", methods=["GET"])
def get_schema():
    try:
        import json, os
        schema_path = os.path.join(os.path.dirname(__file__), "schema.json")
        with open(schema_path, "r") as f:
            raw = json.load(f)["tables"]

        tables = [
            {
                "name":         tname,
                "columns":      tdata["columns"],
                "rowCount":     len(tdata.get("data", [])),
                "foreignKeys":  tdata.get("foreign_keys", {}),
            }
            for tname, tdata in raw.items()
        ]
        return jsonify({"tables": tables})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─── Run ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("NL-to-SQL Compiler backend running on http://localhost:5000")
    print("Endpoints:")
    print("  POST /api/compile   {query: '...'} -> {tokens, sql, queryPlan}")
    print("  GET  /api/schema                  -> {tables: [...]}")
    app.run(host="0.0.0.0", port=5000, debug=True)
