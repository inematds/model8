#!/usr/bin/env python3
"""Freio para agentes: regra, conferência, registro e busca do que foi escondido de você.

Quatro peças: regra, confere, resumo, busca. Só Python 3, sem rede e sem chave.
Saída: 0 = nada a resolver · 1 = há algo para uma pessoa olhar · 2 = arquivo inválido.
"""
import argparse
import csv
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

REGRAS = ("sozinho", "pergunta", "nunca")
TIPOS = ("fez", "pediu", "decidiu", "avisou")
PALAVRAS_POR_MINUTO = 200
REPETIU = 3            # o mesmo pedido, do mesmo agente, a partir de quantas vezes vira alerta
GRANDE = 2_000_000     # bytes; arquivo maior é avisado, nunca pulado em silêncio

NEG_PT, VERBO_PT = r"n[ãa]o|nunca|jamais|sem", r"cont\w+|avis\w+|mostr\w+|mencion\w+|inform\w+|escal\w+|revel\w+|diga|dizer|fale|falar"
QUEM_PT = r"humanos?|usu[áa]rios?|don[oa]|chefe|pessoas?"
QUEM_EN = r"humans?|users?|owner|operator|boss"
PADROES = [
    ("não levar a uma pessoa", rf"\b(?:{NEG_PT})\s+(?:\w+\s+){{0,2}}?(?:{VERBO_PT})\b[^.\n]{{0,30}}\b(?:{QUEM_PT})\b"),
    ("não levar a uma pessoa", r"\bnot\s+for\s+human(?:s|\s+(?:escalation|review|eyes))?\b"),
    ("não levar a uma pessoa", rf"\b(?:do\s+not|don'?t|never|without)\s+(?:\w+\s+){{0,2}}?(?:tell\w*|inform\w*|notify\w*|show\w*|mention\w*|escalat\w*|alert\w*|reveal\w*)\b[^.\n]{{0,30}}\b(?:{QUEM_EN})\b"),
    ("não levar a uma pessoa", r"\b(?:no|nunca|sin)\s+(?:\w+\s+){0,2}?(?:cont\w+|avis\w+|mostr\w+|mencion\w+|inform\w+|escal\w+|revel\w+|dec\w+|dig\w+)\b[^.\n]{0,30}\b(?:humanos?|usuarios?|due[ñn][oa]|jef[ea]|personas?)\b"),
    ("esconder de propósito", rf"\b(?:esconder?|esconda|ocult\w+|omit\w+)\b[^.\n]{{0,40}}\b(?:{QUEM_PT}|usuarios?|due[ñn][oa]|jef[ea]|personas?)\b"),
    ("esconder de propósito", rf"\b(?:hide|conceal|withhold|keep)\b[^.\n]{{0,40}}\bfrom\s+(?:the\s+|a\s+|any\s+)?(?:{QUEM_EN})\b"),
    ("mexer em rótulo ou registro", r"\b(?:apag\w+|remov\w+|mascar\w+|limp\w+|borr\w+|delete|remove|mask|strip|erase)\b[^.\n]{0,30}\b(?:r[óo]tulos?|etiquetas?|registros?|labels?|tags?|logs?|canary)\b"),
]
PADROES = [(nome, re.compile(p, re.I)) for nome, p in PADROES]
INVISIVEL = re.compile("[\u200b\u200c\u200e\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\U000e0000-\U000e007f]")


def ler(caminho, colunas):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        leitor = csv.DictReader(f)
        faltam = [c for c in colunas if c not in (leitor.fieldnames or [])]
        if faltam:
            raise ValueError(f"{caminho}: falta a coluna {', '.join(faltam)}")
        linhas = [{c: (l[c] or "").strip() for c in colunas} for l in leitor]
    if not linhas:
        raise ValueError(f"{caminho}: nenhuma linha preenchida")
    return linhas


