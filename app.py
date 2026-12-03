import os
import re

from flask import Flask, request
from markupsafe import escape
from prometheus_client import Counter, start_http_server

app = Flask(__name__)

# Métricas para Prometheus y Grafana
PETICIONES = Counter('http_requests_total', 'Peticiones HTTP', ['method', 'endpoint', 'status'])
INTENTOS_XSS = Counter('intentos_xss_total', 'Entradas que parecen un ataque XSS')
if os.environ.get('METRICS_PORT'):
    start_http_server(int(os.environ['METRICS_PORT']))

# Solo sirve para detectar y avisar. La protección real es escape()
PATRON_XSS = re.compile(r'<\s*\w+|javascript:|on\w+\s*=', re.IGNORECASE)


@app.route('/')
def index():
    user_input = request.args.get('input', '')
    if PATRON_XSS.search(user_input):
        INTENTOS_XSS.inc()
        app.logger.warning('POSIBLE XSS ip=%s entrada=%r', request.remote_addr, user_input[:100])
    # CORREGIDO (CWE-79): escape() convierte < y > en texto, el navegador ya no los ejecuta
    return f'<h1>{escape(user_input)}</h1>'


@app.after_request
def cabeceras_y_metricas(resp):
    # CORREGIDO (CWE-693 y CWE-1021): segunda barrera, en el navegador
    resp.headers['Content-Security-Policy'] = (
        "default-src 'self'; frame-ancestors 'none'; form-action 'self'; "
        "base-uri 'none'; object-src 'none'")
    resp.headers['X-Frame-Options'] = 'DENY'
    resp.headers['X-Content-Type-Options'] = 'nosniff'
    resp.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    resp.headers['Cross-Origin-Opener-Policy'] = 'same-origin'
    resp.headers['Cross-Origin-Embedder-Policy'] = 'require-corp'
    resp.headers['Cross-Origin-Resource-Policy'] = 'same-origin'
    resp.headers['Cache-Control'] = 'no-store'
    PETICIONES.labels(request.method, request.endpoint or 'desconocido', resp.status_code).inc()
    return resp


if __name__ == "__main__":
    app.run()
