import sqlite3
import pytest
from app.services.ai.trusted_queries import resolve_query

@pytest.mark.parametrize('question', ['How many employees report directly to me?', 'Count my direct reports', 'Total number of my direct reports'])
def test_count(question):
    sql, kind = resolve_query(question, True)
    assert kind == 'count'
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE employees(id INTEGER, manager_id INTEGER)')
    db.executemany('INSERT INTO employees VALUES (?,?)', [(i, 2) for i in range(150)] + [(999, 3)])
    assert db.execute(sql, {'user_id': 2}).fetchone()[0] == 150

@pytest.mark.parametrize('question', ['Show me the employees who report directly to me.', 'List my direct reports', 'Who are my direct reports?'])
def test_list(question):
    assert resolve_query(question, True)[1] == 'reports'
    assert resolve_query(question, False) is None

@pytest.mark.parametrize('question', ['My profile', 'My leave balance', 'My leave requests', 'My tickets', 'My projects'])
def test_own(question):
    assert ':user_id' in resolve_query(question, False)[0]

def test_employee_broad_denied():
    assert resolve_query('Show all employees', False) is None
