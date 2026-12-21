# Pareamento de dados hidrológicos SWOT e ANA

**Maria Fernanda Soares Ribeiro · Engenharia Ambiental · Universidade de Brasília**

Amostra adaptada da etapa de compatibilização do TCC sobre curvas-chave na Amazônia. O programa associa cada passagem do satélite SWOT às médias diárias de uma estação da ANA e registra quais observações têm dados suficientes para comparar os modelos com e sem declividade.

Os dados de exemplo são **fictícios**. As funções de leitura do SWOT e associação temporal vêm do trabalho original. A entrada da ANA foi simplificada para um CSV diário. A demonstração cobre o pareamento, sem ajuste de curvas ou reprodução dos resultados das 16 estações.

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
