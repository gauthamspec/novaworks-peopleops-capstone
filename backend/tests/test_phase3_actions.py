import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
import pytest
from app.services.ai.action_agent import run_action

@pytest.mark.parametrize('role,command,path', [
 ('MANAGER','approve leave request 12 confirm','/api/v1/leaves/requests/12/approve'),
 ('ADMIN','reject leave request 12 confirm','/api/v1/leaves/requests/12/reject'),
 ('ADMIN','create announcement title: Test\nbody: Test message\nconfirm','/api/v1/announcements'),
 ('MANAGER','assign employee 3 to project 4 role: Engineer confirm','/api/v1/employees/3/projects'),
])
def test_action(role,command,path):
    with patch('app.services.ai.action_agent.call_hrms_api',new_callable=AsyncMock) as api:
        api.return_value={'success':True}
        assert asyncio.run(run_action(SimpleNamespace(role=role),'token',command))['status']=='SUCCESS'
        assert api.await_args.args[:3]==('POST',path,'token')
        api.reset_mock()
        assert asyncio.run(run_action(SimpleNamespace(role='EMPLOYEE'),'token',command))['status']=='FORBIDDEN'
        api.assert_not_called()
        assert asyncio.run(run_action(SimpleNamespace(role=role),'token',command.rsplit('confirm',1)[0]))['status']=='NEEDS_DETAILS'
        api.assert_not_called()
