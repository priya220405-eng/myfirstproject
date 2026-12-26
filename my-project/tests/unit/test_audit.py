from shiftsaver_voice_api.audit import append_audit_event


def test_audit_schema_does_not_store_phone_numbers_or_api_keys(database):
    with database.transaction() as connection:
        columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(audit_events)")
        }

    assert not any("phone" in name.lower() for name in columns)
    assert not any("key" in name.lower() for name in columns)


def test_audit_event_records_only_actor_action_target_and_outcome(database):
    with database.transaction() as connection:
        append_audit_event(
            connection,
            actor_role="administrator",
            action="create",
            staff_id=None,
            outcome="success",
        )
        row = connection.execute("SELECT * FROM audit_events").fetchone()

    assert row["actor_role"] == "administrator"
    assert row["action"] == "create"
    assert row["staff_id"] is None
    assert row["outcome"] == "success"
