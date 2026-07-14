import pytest

def test_quota_limits():
    connected_count = 3
    quota_limit = 5
    assert connected_count < quota_limit
