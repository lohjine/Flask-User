def test_sql_adapter_get_user_by_id(app):
    db_manager = app.user_manager.db_manager
    user, _ = db_manager.get_user_and_user_email_by_email('member@example.com')

    assert db_manager.get_user_by_id(user.id).id == user.id
    assert db_manager.get_user_by_id(0) is None


def test_sql_adapter_case_insensitive_email_lookup(app):
    db_manager = app.user_manager.db_manager
    user, _ = db_manager.get_user_and_user_email_by_email('member@example.com')
    found_user, _ = db_manager.get_user_and_user_email_by_email('MEMBER@example.com')

    assert found_user.id == user.id
