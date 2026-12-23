"""Inclui (ou atualiza) localidades no banco Dados/Dados-CLS-Nodeb.json, seção "localidades".

Localidade = código da ponta do circuito (ex.: "VNI - AFN") que não tem nenhuma estação no CSL.
Entrada: texto do pedido (issue) na variável de ambiente CORPO, com um bloco ```json```
contendo um objeto ou uma lista: {"codigo":"AFN","municipio":"AFONSO CLAUDIO","uf":"ES"}
Localidade que já existe no CSL é ignorada (o CSL manda). Se algo estiver errado, nada é gravado.
Imprime um resumo em Markdown (usado no comentário do pedido)."""
import json, os, re, sys, unicodedata, datetime

ARQ = os.environ.get("ARQUIVO_BANCO", "Dados/Dados-CLS-Nodeb.json")

def erro(msg):
    print(f"❌ {msg}"); sys.exit(1)

def norm(t):
    t = unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode().upper()
    return re.sub(r"\s+", " ", t).strip()

def ler_pedido(txt):
    m = re.search(r"```(?:json)?\s*(.*?)```", txt or "", re.S)
    if not m: erro("Não encontrei o bloco ```json``` com as localidades.")
    try: d = json.loads(m.group(1))
    except Exception as e: erro(f"JSON inválido: {e}")
    d = d if isinstance(d, list) else [d]
    if not d or not all(isinstance(o, dict) for o in d): erro("O bloco json precisa ter uma ou mais localidades.")
    if len(d) > 200: erro("Envie até 200 localidades por pedido.")
    return d

def main():
    pedido = ler_pedido(os.environ.get("CORPO", ""))
    linhas = open(ARQ, encoding="utf8").read().split("\n")
    banco = json.loads("\n".join(linhas))
    mun = banco["tabelas"]["municipios"]
    no_csl = {}      # código -> município da 1ª estação
    uf_do_mun = {}   # município -> UFs em que aparece no CSL
    for r in banco["csl"]["linhas"]:
        if r[4] < 0: continue
        no_csl.setdefault(r[1], mun[r[4]])
        uf_do_mun.setdefault(norm(mun[r[4]]), set()).add(r[0])

    locs = dict(banco.get("localidades", {}))
    antes = json.dumps(locs, sort_keys=True)
    resumo = []
    for o in pedido:
        c, m, uf = norm(o.get("codigo")), norm(o.get("municipio")), norm(o.get("uf"))
        if not re.fullmatch(r"[A-Z]{3,4}", c): erro("Código de localidade inválido (use 3 ou 4 letras).")
        if uf not in ("RJ", "ES"): erro(f"{c}: UF inválida (use RJ ou ES).")
        if uf not in uf_do_mun.get(m, set()): erro(f"{c}: não encontrei esse município no {uf}. Confira se o nome está completo e sem erro de digitação.")
        if c in no_csl: resumo.append(f"- **{c}** já existe no banco ({no_csl[c]}) — ignorada"); continue
        ant = locs.get(c)
        locs[c] = {"m": m, "uf": uf}
        resumo.append(f"- **{c}** {'já estava igual' if ant == locs[c] else 'atualizada' if ant else 'incluída'} ({m}/{uf})")

    if json.dumps(locs, sort_keys=True) != antes:
        bloco = ['  "localidades": {'] + [f"    {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}," for k, v in sorted(locs.items())]
        bloco[-1] = bloco[-1][:-1]; bloco.append("  },")
        ini = next((n for n, l in enumerate(linhas) if l == '  "localidades": {'), None)
        if ini is None:
            ini = fim = next(n for n, l in enumerate(linhas) if l == '  "tabelas": {')
        else:
            fim = next(n for n in range(ini, len(linhas)) if linhas[n] == "  },") + 1
        linhas[ini:fim] = bloco
        meta = banco["meta"]
        meta["atualizado_em"] = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime("%Y-%m-%d")
        mi = next(n for n, l in enumerate(linhas) if l.startswith('  "meta": '))
        linhas[mi] = '  "meta": ' + json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + ","
        saida = "\n".join(linhas)
        novo = json.loads(saida)  # confere que o arquivo continua válido e que só as localidades mudaram
        assert novo["localidades"] == locs and all(novo[k] == banco[k] for k in banco if k not in ("meta", "localidades"))
        open(ARQ, "w", encoding="utf8").write(saida)
    print("✅ Localidades conferidas:\n" + "\n".join(resumo))

if __name__ == "__main__":
    main()
