import pytest
from orders.state_machine import ALLOWED, S, transition, InvalidTransition

def test_happy_path():
    ev, s = [], "DRAFT"
    for n in ["PENDING_PAYMENT","PAID","PROVIDER_CONFIRMED","PREPARING","FULFILLMENT_IN_PROGRESS",
              "DELIVERED","SHELTER_RECEIVED","FEEDING_REPORTED","COMPLETED"]:
        s = transition(s, n, ev, "test")
    assert s == "COMPLETED" and len(ev) == 9

def test_delivery_is_not_receipt():
    with pytest.raises(InvalidTransition):
        transition("DELIVERED", "COMPLETED", [], "test")

def test_no_skipping_payment():
    with pytest.raises(InvalidTransition):
        transition("DRAFT", "PAID", [], "test")

def test_terminal_states_locked():
    for t in ("COMPLETED","CANCELLED","REFUNDED"):
        assert ALLOWED[t] == set()

def test_all_targets_known():
    assert all(t in S for v in ALLOWED.values() for t in v) and set(ALLOWED) == set(S)
