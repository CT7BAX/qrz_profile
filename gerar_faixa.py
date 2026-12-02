#!/usr/bin/env python3
"""Gera qrz_ticker.html (faixa a rolar so com CSS, sem JavaScript) com a meteorologia de Beja.
Corre automaticamente no GitHub Actions. Dados: Open-Meteo (gratuito, sem chave).
Se a API falhar, a faixa e gerada na mesma, so com a hora (o workflow nao falha)."""
import json, sys, time, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

LAT, LON, TZ = 38.015, -7.865, "Europe/Lisbon"   # Beja
SAIDA = "qrz_ticker.html"
VELOCIDADE = 60   # segundos por volta (maior = mais lento)
RECARREGAR = 300  # segundos entre recargas automaticas da pagina (meta refresh)

WMO = {0: "Céu limpo / Clear", 1: "Pouco nublado / Mostly clear", 2: "Parcialmente nublado / Partly cloudy",
       3: "Nublado / Overcast", 45: "Nevoeiro / Fog", 48: "Nevoeiro / Fog", 51: "Chuvisco / Drizzle",
       53: "Chuvisco / Drizzle", 55: "Chuvisco / Drizzle", 61: "Chuva fraca / Light rain", 63: "Chuva / Rain",
       65: "Chuva forte / Heavy rain", 80: "Aguaceiros / Showers", 81: "Aguaceiros / Showers",
       82: "Aguaceiros fortes / Heavy showers", 95: "Trovoada / Thunderstorm", 96: "Trovoada / Thunderstorm",
       99: "Trovoada / Thunderstorm"}
DIRS = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]


def obter():
    """Devolve os dados da meteorologia ou None se a API falhar."""
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
           "&current=temperature_2m,relative_humidity_2m,surface_pressure,wind_speed_10m,wind_direction_10m,weather_code"
           "&wind_speed_unit=kmh&timezone=%s" % (LAT, LON, TZ.replace("/", "%2F")))
    erro = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(url, timeout=10) as r:
                d = json.load(r)
            if "current" in d:
                return d
            erro = d.get("reason", "sem dados")
        except Exception as e:
            erro = e
        time.sleep(3)
    print("Aviso: sem meteorologia (%s); a gerar so com a hora." % erro, file=sys.stderr)
    return None


def item(rotulo, valor):
    return '<span class="i">%s <b>%s</b></span><span class="s">&#9670;</span>' % (rotulo, valor)


def pagina(d):
    agora_utc = datetime.now(timezone.utc)
    local = agora_utc.astimezone(ZoneInfo(TZ))
    itens = [
        item("Beja &middot; Atualizado / Updated", local.strftime("%H:%M")),
        item("UTC", agora_utc.strftime("%H:%M")),
    ]
    if d:
        c = d["current"]
        temp = ("%.1f" % c["temperature_2m"]).replace(".", ",")
        vento = "%d km/h %s" % (round(c["wind_speed_10m"]), DIRS[round(c["wind_direction_10m"] / 45) % 8])
        itens += [
            item("Tempo / Weather", WMO.get(c["weather_code"], "&mdash;")),
            item("Temperatura / Temp", temp + " &deg;C"),
            item("Humidade / Humidity", "%d %%" % round(c["relative_humidity_2m"])),
            item("Vento / Wind", vento),
            item("Press&atilde;o / Pressure", "%d hPa" % round(c["surface_pressure"])),
        ]
    else:
        itens.append(item("Tempo / Weather", "indispon&iacute;vel / unavailable"))
    itens.append(item("CT7BAX", "73!"))
    itens = "".join(itens)
    return """<!DOCTYPE html>
<html lang="pt">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="%d">
<title>CT7BAX</title>
<style>
  html, body { margin:0; height:100%%; background:#0d0d0d; overflow:hidden; }
  .bar { height:100%%; box-sizing:border-box; display:flex; align-items:center; overflow:hidden;
         font:15px 'Courier New',Courier,monospace; color:#f3e6d3; }
  .t { display:inline-block; white-space:nowrap; padding-left:100%%; animation:s %ds linear infinite; }
  .bar:hover .t { animation-play-state:paused; }
  .i { padding:0 22px; }
  .i b { color:#ffd60a; font-weight:bold; }
  .s { color:#ff6a00; }
  @keyframes s { from { transform:translateX(0); } to { transform:translateX(-100%%); } }
</style>
</head>
<body>
<div class="bar"><div class="t">%s</div></div>
</body>
</html>
""" % (RECARREGAR, VELOCIDADE, itens)


if __name__ == "__main__":
    html = pagina(obter())
    with open(SAIDA, "w", encoding="utf-8") as f:
        f.write(html)
    print("Escrito", SAIDA)
