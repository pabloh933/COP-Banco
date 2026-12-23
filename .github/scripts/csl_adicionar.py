"""Inclui (ou atualiza) estações CSL no banco Dados/Dados-CLS-Nodeb.json.

Entrada: texto do pedido (issue) na variável de ambiente CORPO, com um bloco ```json```
contendo um objeto ou uma lista de objetos:
  {"uf","sigla_loc","sigla_est","municipio","bairro","endereco","cep",
   "razao_social","nome_guerra","predio", ...}
A mesma sigla (localidade + estação) substitui o registro antigo.
Imprime um resumo em Markdown (usado no comentário do pedido)."""
import json, os, re, sys, datetime

ARQ = os.environ.get("ARQUIVO_BANCO", "Dados/Dados-CLS-Nodeb.json")
CAMPOS_TAB = {3: "predios", 4: "municipios", 5: "bairros", 8: "nomes_guerra", 9: "razoes_sociais"}

def erro(msg):
    print(f"❌ {msg}"); sys.exit(1)

def ler_pedido(txt):
    m = re.search(r"```(?:json)?\s*(.*?)```", txt or "", re.S)
    if not m: erro("Não encontrei o bloco ```json``` com os dados da estação.")
    try: d = json.loads(m.group(1))
    except Exception as e: erro(f"JSON inválido: {e}")
    d = d if isinstance(d, list) else [d]
    if not 1 <= len(d) <= 200: erro("Envie de 1 a 200 estações por pedido.")
    return d

def limpo(v):
    return re.sub(r"\s+", " ", str(v or "")).strip().upper()

def validar(o):
    if not isinstance(o, dict): erro("O bloco json precisa ter uma ou mais estações.")
    o = {k: limpo(v) for k, v in o.items()}
    if any(len(v) > 200 for v in o.values()): erro("Texto muito longo (máximo 200 letras por campo).")
    if o.get("uf") not in ("RJ", "ES"): erro(f"UF inválida: {o.get('uf')!r} (use RJ ou ES).")
    for k in ("sigla_loc", "sigla_est"):
        if not re.fullmatch(r"[A-Z0-9]{1,8}", o.get(k, "")): erro(f"{k} inválida: {o.get(k)!r}")
    if not o.get("municipio"): erro("Falta o município.")
    if o.get("cep") and not re.fullmatch(r"\d{5}-?\d{3}", o["cep"]): erro(f"CEP inválido: {o['cep']!r}")
    if o.get("cep") and "-" not in o["cep"]: o["cep"] = o["cep"][:5] + "-" + o["cep"][5:]
    if not o.get("predio"): o["predio"] = o.get("razao_social", "")
    return o

def main():
    estacoes = [validar(o) for o in ler_pedido(os.environ.get("CORPO", ""))]
    linhas = open(ARQ, encoding="utf8").read().split("\n")
    banco = json.loads("\n".join(linhas))
    tab = banco["tabelas"]
    # localização das linhas que vamos mexer
    lin_tab = {n: next(i for i, l in enumerate(linhas) if l.startswith(f'    "{n}": [')) for n in CAMPOS_TAB.values()}
    ini = next(i for i, l in enumerate(linhas) if l.strip() == '"csl": {')
    ini = next(i for i in range(ini, len(linhas)) if linhas[i].strip() == '"linhas": [') + 1
    fim = next(i for i in range(ini, len(linhas)) if linhas[i].strip() == "]")
    meta_i = next(i for i, l in enumerate(linhas) if l.startswith('  "meta": '))
    indices = {n: {v: i for i, v in enumerate(tab[n])} for n in CAMPOS_TAB.values()}
    novos_textos = {n: 0 for n in CAMPOS_TAB.values()}

    def ix(nome, valor):
        if not valor: return -1
        d = indices[nome]
        if valor not in d:
            tab[nome].append(valor); d[valor] = len(tab[nome]) - 1; novos_textos[nome] += 1
        return d[valor]

    resumo = []
    for o in estacoes:
        reg = [o["uf"], o["sigla_loc"], o["sigla_est"], ix("predios", o["predio"]), ix("municipios", o["municipio"]),
               ix("bairros", o.get("bairro", "")), o.get("endereco", ""), o.get("cep", ""),
               ix("nomes_guerra", o.get("nome_guerra", "")), ix("razoes_sociais", o.get("razao_social", ""))]
        txt = "      " + json.dumps(reg, ensure_ascii=False, separators=(",", ":"))
        atual = None; ultimo_loc = None
        for i in range(ini, fim):
            r = json.loads(linhas[i].strip().rstrip(","))
            if r[1] == o["sigla_loc"]:
                ultimo_loc = i
                if r[2] == o["sigla_est"]: atual = i
        sig = f'{o["sigla_loc"]} {o["sigla_est"]}'
        if atual is not None:
            linhas[atual] = txt + ("," if linhas[atual].endswith(",") else "")
            resumo.append(f"- **{sig}** atualizada ({o['municipio']}/{o['uf']} — {o.get('endereco','')})")
        else:
            pos = (ultimo_loc + 1) if ultimo_loc is not None else fim
            if pos == fim:  # entra no fim: a linha anterior precisa de vírgula
                linhas[fim - 1] = linhas[fim - 1].rstrip(",") + ","
                linhas.insert(pos, txt)
            else:
                linhas.insert(pos, txt + ",")
            fim += 1
            resumo.append(f"- **{sig}** incluída ({o['municipio']}/{o['uf']} — {o.get('endereco','')})")

    for nome, n in novos_textos.items():
        if n: linhas[lin_tab[nome]] = f'    "{nome}": ' + json.dumps(tab[nome], ensure_ascii=False, separators=(",", ":")) + ","
    meta = banco["meta"]
    meta["atualizado_em"] = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime("%Y-%m-%d")
    meta["totais"]["csl"] = fim - ini
    linhas[meta_i] = '  "meta": ' + json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + ","
    saida = "\n".join(linhas)
    novo = json.loads(saida)  # confere que o arquivo continua válido
    assert len(novo["csl"]["linhas"]) == meta["totais"]["csl"]
    open(ARQ, "w", encoding="utf8").write(saida)
    print("✅ Banco de dados atualizado:\n" + "\n".join(resumo) + f"\n\nTotal CSL: {meta['totais']['csl']:,}".replace(",", "."))

if __name__ == "__main__":
    main()
