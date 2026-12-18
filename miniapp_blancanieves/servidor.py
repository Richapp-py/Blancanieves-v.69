# -*- coding: utf-8 -*-
"""
Mini app de BlancaNieves: servidor local que pinta el análisis en una sola página.

El motor es el mismo script; aquí sólo se envuelve. Escucha sólo en 127.0.0.1,
así que no queda expuesto a la red. Sin ficheros .txt: se copia desde la pantalla.

Uso:
    python servidor.py            (abre el navegador en localhost)
"""

from __future__ import annotations

import sys
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import util
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parent
MOTOR = RAIZ.parent / "BlancaNieves_v6.9.py"
PUERTO = 8731

_especificacion = util.spec_from_file_location("motor", MOTOR)
motor = util.module_from_spec(_especificacion)
sys.modules["motor"] = motor
_salida = sys.stdout
_especificacion.loader.exec_module(motor)  # type: ignore[union-attr]
sys.stdout = _salida
motor.check_dns_paths()


def analizar(entrada: str) -> dict[str, Any]:
    """Analiza una entrada con la consola del servidor y devuelve la tarjeta."""
    salida_previa = sys.stdout
    sys.stdout = sys.__stdout__
    try:
        return _analizar(entrada)
    finally:
        sys.stdout = salida_previa


def _analizar(entrada: str) -> dict[str, Any]:
    objetivo = motor.parse_target(entrada)
    direcciones, error = motor.resolve_host(objetivo.host, objetivo.is_ip)
    if error:
        return {"error": f"No se pudo resolver {objetivo.host}: {error}"}

    publicas = [d for d in direcciones if motor.is_public(d)] or direcciones
    entorno = [motor.lookup_asn(d) for d in publicas]
    primera = entorno[0] if entorno else None
    whois = motor.whois_lookup(objetivo.host) if not objetivo.is_ip else None
    motor.CONTEXTO.whois = whois
    if primera:
        motor.CONTEXTO.pais = primera.codigo or ""
        motor.CONTEXTO.ciudad = primera.city if primera.city != "N/A" else ""
        motor.CONTEXTO.isp = primera.isp

    resultados = motor.fetch_candidates(publicas, list(motor.QUERY_FUNCTIONS), objetivo.host)
    fechas: dict[str, str] = {}
    compartidos: dict[str, str] = {}
    for nombre, resultado in resultados.items():
        direccion = nombre.rsplit("@", 1)[-1] if "@" in nombre else publicas[0]
        fechas.update(resultado.fechas())
        for dominio in resultado.domains:
            if dominio != objetivo.host:
                compartidos.setdefault(dominio, direccion)

    checked = motor.verify_all(compartidos, {})
    for candidato in checked:
        candidato.fecha = fechas.get(candidato.domain, "")
    motor.ordenar(checked, objetivo.host)
    coincidencias = [c for c in checked if c.status == motor.STATUS_MATCH]

    puerto = motor.search_port(objetivo, motor.Options())
    sondeos = motor.check_iptv(
        motor.Vistas(50, False), coincidencias, motor.probe_ports(objetivo, motor.Options()), motor.Options())
    espejos = [
        {
            "orden": c.orden,
            "dominio": c.domain,
            "fecha": c.fecha,
            "puntos": motor.score_of(sondeos.get(c.domain, motor.ProbeOutcome())),
            "etiquetas": motor.etiquetas_de(sondeos.get(c.domain, motor.ProbeOutcome()), c.domain),
        }
        for c in coincidencias
    ]
    espejos.sort(key=lambda e: (-e["puntos"], e["orden"]))

    fuentes = motor.resumen_fuentes(resultados)
    puertos = sorted({s.puerto for s in sondeos.values() if s.live and s.puerto})
    texto = motor.informe_whatsapp(
        objetivo.host, puerto, publicas[0], primera.codigo if primera else "",
        primera.isp if primera else "",
        f"{whois.registrar} · {whois.caduca[:10]}" if whois and not whois.error else "",
        fuentes, espejos)
    return {
        "host": objetivo.host,
        "puerto": puerto,
        "ip": publicas[0],
        "bandera": motor.bandera(primera.codigo) if primera else "🌍",
        "ciudad": motor.CONTEXTO.ciudad,
        "isp": motor.CONTEXTO.isp,
        "whois": f"{whois.registrar} · exp {whois.caduca[:10]}" if whois and not whois.error else "",
        "puertos": puertos,
        "fuentes": fuentes,
        "espejos": espejos,
        "texto": texto,
    }


ESTATICOS = {
    "/": ("pantalla.html", "text/html; charset=utf-8"),
    "/index.html": ("pantalla.html", "text/html; charset=utf-8"),
    "/manifiesto.webmanifest": ("manifiesto.webmanifest", "application/manifest+json; charset=utf-8"),
    "/service_worker.js": ("service_worker.js", "text/javascript; charset=utf-8"),
}
for _nombre in ("icono-192.png", "icono-512.png", "icono-maskable-512.png",
                "apple-touch-icon.png", "favicon.png", "favicon.ico"):
    ESTATICOS[f"/iconos/{_nombre}"] = (
        f"iconos/{_nombre}",
        "image/x-icon" if _nombre.endswith(".ico") else "image/png")


class Manejador(BaseHTTPRequestHandler):
    def log_message(self, formato: str, *args: object) -> None:
        pass

    def _responder(self, codigo: int, cuerpo: bytes, tipo: str) -> None:
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self) -> None:
        entrada = ESTATICOS.get(self.path.split("?")[0])
        if not entrada:
            self._responder(404, b"no encontrado", "text/plain; charset=utf-8")
            return
        ruta = RAIZ / entrada[0]
        if not ruta.is_file():
            self._responder(404, b"falta el fichero", "text/plain; charset=utf-8")
            return
        self._responder(200, ruta.read_bytes(), entrada[1])

    def do_POST(self) -> None:
        largo = int(self.headers.get("Content-Length", "0"))
        if self.path != "/api/analizar" or not largo:
            self._responder(400, b"peticion no valida", "text/plain; charset=utf-8")
            return
        try:
            datos = json.loads(self.rfile.read(largo))
            entrada = str(datos.get("entrada", "")).strip()
            if not entrada:
                raise ValueError("entrada vacía")
            if len(entrada) > 300:
                raise ValueError("entrada demasiado larga")
        except (ValueError, json.JSONDecodeError) as exc:
            self._responder(400, json.dumps({"error": str(exc)}).encode(), "application/json")
            return
        try:
            respuesta = analizar(entrada)
        except Exception as exc:  # el motor ya valida, esto es la red
            respuesta = {"error": f"Fallo del análisis: {exc}"}
        self._responder(200, json.dumps(respuesta, ensure_ascii=False).encode(), "application/json")


def abrir() -> None:
    webbrowser.open(f"http://127.0.0.1:{PUERTO}/")


if __name__ == "__main__":
    servidor = ThreadingHTTPServer(("127.0.0.1", PUERTO), Manejador)
    threading.Timer(1.0, abrir).start()
    print(f"Blancanieves v6.9 · By: ⎚-⎚ Graff")
    print(f"Escucha en http://127.0.0.1:{PUERTO}/  ·  Ctrl+C para parar")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        servidor.shutdown()
