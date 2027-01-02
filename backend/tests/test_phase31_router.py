import pytest
from app.services.ai.intent_router import classify_intent

@pytest.mark.parametrize("prompt,expected", [('assign employee 3 to project 4 role: Engineer confirm', 'HR_ACTION'), ('Assign employee 3 to project 5', 'HR_ACTION'), ('What projects am I personally assigned to?', 'SQL_QUERY'), ('List ongoing projects', 'SQL_QUERY'), ('Approve leave request 10', 'HR_ACTION'), ('Reject leave request 10 confirm', 'HR_ACTION'), ('What is the leave policy?', 'POLICY_QA'), ('Apply for sick leave', 'HR_ACTION'), ('create announcement title: Test\nbody: Message\nconfirm', 'HR_ACTION'), ('How many employees have Python skills?', 'SQL_QUERY'), ('Who is assigned to project 4?', 'SQL_QUERY'), ('hello', 'UNKNOWN')])
def test_intent(prompt, expected):
    assert classify_intent(prompt) == expected
