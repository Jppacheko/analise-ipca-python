# Projeto Big Data IPCA

## Tema do projeto
Análise da evolução da inflação brasileira com base no IPCA, utilizando Python e dados oficiais do IBGE.

## Objetivo
O objetivo deste projeto é coletar automaticamente a série histórica do IPCA mensal, tratar os dados, calcular estatísticas descritivas e gerar visualizações que mostrem o comportamento da inflação no Brasil ao longo do tempo.

## Fonte dos dados
- Instituto Brasileiro de Geografia e Estatistica (IBGE)
- Sistema IBGE de Recuperação Automática (SIDRA)
- Endpoint utilizado: `https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/63/p/all?format=json`

## Por que foi usada a variação mensal do IPCA
O projeto utiliza a variação mensal do IPCA (`v/63`) porque esse indicador representa diretamente a taxa de inflação observada em cada mês. Isso facilita a análise estatística, a identificação de máximos e mínimos históricos e a comparação da média anual da inflação.

## Bibliotecas utilizadas
- `requests`
- `pandas`
- `matplotlib`
- `numpy`
- `scikit-learn`

## Como instalar
```bash
pip install -r requirements.txt
```

## Como executar
```bash
python main.py
```

## Funcionamento do sistema
Ao executar o projeto, o script:

1. consulta automaticamente todos os registros disponíveis do IPCA mensal na API do IBGE;
2. remove a primeira linha descritiva da resposta;
3. utiliza os campos reais `D3C`, `D3N` e `V`;
4. converte os dados para um `DataFrame`;
5. organiza a série histórica em ordem cronológica;
6. calcula estatísticas descritivas da inflação, incluindo a comparação com o período após o Plano Real;
7. exporta os dados tratados para CSV;
8. gera três gráficos em formato PNG;
9. informa no terminal o último período disponível e o último valor retornado pela API.

## Arquivos gerados
- `dados/dados_ipca.csv`: base tratada com as colunas `Data`, `Codigo_Periodo`, `Periodo`, `IPCA`, `Ano` e `Mes`.
- `graficos/evolucao_ipca.png`: gráfico de linha com a evolução histórica do IPCA mensal.
- `graficos/media_anual.png`: gráfico de barras com a média anual do IPCA mensal.
- `graficos/tendencia_ipca.png`: gráfico da série histórica com linha de tendência calculada por regressão linear simples.

## Explicação dos gráficos
- `evolucao_ipca.png`: apresenta a evolução completa do IPCA mensal ao longo da série histórica.
- `media_anual.png`: resume a média anual do IPCA mensal para cada ano disponível.
- `tendencia_ipca.png`: mostra a série histórica acompanhada de uma linha de tendência linear, sem previsão futura.

## Atualização automática dos dados
O projeto não utiliza datas fixas nem limita manualmente o período analisado. Em cada execução, a API do IBGE é consultada com o parâmetro `p/all`, garantindo a busca de todos os registros disponíveis até o último período publicado oficialmente.

## Validação realizada
O projeto foi validado com os seguintes comandos:

```bash
python -m py_compile main.py
python main.py
```

## Estrutura do projeto
```text
.
|-- main.py
|-- requirements.txt
|-- README.md
|-- dados/
|   `-- dados_ipca.csv
`-- graficos/
    |-- evolucao_ipca.png
    |-- media_anual.png
    `-- tendencia_ipca.png
```
