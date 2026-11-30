"""Tests for authoritative synthetic world store and transactional idempotency."""

import pytest
from domain.synthetic_world import SyntheticWorld


def test_idempotent_appointment_reschedule():
    world = SyntheticWorld()
    key = "idem-unique-key-101"

    # First execution: executes write
    res1 = world.reschedule_appointment("APT-8801", "FRI-1400", idempotency_key=key)
    assert res1["status"] == "executed"
    assert res1["duplicate_detected"] is False
    assert world.get_appointment("APT-8801")["slot_id"] == "FRI-1400"

    # Repeated execution on same key: returns cached result without re-executing
    res2 = world.reschedule_appointment("APT-8801", "FRI-1400", idempotency_key=key)
    assert res2["status"] == "cached_success"
    assert res2["duplicate_detected"] is True
    assert res2["result"] == res1["result"]


def test_world_fingerprint_mutates_on_write():
    world = SyntheticWorld()
    fp_initial = world.get_fingerprint()

    world.reschedule_appointment("APT-8801", "THU-1100", idempotency_key="key-999")
    fp_after = world.get_fingerprint()

    assert fp_initial != fp_after
