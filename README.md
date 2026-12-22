# Pareamento de dados hidrológicos SWOT e ANA

**Maria Fernanda Soares Ribeiro · Engenharia Ambiental · Universidade de Brasília**

Como relacionar uma passagem do satélite SWOT a uma medição de vazão em um rio amazônico? O script associa a elevação e a declividade da superfície da água às médias diárias de uma estação da ANA. Cada linha mantém a identificação da observação original, inclusive quando falta uma medição de campo.

## Da observação à curva-chave

Uma curva-chave relaciona o nível do rio à vazão. A pesquisa comparou dois modelos em 16 estações da ANA distribuídas por sete rios da bacia Amazônica, com dados de 2023 a 2026.

- **Sem declividade** · Q = a(h − h₀)ᵇ
- **Com declividade** · Q = a(h − h₀)ᵇ Sᶜ

Q representa a vazão, h a elevação da água e S a declividade da superfície. Os parâmetros a, h₀, b e c são ajustados para cada estação.

Este repositório demonstra a preparação dos pares de dados com **registros fictícios**. A leitura do SWOT e o pareamento foram adaptados do código da pesquisa. A entrada da ANA foi simplificada para um CSV diário. O exemplo termina antes do ajuste das curvas e da análise física dos rios.

## Execução

Na pasta do projeto, com Python 3.12 e um ambiente virtual ativo, execute

```sh
python -m pip install -r requirements.txt
python pareamento.py
python -m unittest -v
```

## Entradas e convenções

- [SWOT](dados/swot.csv) contém um único trecho previamente selecionado. A elevação da superfície da água vem em metros. A declividade é convertida de m/m para m/km quando necessário.
- [ANA](dados/ana.csv) contém uma única estação, com até uma linha por dia, cota em centímetros e vazão em m³/s. A cota é convertida em metros.
- A data de cada passagem é calculada em UTC. Antes de usar dados reais, confira o fuso da média diária, a correspondência espacial entre estação e trecho e os referenciais verticais. A conversão de unidades não harmoniza os zeros de referência.
- As lacunas permanecem vazias. Não há interpolação. A rotina rejeita datas duplicadas da estação e unidades de declividade desconhecidas.

## Resultado esperado

| Dia de janeiro de 2025 | Sem declividade | Com declividade | Motivo |
|---|---|---|---|
| 1 e 2 | Sim | Sim | Elevação, vazão e declividade disponíveis |
| 3 | Sim | Não | Declividade ausente |
| 4 | Não | Não | Sem registro da estação |

O arquivo `resultados/pares.csv` preserva as quatro observações datadas e identifica a linha de origem. O quinto registro fica em `resultados/horarios_invalidos.csv`. A disponibilidade das variáveis é apenas o primeiro controle de qualidade. A adequação hidráulica requer análise posterior.

Para usar outro par de arquivos com as mesmas colunas, execute

```sh
python pareamento.py --swot trecho.csv --ana estacao.csv --saida analise
```

Os CSVs de saída são substituídos a cada execução na mesma pasta.

## Características físicas e comportamento dos rios

Na pesquisa completa, os erros foram analisados em conjunto com a área de drenagem a montante, a largura mediana do trecho observada pelo SWOT e a variação diária da vazão. A área de drenagem caracteriza a bacia que contribui para a estação. A largura descreve a superfície de água observada pelo satélite.

Em Feijó e Porto Walter, a vazão variou mais rapidamente do que no canal principal do Solimões–Amazonas. Nesses casos, a média diária pode representar mal a vazão no instante da passagem. Em Boa Vista e Caracaraí, dois trechos largos do rio Branco apresentaram erros diferentes. A largura, isoladamente, não explica o desempenho.

## Finalidade da pesquisa

O estudo buscou identificar em quais condições as observações do SWOT podem complementar o monitoramento da vazão em rios amazônicos com poucas medições de campo. O trabalho integrou a iniciação científica e o trabalho de conclusão de curso em Engenharia Ambiental na Universidade de Brasília.
