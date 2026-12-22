# COP-Banco

Banco de dados do **COP Ferramentas** (https://pabloh933.github.io/COP-ASSISTENT/).

| Arquivo | O que tem |
|---|---|
| `Dados/Dados-CLS-Nodeb.json` | Banco do CSL 2.0: estações CSL (RJ/ES), NodeB e mapa de áreas (CF) |

## Incluir ou atualizar uma estação

1. No **CSL 2.0**, clique em **➕ adicionar estação**.
2. Cole a tela do CFM, confira os campos e clique em **Adicionar**.
3. Abre um pedido aqui no GitHub já preenchido: clique em **Create**.
4. A automação (`.github/workflows/csl-adicionar.yml`) inclui a estação no banco, responde e fecha o pedido.

Só pedidos abertos pelo dono do repositório ou por colaboradores são aceitos.
Se a sigla (localidade + estação) já existir, o registro é atualizado.
