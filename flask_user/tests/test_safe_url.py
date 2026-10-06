"""make_safe_url must never produce an off-site redirect (PYSEC-2021-337)."""

import pytest


def test_keeps_local_path_query_and_fragment(app):
    make_safe = app.user_manager.make_safe_url
    assert make_safe('https://example.com:80/path1/path2?q1=v1&q2=v2#fragment') \
        == '/path1/path2?q1=v1&q2=v2#fragment'
    assert make_safe('/local/path?q=1') == '/local/path?q=1'
    assert make_safe(b'/bytes/path') == '/bytes/path'
    assert make_safe('') == '/'
    assert make_safe(None) == '/'


@pytest.mark.parametrize('unsafe', [
    '//evil.example/path',
    '////evil.example/path',
    '\\\\evil.example\\path',
    '/\\evil.example/path',
    '/%5cevil.example/path',
    '/%2F%2Fevil.example',
    'javascript:alert(1)',
    '/path\nLocation: https://evil.example',
    ' //evil.example',
])
def test_rejects_redirect_bypasses(app, unsafe):
    assert app.user_manager.make_safe_url(unsafe) == '/'
