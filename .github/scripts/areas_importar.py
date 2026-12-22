"""Importa arquivos de áreas (exportados do Auto Embratel) colocados na pasta entrada/.

Formato: {"m": {MUNICIPIO: {"a": CF}}, "b": {"MUNICIPIO|BAIRRO": {"a": CF}}, "s": {ESTACAO: {"a": CF}}}
  m -> mapa "cf" (município)              b -> mapa "cf" (bairro; só a capital do Rio usa bairro)
  s -> mapa "cf_sites" (área de uma estação/NodeB específica, vale acima das outras regras)
Atualiza Dados/Dados-CLS-Nodeb.json, gera Dados/cf.json (só as áreas) e apaga os arquivos importados.
Imprime um resumo em Markdown."""
import json, os, re, sys, glob, unicodedata, datetime

BANCO = os.environ.get("ARQUIVO_BANCO", "Dados/Dados-CLS-Nodeb.json")
LEVE = os.path.join(os.path.dirname(BANCO), "cf.json")
ENTRADA = os.environ.get("PASTA_ENTRADA", "entrada")
CAPITAL = {"CZS", "NO1", "NO2", "NO3", "SU2", "OE1"}

def norm(t):
    t = unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode().upper()
    return re.sub(r"\s+", " ", t).strip()

def main():
    arquivos = sorted(f for f in glob.glob(os.path.join(ENTRADA, "*")) if f.lower().endswith(".json"))
    if not arquivos:
        print("Nenhum arquivo .json em entrada/."); return
    linhas = open(BANCO, encoding="utf8").read().split("\n")
    banco = json.loads("\n".join(linhas))
    cf, reg = dict(banco["cf"]), banco["regioes"]
    sites = dict(banco.get("cf_sites", {}))
    novos = mudou = iguais = 0; avisos = []; mudancas = []

    def gravar(mapa, chave, area, rotulo):
        nonlocal novos, mudou, iguais
        ant = mapa.get(chave)
        if ant == area: iguais += 1; return
        if ant is None: novos += 1
        else: mudou += 1; mudancas.append(f"- {rotulo}: {ant} → **{area}**")
        mapa[chave] = area

    for arq in arquivos:
        try: d = json.load(open(arq, encoding="utf8"))
        except Exception as e: print(f"❌ {os.path.basename(arq)}: JSON inválido ({e})"); sys.exit(1)
        if not any(k in d for k in ("m", "b", "s")):
            print(f"❌ {os.path.basename(arq)}: não é um arquivo de áreas (esperava as seções m, b e s)."); sys.exit(1)
        for nome, v in (d.get("m") or {}).items():
            a = str((v or {}).get("a", "")).upper(); k = norm(nome)
            if a not in reg: avisos.append(f"- município {nome}: código {a!r} desconhecido — ignorado"); continue
            if any(x.startswith(k + "|") for x in cf):  # nome que existe no RJ e no ES
                avisos.append(f"- município {nome}: existe no RJ e no ES — ignorado (defina pela tela do CSL)"); continue
            gravar(cf, k, a, f"município {k}")
        for chave, v in (d.get("b") or {}).items():
            a = str((v or {}).get("a", "")).upper()
            mun, _, bai = chave.partition("|"); k = norm(bai)
            if a not in reg: avisos.append(f"- bairro {chave}: código {a!r} desconhecido — ignorado"); continue
            if norm(mun) != "RIO DE JANEIRO":
                avisos.append(f"- bairro {chave}: só bairros da capital do Rio definem área — ignorado"); continue
            if not k: continue
            ant = cf.get(k)
            if ant and ant not in CAPITAL and ant != a:  # o nome já é de um município de fora da capital
                avisos.append(f"- bairro {bai}: o nome já é de um município ({ant}) — ignorado"); continue
            alvo = k + "|RJ" if (k + "|RJ") in cf else k
            gravar(cf, alvo, a, f"bairro {k}")
        for est, v in (d.get("s") or {}).items():
            a = str((v or {}).get("a", "")).upper()
            if a not in reg: avisos.append(f"- estação {est}: código {a!r} desconhecido — ignorado"); continue
            gravar(sites, norm(est), a, f"estação {norm(est)}")

    hoje = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime("%Y-%m-%d")
    # reescreve o bloco "cf" e o bloco "cf_sites" (logo depois do cf)
    i = next(n for n, l in enumerate(linhas) if l == '  "cf": {')
    j = next(n for n in range(i, len(linhas)) if linhas[n] == "  },")
    bloco = ['  "cf": {'] + [f'    {json.dumps(k, ensure_ascii=False)}: "{v}",' for k, v in sorted(cf.items())]
    bloco[-1] = bloco[-1].rstrip(","); bloco.append("  },")
    bloco += ['  "cf_sites": {'] + [f'    {json.dumps(k, ensure_ascii=False)}: "{v}",' for k, v in sorted(sites.items())]
    if sites: bloco[-1] = bloco[-1].rstrip(",")
    bloco.append("  },")
    fim = j + 1
    if fim < len(linhas) and linhas[fim] == '  "cf_sites": {':
        fim = next(n for n in range(fim, len(linhas)) if linhas[n] == "  },") + 1
    linhas[i:fim] = bloco
    mi = next(n for n, l in enumerate(linhas) if l.startswith('  "meta": '))
    meta = banco["meta"]; meta["atualizado_em"] = hoje
    linhas[mi] = '  "meta": ' + json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + ","
    saida = "\n".join(linhas)
    novo = json.loads(saida)
    assert novo["cf"] == cf and novo.get("cf_sites", {}) == sites and novo["csl"] == banco["csl"]
    open(BANCO, "w", encoding="utf8").write(saida)
    leve = {"leia_me": "Só as áreas (CF) do banco, para ferramentas leves como o Mapa de áreas. Gerado automaticamente.",
            "atualizado_em": hoje, "regioes": reg, "cf": dict(sorted(cf.items())), "cf_sites": dict(sorted(sites.items()))}
    open(LEVE, "w", encoding="utf8").write(json.dumps(leve, ensure_ascii=False, indent=1) + "\n")
    for a in arquivos: os.remove(a)
    print(f"✅ Áreas importadas de {', '.join(os.path.basename(a) for a in arquivos)}: "
          f"**{novos}** novas, **{mudou}** alteradas, {iguais} já iguais.")
    if mudancas: print("\nAlteradas:\n" + "\n".join(mudancas))
    if avisos: print("\nAvisos:\n" + "\n".join(avisos))

if __name__ == "__main__":
    main()
