import sqlite3
import pytest
from app.services.ai.trusted_queries import resolve_query

@pytest.mark.parametrize('broad,admin', [(True,True),(True,False),(False,False)])
def test_personal_projects(broad,admin):
    sql,kind=resolve_query('What projects am I personally assigned to?',broad,admin)
    db=sqlite3.connect(':memory:')
    db.executescript("CREATE TABLE projects(id,name,status); CREATE TABLE employee_projects(employee_id,project_id,role_on_project); INSERT INTO projects VALUES(1,'A','ONGOING'),(2,'B','ONGOING'); INSERT INTO employee_projects VALUES(3,1,'Engineer'),(4,2,'Reviewer');")
    assert kind=='own'
    assert db.execute(sql,{'user_id':3}).fetchall()==[(1,'A','ONGOING','Engineer')]

def test_report_count():
    sql,kind=resolve_query('How many direct reports do I have?',True)
    db=sqlite3.connect(':memory:')
    db.execute('CREATE TABLE employees(id,manager_id)')
    db.executemany('INSERT INTO employees VALUES (?,?)',[(i,2) for i in range(1001)]+[(1002,3)])
    assert kind=='count' and db.execute(sql,{'user_id':2}).fetchone()==(1001,)

def test_python_count():
    sql,kind=resolve_query('How many employees have Python skills?',True,True)
    db=sqlite3.connect(':memory:')
    db.executescript("CREATE TABLE skills(id,name); CREATE TABLE employee_skills(employee_id,skill_id); INSERT INTO skills VALUES(1,'Python'),(2,'Java'); INSERT INTO employee_skills VALUES(1,1),(1,1),(2,1),(3,2);")
    assert kind=='skill_count' and db.execute(sql).fetchone()==(2,)
    assert resolve_query('How many employees have Python skills?',False) is None
    assert resolve_query('How many employees have Python skills?',True,False) is None

def test_ongoing():
    sql,kind=resolve_query('List ongoing projects',True,True)
    db=sqlite3.connect(':memory:')
    db.executescript("CREATE TABLE projects(id,name,status); INSERT INTO projects VALUES(1,'A','ONGOING'),(2,'B','COMPLETED');")
    assert db.execute(sql).fetchall()==[(1,'A','ONGOING')]