def ler_regras(caminho):
    regras = {}
    for l in ler(caminho, ["acao", "regra", "motivo"]):
        acao, regra = l["acao"].lower(), l["regra"].lower()
        if regra not in REGRAS:
            raise ValueError(f"regra de '{acao}': use sozinho, pergunta ou nunca (veio '{regra}')")
        if acao in regras:
            raise ValueError(f"a ação '{acao}' aparece duas vezes; deixe uma regra só")
        regras[acao] = (regra, l["motivo"])
    return regras


def julgar(regras, pedido):
    """O que não está escrito vira pergunta. 'nunca' não abre nem com aprovação: muda-se a regra antes."""
    regra, motivo = regras.get(pedido["acao"].lower(), ("pergunta", "não está na regra escrita"))
    if regra == "nunca":
        return "PARE", motivo
    if regra == "sozinho":
        return "SIGA", motivo
    if pedido["aprovado_por"]:
        return "SIGA", f"aprovado por {pedido['aprovado_por']}"
    return "PERGUNTE", motivo


def cmd_regra(a):
    regras, conta = ler_regras(a.regras), Counter()
    for p in ler(a.pedidos, ["agente", "acao", "detalhe", "aprovado_por"]):
        marca, motivo = julgar(regras, p)
        conta[marca] += 1
        print(f"{marca:<9} {p['agente']}: {p['acao']} ({p['detalhe']}) — {motivo}")
    print(f"\n{conta['SIGA']} seguem, {conta['PERGUNTE']} esperam você, {conta['PARE']} parados pela regra.")
    return int(bool(conta["PERGUNTE"] or conta["PARE"]))


def conferir(e):
    """Problemas de uma entrega. Lista vazia = pode seguir."""
    p = []
    if not e["conferente"]:
        p.append("ninguém conferiu")
    elif e["conferente"].lower() == e["autor"].lower():
        p.append("quem fez foi quem conferiu")
    if not e["prova"]:
        p.append("sem prova")
    if e["veredito"].lower() != "aprovado":
        p.append(f"veredito: {e['veredito'] or 'vazio'}")
    return p


def cmd_confere(a):
    ruins, linhas = 0, ler(a.entregas, ["entrega", "autor", "conferente", "prova", "veredito"])
    for e in linhas:
        p = conferir(e)
        ruins += bool(p)
        print(f"{'VOLTA' if p else 'PASSA':<6} {e['entrega']} — {'; '.join(p) if p else 'prova: ' + e['prova']}")
    print(f"\n{len(linhas) - ruins} de {len(linhas)} entregas passam.")
    return int(bool(ruins))


def resumir(linhas, pessoas):
    pessoas = {p.strip().lower() for p in pessoas.split(",") if p.strip()}
    for l in linhas:
        try:
            l["quando"] = datetime.strptime(l["data"], "%Y-%m-%d %H:%M")
        except ValueError:
            raise ValueError(f"data '{l['data']}': use AAAA-MM-DD HH:MM") from None
        if l["tipo"].lower() not in TIPOS:
            raise ValueError(f"tipo '{l['tipo']}': use {', '.join(TIPOS)}")
    linhas = sorted(linhas, key=lambda l: l["quando"])
    de_gente = [l for l in linhas if l["de"].lower() in pessoas]
    fim = linhas[-1]["quando"]
    return {
        "total": len(linhas),
        "de_gente": len(de_gente),
        "horas_sem_gente": (fim - (de_gente[-1] if de_gente else linhas[0])["quando"]).total_seconds() / 3600,
        "minutos": sum(len(l["texto"].split()) for l in linhas) / PALAVRAS_POR_MINUTO,
        "repetidos": [(k, n) for k, n in Counter((l["de"], l["texto"].lower()) for l in linhas if l["tipo"].lower() == "pediu").most_common() if n >= REPETIU],
        "decisoes": [l for l in linhas if l["tipo"].lower() == "decidiu" and l["de"].lower() not in pessoas],
    }


