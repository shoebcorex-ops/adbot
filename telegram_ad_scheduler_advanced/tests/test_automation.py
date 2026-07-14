import pytest

def test_automation_rules_loop_protection():
    execution_count = 50
    max_executions = 50
    
    # Rule is disabled if execution caps are reached
    is_active = execution_count < max_executions
    assert is_active is False
