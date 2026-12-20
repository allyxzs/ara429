<div align="center">
  <img src="web/public/assets/repodna-mark.svg" width="100" alt="RepoDNA logo" />
  <h1>RepoDNA</h1>
  <p><strong>ARA 429 · Analisador de identidade de software</strong></p>
  <p>Seu código tem uma história. Veja a arquitetura por trás dela.</p>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img alt="Tree-sitter" src="https://img.shields.io/badge/Tree--sitter-powered-70DFBD?style=flat-square&logoColor=black" />
  <img alt="Neo4j" src="https://img.shields.io/badge/Neo4j-graph%20ready-008CC1?style=flat-square&logo=neo4j&logoColor=white" />
  <img alt="Next.js" src="https://img.shields.io/badge/Next.js-Studio-111111?style=flat-square&logo=next.js&logoColor=white" />
</div>

<br />

## Um mapa para entender o que você mantém

Repositórios crescem. Decisões se espalham, dependências ficam invisíveis e módulos importantes acabam esquecidos. **RepoDNA** lê a estrutura do código e transforma sinais técnicos em um perfil navegável: módulos, relações, padrões, risco e mudanças ao longo do tempo.

![RepoDNA Studio preview](docs/dashboard-preview.png)

### O que você encontra

| Visão | O que revela |
|---|---|
| **Mapa de arquitetura** | Relações entre módulos e dependências locais |
| **Identidade técnica** | Linguagens, arquivos, linhas e símbolos identificados |
| **Saúde dos módulos** | Marcadores de manutenção, complexidade e cobertura próxima de testes |
| **Evolução** | Comparação de snapshots e risco arquitetural entre versões |
| **Grafo Neo4j** | Estrutura consultável de repositórios, módulos e dependências |

## RepoDNA Studio

Uma interface escura e focada em leitura, com mapa de módulos, tendência de saúde, inventário filtrável e sinais de atenção. O painel incluído é uma experiência interativa demonstrativa, pronta para conectar à API de relatórios do analisador.

![Animação do mapa de arquitetura](docs/architecture-pulse.gif)

### Scanner Python

O motor usa árvores sintáticas Tree-sitter para examinar vários ecossistemas de linguagem sem executar o código analisado. Ele ignora dependências e saídas de build comuns, gera fingerprint do snapshot e grava um relatório JSON portátil.

```bash
cd analyzer
python -m venv .venv
source .venv/bin/activate
pip install -e .
repodna scan /caminho/do/repositorio --output repodna-report.json --history
```

Compare dois relatórios para localizar módulos novos, removidos e mudanças de risco:

```bash
repodna compare snapshot-anterior.json snapshot-atual.json
```

## Stack

**Python · Tree-sitter · Neo4j · Next.js · React · Recharts**

### Rodar o Studio

```bash
cd web
npm install
npm run dev
```

### Explorar o grafo Neo4j

```bash
docker compose up -d neo4j
cd analyzer && pip install -e .
export NEO4J_PASSWORD=repodna-local
repodna scan /caminho/do/repositorio --neo4j
```

O Browser do Neo4j fica disponível em `http://localhost:7474`. As opções de conexão estão em `.env.example`.

## Estrutura

```text
ara429-repodna/
├── analyzer/                # scanner Tree-sitter e CLI
├── web/                     # RepoDNA Studio em Next.js
├── neo4j/                   # espaço para consultas e evolução do grafo
├── docs/                    # imagens e documentação da arquitetura
└── docker-compose.yml       # Neo4j e Studio local
```

## Testes

Testes do scanner (regras de salto de dependências/build, fingerprint estável, tetos de arquivo e escrita do relatório), sem executar o código analisado:

```bash
cd analyzer
python3 -m unittest discover -s tests -v
```

## Licença

MIT. Consulte [`LICENSE`](LICENSE).

## Princípios

- **Leitura estrutural:** a análise observa a sintaxe e não executa arquivos do projeto.
- **Sinais explicáveis:** riscos indicam pontos para investigar; não são notas absolutas de qualidade.
- **Privacidade local:** o scanner grava no destino escolhido. Neo4j só é usado quando solicitado.
- **Evolução rastreável:** snapshots podem ser comparados para tornar mudanças arquiteturais visíveis.

<div align="center"><sub>Feito para quem constrói software — ARA 429 · RepoDNA</sub></div>