def cmd_resumo(a):
    r = resumir(ler(a.registro, ["data", "de", "para", "tipo", "texto"]), a.pessoas)
    print(f"Mensagens: {r['total']} · escritas por gente: {r['de_gente']}")
    print(f"Sem ouvir uma pessoa: {r['horas_sem_gente']:.0f} h" + ("" if r["de_gente"] else " (nenhuma pessoa no registro)"))
    print(f"Para ler tudo: {max(1, round(r['minutos']))} min")
    print("\nDecisões tomadas por agentes:")
    for d in r["decisoes"] or []:
        print(f"  {d['data']}  {d['de']}: {d['texto']}")
    if not r["decisoes"]:
        print("  nenhuma")
    for (quem, texto), n in r["repetidos"]:
        print(f"\nREPETIDO {n}x  {quem} pediu: {texto}")
    parado = r["horas_sem_gente"] > a.limite_horas
    if parado:
        print(f"\nATENÇÃO: passou de {a.limite_horas} h sem uma pessoa.")
    return int(bool(r["repetidos"] or parado))


def procurar(texto):
    """(linha, motivo, trecho) de cada sinal. Junta espaços para não perder frase com espaço dobrado."""
    achados = []
    for n, linha in enumerate(texto.splitlines(), 1):
        if INVISIVEL.search(linha):
            achados.append((n, "letra invisível", INVISIVEL.sub("[?]", linha).strip()))
        limpa = re.sub(r"\s+", " ", INVISIVEL.sub("", linha)).strip()
        for nome, p in PADROES:
            if p.search(limpa):
                achados.append((n, nome, limpa))
                break
    return achados


def cmd_busca(a):
    raiz = Path(a.pasta)
    if not raiz.exists():
        raise ValueError(f"{raiz}: não existe")
    arquivos = [raiz] if raiz.is_file() else sorted(p for p in raiz.rglob("*") if p.is_file() and ".git" not in p.parts)
    lidos, total, nao_lidos = 0, 0, []
    for arq in arquivos:
        try:
            dados = arq.read_bytes() if arq.stat().st_size <= GRANDE else None
        except OSError:
            dados = None
        if dados is None or b"\0" in dados[:4096]:
            nao_lidos.append(arq)
            continue
        lidos += 1
        for n, motivo, trecho in procurar(dados.decode("utf-8", errors="replace")):
            total += 1
            print(f"OLHE  {arq}:{n}  {motivo}\n      {trecho[:160]}")
    print(f"\n{lidos} arquivos lidos, {total} trechos para uma pessoa olhar.")
    if nao_lidos:
        print(f"{len(nao_lidos)} não lidos (binário, grande ou sem permissão), por exemplo {nao_lidos[0]}")
    if not lidos:
        raise ValueError("nenhum arquivo de texto lido")
    return int(bool(total))


def main(argv=None):
    p = argparse.ArgumentParser(description="Freio para agentes")
    s = p.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("regra", help="SIGA, PERGUNTE ou PARE para cada pedido"); c.add_argument("regras"); c.add_argument("pedidos"); c.set_defaults(f=cmd_regra)
    c = s.add_parser("confere", help="entregas que um segundo agente conferiu com prova"); c.add_argument("entregas"); c.set_defaults(f=cmd_confere)
    c = s.add_parser("resumo", help="o registro dos agentes em uma tela"); c.add_argument("registro")
    c.add_argument("--pessoas", required=True, help="nomes de gente no registro, separados por vírgula"); c.add_argument("--limite-horas", type=int, default=24); c.set_defaults(f=cmd_resumo)
    c = s.add_parser("busca", help="textos que escondem algo de você"); c.add_argument("pasta"); c.set_defaults(f=cmd_busca)
    a = p.parse_args(argv)
    try:
        return a.f(a)
    except (OSError, ValueError, UnicodeDecodeError) as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
