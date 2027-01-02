import pytest
from app.services.ai.vector_store import PolicyVectorStore

def test_persistent_sync(tmp_path):
    pytest.importorskip('chromadb')
    chunks=[('casual sick earned leave',{'policy_id':1,'title':'Leave','category':'HR','filename':'leave.md','chunk':0})]
    store=PolicyVectorStore(tmp_path)
    assert store.sync_search(chunks,'sick leave')[0]['policy_id']==1
    reopened=PolicyVectorStore(tmp_path)
    assert reopened.collection.count()==1
    reopened.sync_search(chunks,'leave')
    assert reopened.collection.count()==1
    assert reopened.sync_search([], 'leave')==[]
    assert reopened.collection.count()==0
