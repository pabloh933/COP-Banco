# COP-Banco

Banco de dados do **COP Ferramentas** (https://pabloh933.github.io/COP-ASSISTENT/).

| Arquivo | O que tem |
|---|---|
| `Dados/Dados-CLS-Nodeb.json` | Banco do CSL 2.0: estações CSL (RJ/ES), NodeB e mapa de áreas (CF) |
| `Dados/cf.json` | Só as áreas (CF), para o Mapa de áreas (gerado automaticamente) |
| `entrada/` | Onde se solta o arquivo de áreas do Auto Embratel |

## Incluir ou atualizar uma estação

1. No **CSL 2.0**, clique em **➕ adicionar estação**.
2. Cole a tela do CFM, confira os campos e clique em **Adicionar**.
3. Abre um pedido aqui no GitHub já preenchido: clique em **Create**.
4. A automação (`.github/workflows/csl-adicionar.yml`) inclui a estação no banco, responde e fecha o pedido.

Só pedidos abertos pelo dono do repositório ou por colaboradores são aceitos.
Se a sigla (localidade + estação) já existir, o registro é atualizado.

## Atualizar as áreas (arquivo do Auto Embratel)

1. Exporte o arquivo de áreas no Auto Embratel (ex.: `areas-cadastradas.json`).
2. Aqui no GitHub, abra a pasta **entrada** → **Add file → Upload files**, solte o arquivo e clique em **Commit changes**.
   (No CSL 2.0, o botão **🗺️ importar áreas** mostra o que vai mudar e abre essa página.)
3. A automação (`.github/workflows/areas-importar.yml`) junta as áreas ao banco, gera `Dados/cf.json` e apaga o arquivo da pasta.

Seções do arquivo: `m` = município, `b` = bairro (só da capital do Rio, formato `RIO DE JANEIRO|BAIRRO`),
`s` = estação/NodeB específica (vale acima das outras regras).
