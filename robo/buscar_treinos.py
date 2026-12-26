"""Busca os treinos no intervals.icu e grava em treinos.json.

Roda no GitHub Actions (.github/workflows/treinos.yml). A chave vem da variável
INTERVALS_API_KEY, guardada nos segredos do repositório, e nunca é impressa.
O arquivo é público: só entram os campos montados aqui, sem mapa, coordenadas,
sono ou outros dados de saúde.
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

API = os.environ.get("INTERVALS_API", "https://intervals.icu/api/v1")
ARQUIVO = Path(os.environ.get("TREINOS_JSON", Path(__file__).resolve().parent.parent / "treinos.json"))
INICIO_CICLO = date(2026, 11, 19)
JANELA_DIAS = 14  # treinos recentes são relidos, para pegar esforço e correções
BRASILIA = timezone(timedelta(hours=-3))

RITMO_FORTE = 315  # s/km (5'15): mais rápido que isso conta como tiro ou bloco
DURACAO_MINIMA = 30  # s: descarta arrancadas curtas
FRAGMENTO = 5  # s: restos de volta que o relógio cria não separam um bloco

CAMPOS = ("id,name,type,start_date_local,distance,moving_time,elapsed_time,"
          "average_heartrate,max_heartrate,icu_rpe")
CORRIDAS = {"Run", "TrailRun", "VirtualRun"}


def buscar(caminho, chave, **parametros):
    url = f"{API}{caminho}?{urllib.parse.urlencode(parametros)}"
    credencial = base64.b64encode(f"API_KEY:{chave}".encode()).decode()
    pedido = urllib.request.Request(
        url, headers={"Authorization": f"Basic {credencial}", "User-Agent": "robo-treinos"})
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        return json.load(resposta)


def ritmo(segundos, metros):
    if not segundos or not metros:
        return None
    s = round(segundos * 1000 / metros)
    return f"{s // 60}'{s % 60:02d}"


def nome_sem_local(nome, tipo):
    """O Garmin põe a cidade no nome ("Cidade - Treino", "Cidade Corrida")."""
    nome = (nome or "").strip()
    if " - " in nome:
        return nome.split(" - ", 1)[1].strip()
    padrao = re.search(r"\b(Corrida|Trilha|Caminhada|Ciclismo|Running)$", nome)
    return padrao.group(1) if padrao else nome or tipo


def segundos_de(volta):
    return volta.get("moving_time") or volta.get("elapsed_time") or 0


def montar_volta(v):
    s = segundos_de(v)
    return sem_vazios({
        "seg": s,
        "metros": round(v.get("distance") or 0),
        "ritmo": ritmo(s, v.get("distance")),
        "fc": v.get("average_heartrate"),
        "fcMax": v.get("max_heartrate"),
    })


def achar_tiros(voltas):
    """Junta voltas fortes seguidas: o relógio parte um bloco longo a cada 1 km."""
    grupos, atual = [], []
    for v in voltas:
        s, m = segundos_de(v), v.get("distance") or 0
        if s < FRAGMENTO:
            continue
        if m and s * 1000 / m <= RITMO_FORTE:
            atual.append(v)
        elif atual:
            grupos.append(atual)
            atual = []
    if atual:
        grupos.append(atual)

    tiros = []
    for g in grupos:
        s = sum(segundos_de(v) for v in g)
        if s < DURACAO_MINIMA:
            continue
        com_fc = [v for v in g if v.get("average_heartrate")]
        peso = sum(segundos_de(v) for v in com_fc)
        fc = round(sum(v["average_heartrate"] * segundos_de(v) for v in com_fc) / peso) if peso else None
        minutos = round(s / 60, 1)
        tiros.append(sem_vazios({
            "min": int(minutos) if minutos == int(minutos) else minutos,
            "ritmo": ritmo(s, sum(v["distance"] for v in g)),
            "fc": fc,
        }))
    return tiros


def sem_vazios(d):
    return {k: v for k, v in d.items() if v not in (None, "", [])}


def montar_atividade(a, voltas):
    metros, s = a.get("distance") or 0, a.get("moving_time") or a.get("elapsed_time") or 0
    corrida = a.get("type") in CORRIDAS
    return sem_vazios({
        "id": a["id"],
        "data": a["start_date_local"][:10],
        "hora": a["start_date_local"][11:16],
        "nome": nome_sem_local(a.get("name"), a.get("type")),
        "tipo": a.get("type"),
        "duracaoSeg": s,
        "distanciaKm": round(metros / 1000, 2) or None,
        "ritmo": ritmo(s, metros) if corrida else None,
        "fc": a.get("average_heartrate"),
        "fcMax": a.get("max_heartrate"),
        "rpe": a.get("icu_rpe"),
        "tiros": achar_tiros(voltas),
        "voltas": [montar_volta(v) for v in voltas],
    })


def main():
    chave = os.environ.get("INTERVALS_API_KEY", "").strip()
    if not chave:
        print("::notice::Falta o segredo INTERVALS_API_KEY no repositório. Nada foi buscado.")
        return 0

    antigo = json.loads(ARQUIVO.read_text("utf-8"))["atividades"] if ARQUIVO.exists() else []
    hoje = datetime.now(BRASILIA).date()
    desde = max(INICIO_CICLO, hoje - timedelta(days=JANELA_DIAS)) if antigo else INICIO_CICLO

    try:
        lista = buscar("/athlete/0/activities", chave, oldest=desde.isoformat(),
                       newest=(hoje + timedelta(days=1)).isoformat(), fields=CAMPOS)
        novas = []
        for a in lista:
            if not a.get("start_date_local"):
                continue
            voltas = []
            if a.get("type") in CORRIDAS:
                dados = buscar(f"/activity/{a['id']}/intervals", chave)
                voltas = sorted(dados.get("icu_intervals") or [], key=lambda v: v.get("start_index") or 0)
            novas.append(montar_atividade(a, voltas))
    except urllib.error.HTTPError as e:
        dica = " Confira a chave no segredo INTERVALS_API_KEY." if e.code in (401, 403) else ""
        print(f"::error::O intervals.icu respondeu {e.code}.{dica}")
        return 1
    except (urllib.error.URLError, TimeoutError) as e:
        print(f"::error::Sem resposta do intervals.icu ({type(e).__name__}).")
        return 1

    # Troca só o período relido; o histórico anterior fica como estava.
    atividades = [a for a in antigo if a["data"] < desde.isoformat()] + novas
    atividades.sort(key=lambda a: (a["data"], a.get("hora", "")), reverse=True)
    if atividades == antigo:
        print("Nenhum treino novo.")
        return 0

    saida = {"lidoEm": datetime.now(BRASILIA).isoformat(timespec="seconds"), "atividades": atividades}
    ARQUIVO.write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{len(novas)} atividades lidas desde {desde}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
