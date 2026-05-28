import requests

queries = [
    'Show all students where marks > 80',
    'Get names from employees where salary >= 50000',
    'Count orders grouped by status',
]

for q in queries:
    r = requests.post('http://localhost:5000/api/compile', json={'query': q})
    d = r.json()
    print(f'Q: {q}')
    print(f'SQL: {d.get("sql")}')
    print(f'Err: {d.get("error")}')
    print()
