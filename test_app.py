"""Con la app vulnerable fallan las pruebas de seguridad; con la corregida pasan todas."""
import pytest

from app import app


def pedir(texto):
    return app.test_client().get('/', query_string={'input': texto})


def test_muestra_el_texto_normal():
    resp = pedir('Hola Paula')
    assert resp.status_code == 200
    assert '<h1>Hola Paula</h1>' in resp.get_data(as_text=True)


@pytest.mark.parametrize('ataque', [
    '<script>alert("XSS")</script>',
    '<img src=x onerror=alert(1)>',
    '</h1><svg onload=alert(1)>',
])
def test_xss_no_se_ejecuta(ataque):
    html = pedir(ataque).get_data(as_text=True)
    assert ataque not in html
    assert '&lt;' in html


def test_cabeceras_de_seguridad():
    h = pedir('hola').headers
    assert 'Content-Security-Policy' in h
    assert h.get('X-Frame-Options') == 'DENY'
    assert h.get('X-Content-Type-Options') == 'nosniff'
