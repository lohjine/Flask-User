from passlib.hash import bcrypt


def test_password_hash_uses_explicit_bcrypt_rounds(app):
    password_hash = app.user_manager.hash_password('Password1')

    assert password_hash.startswith('$2')
    assert password_hash.split('$')[2] == '12'
    assert app.user_manager.verify_password('Password1', password_hash)


def test_password_manager_verifies_existing_bcrypt_hashes(app):
    old_hash = bcrypt.using(rounds=4).hash('Password1')

    assert app.user_manager.verify_password('Password1', old_hash)
