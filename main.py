from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
from requests.exceptions import ConnectionError, HTTPError, RequestException, Timeout
from sklearn.linear_model import LinearRegression

URL_API = "https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/63/p/all?format=json"
TEMPO_LIMITE_REQUISICAO = 30
ESTILO_GRAFICO = "seaborn-v0_8-whitegrid"
TAMANHO_GRAFICO = (12, 6)
SEPARADOR = "=" * 60

DIRETORIO_BASE = Path(__file__).resolve().parent
DIRETORIO_DADOS = DIRETORIO_BASE / "dados"
DIRETORIO_GRAFICOS = DIRETORIO_BASE / "graficos"
CAMINHO_CSV = DIRETORIO_DADOS / "dados_ipca.csv"
CAMINHO_GRAFICO_EVOLUCAO = DIRETORIO_GRAFICOS / "evolucao_ipca.png"
CAMINHO_GRAFICO_MEDIA_ANUAL = DIRETORIO_GRAFICOS / "media_anual.png"
CAMINHO_GRAFICO_TENDENCIA = DIRETORIO_GRAFICOS / "tendencia_ipca.png"
CAMINHO_RELATIVO_CSV = "dados/dados_ipca.csv"
CAMINHO_RELATIVO_GRAFICO_EVOLUCAO = "graficos/evolucao_ipca.png"
CAMINHO_RELATIVO_GRAFICO_MEDIA_ANUAL = "graficos/media_anual.png"
CAMINHO_RELATIVO_GRAFICO_TENDENCIA = "graficos/tendencia_ipca.png"


def criar_pastas() -> None:
    """Cria as pastas usadas para salvar CSV e graficos."""
    DIRETORIO_DADOS.mkdir(parents=True, exist_ok=True)
    DIRETORIO_GRAFICOS.mkdir(parents=True, exist_ok=True)


def coletar_dados() -> list[dict[str, Any]]:
    """Busca todos os registros mensais do IPCA na API do SIDRA."""
    try:
        resposta = requests.get(URL_API, timeout=TEMPO_LIMITE_REQUISICAO)
        resposta.raise_for_status()
        dados = resposta.json()
    except ConnectionError as exc:
        raise RuntimeError("Falha de conexão ao acessar a API do IBGE.") from exc
    except Timeout as exc:
        raise RuntimeError("Tempo limite excedido ao consultar a API do IBGE.") from exc
    except HTTPError as exc:
        status_code = exc.response.status_code if exc.response is not None else "desconhecido"
        raise RuntimeError(f"A API do IBGE retornou erro HTTP {status_code}.") from exc
    except ValueError as exc:
        raise RuntimeError("A resposta da API do IBGE não está em formato JSON válido.") from exc
    except RequestException as exc:
        raise RuntimeError("Ocorreu um erro inesperado durante a consulta à API do IBGE.") from exc

    if not dados or len(dados) <= 1:
        raise RuntimeError("A API do IBGE retornou uma resposta vazia ou sem registros de dados.")

    return dados


def tratar_dados(dados_brutos: list[dict[str, Any]]) -> pd.DataFrame:
    """Converte a resposta da API em DataFrame tratado e ordenado."""
    dataframe = pd.DataFrame(dados_brutos[1:])
    colunas_obrigatorias = {"D3C", "D3N", "V"}
    colunas_ausentes = colunas_obrigatorias.difference(dataframe.columns)

    if colunas_ausentes:
        texto_colunas = ", ".join(sorted(colunas_ausentes))
        raise RuntimeError(f"A resposta da API nao contem as colunas esperadas: {texto_colunas}.")

    dataframe = dataframe[["D3C", "D3N", "V"]].rename(
        columns={
            "D3C": "Codigo_Periodo",
            "D3N": "Periodo",
            "V": "IPCA",
        }
    )

    dataframe["Codigo_Periodo"] = dataframe["Codigo_Periodo"].astype(str)
    dataframe["IPCA"] = pd.to_numeric(dataframe["IPCA"], errors="coerce")

    # O campo D3C vem no formato YYYYMM e representa o periodo mensal.
    dataframe["Data"] = pd.to_datetime(dataframe["Codigo_Periodo"], format="%Y%m", errors="coerce")
    dataframe = dataframe.dropna(subset=["IPCA", "Data"]).copy()

    if dataframe.empty:
        raise RuntimeError("Nenhum registro válido permaneceu após o tratamento dos dados.")

    dataframe["Ano"] = dataframe["Data"].dt.year.astype(int)
    dataframe["Mes"] = dataframe["Data"].dt.month.astype(int)
    dataframe = dataframe.sort_values("Data").reset_index(drop=True)

    return dataframe[["Data", "Codigo_Periodo", "Periodo", "IPCA", "Ano", "Mes"]]


def calcular_estatisticas(dataframe: pd.DataFrame) -> tuple[dict[str, Any], pd.DataFrame]:
    """Calcula estatisticas descritivas da serie historica."""
    medias_anuais = dataframe.groupby("Ano", as_index=False)["IPCA"].mean()
    registro_maior_valor = dataframe.loc[dataframe["IPCA"].idxmax()]
    registro_menor_valor = dataframe.loc[dataframe["IPCA"].idxmin()]
    registro_maior_media_anual = medias_anuais.loc[medias_anuais["IPCA"].idxmax()]
    registro_menor_media_anual = medias_anuais.loc[medias_anuais["IPCA"].idxmin()]
    dataframe_pos_1994 = dataframe[dataframe["Data"] >= pd.Timestamp("1994-07-01")].copy()
    medias_anuais_pos_1994 = dataframe_pos_1994.groupby("Ano", as_index=False)["IPCA"].mean()
    registro_maior_valor_pos_1994 = dataframe_pos_1994.loc[dataframe_pos_1994["IPCA"].idxmax()]
    registro_menor_valor_pos_1994 = dataframe_pos_1994.loc[dataframe_pos_1994["IPCA"].idxmin()]
    registro_maior_media_anual_pos_1994 = medias_anuais_pos_1994.loc[medias_anuais_pos_1994["IPCA"].idxmax()]
    registro_menor_media_anual_pos_1994 = medias_anuais_pos_1994.loc[medias_anuais_pos_1994["IPCA"].idxmin()]

    estatisticas = {
        "media_geral": dataframe["IPCA"].mean(),
        "maior_valor": float(registro_maior_valor["IPCA"]),
        "periodo_maior_valor": registro_maior_valor["Periodo"],
        "menor_valor": float(registro_menor_valor["IPCA"]),
        "periodo_menor_valor": registro_menor_valor["Periodo"],
        "ano_maior_media": int(registro_maior_media_anual["Ano"]),
        "valor_ano_maior_media": float(registro_maior_media_anual["IPCA"]),
        "ano_menor_media": int(registro_menor_media_anual["Ano"]),
        "valor_ano_menor_media": float(registro_menor_media_anual["IPCA"]),
        "media_pos_1994": dataframe_pos_1994["IPCA"].mean(),
        "maior_valor_pos_1994": float(registro_maior_valor_pos_1994["IPCA"]),
        "periodo_maior_valor_pos_1994": registro_maior_valor_pos_1994["Periodo"],
        "menor_valor_pos_1994": float(registro_menor_valor_pos_1994["IPCA"]),
        "periodo_menor_valor_pos_1994": registro_menor_valor_pos_1994["Periodo"],
        "ano_maior_media_pos_1994": int(registro_maior_media_anual_pos_1994["Ano"]),
        "valor_ano_maior_media_pos_1994": float(registro_maior_media_anual_pos_1994["IPCA"]),
        "ano_menor_media_pos_1994": int(registro_menor_media_anual_pos_1994["Ano"]),
        "valor_ano_menor_media_pos_1994": float(registro_menor_media_anual_pos_1994["IPCA"]),
    }

    return estatisticas, medias_anuais


def salvar_csv(dataframe: pd.DataFrame) -> None:
    """Salva os dados tratados no arquivo CSV final."""
    dataframe.to_csv(CAMINHO_CSV, index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")


def gerar_grafico_evolucao(dataframe: pd.DataFrame) -> None:
    """Gera o grafico de linha da evolucao historica do IPCA mensal."""
    plt.style.use(ESTILO_GRAFICO)
    plt.figure(figsize=TAMANHO_GRAFICO)
    plt.plot(dataframe["Data"], dataframe["IPCA"], color="#0f766e", linewidth=1.8)
    plt.title("Evolucao Historica do IPCA Mensal no Brasil")
    plt.xlabel("Periodo")
    plt.ylabel("Inflacao mensal (%)")
    plt.tight_layout()
    plt.savefig(CAMINHO_GRAFICO_EVOLUCAO, dpi=300)
    plt.close()


def gerar_grafico_media_anual(medias_anuais: pd.DataFrame) -> None:
    """Gera o grafico de barras da media anual do IPCA mensal."""
    plt.style.use(ESTILO_GRAFICO)
    plt.figure(figsize=TAMANHO_GRAFICO)
    plt.bar(medias_anuais["Ano"], medias_anuais["IPCA"], color="#2563eb")
    plt.title("Media Anual do IPCA Mensal")
    plt.xlabel("Ano")
    plt.ylabel("Media do IPCA (%)")
    plt.tight_layout()
    plt.savefig(CAMINHO_GRAFICO_MEDIA_ANUAL, dpi=300)
    plt.close()


def gerar_grafico_tendencia(dataframe: pd.DataFrame) -> None:
    """Gera o grafico da serie historica com linha de tendencia linear."""
    eixo_temporal = np.arange(len(dataframe), dtype=float).reshape(-1, 1)
    modelo = LinearRegression()
    modelo.fit(eixo_temporal, dataframe["IPCA"])
    linha_tendencia = modelo.predict(eixo_temporal)

    plt.style.use(ESTILO_GRAFICO)
    plt.figure(figsize=TAMANHO_GRAFICO)
    plt.plot(dataframe["Data"], dataframe["IPCA"], label="IPCA mensal", color="#1d4ed8", linewidth=1.6)
    plt.plot(dataframe["Data"], linha_tendencia, label="Linha de tendencia", color="#dc2626", linewidth=2.0)
    plt.title("Tendencia Historica do IPCA Mensal")
    plt.xlabel("Periodo")
    plt.ylabel("Inflacao mensal (%)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(CAMINHO_GRAFICO_TENDENCIA, dpi=300)
    plt.close()


def exibir_resumo(dataframe: pd.DataFrame, estatisticas: dict[str, Any]) -> None:
    """Exibe a validacao do dado mais recente e o resumo estatistico."""
    ultimo_registro = dataframe.iloc[-1]

    print(SEPARADOR)
    print("ANÁLISE HISTÓRICA DO IPCA - IBGE")
    print(SEPARADOR)
    print()
    print("Fonte: API SIDRA/IBGE")
    print("Indicador: IPCA - variação mensal")
    print("Atualização: automática")
    print()
    print(SEPARADOR)
    print("VALIDAÇÃO DE ATUALIZAÇÃO AUTOMÁTICA")
    print(SEPARADOR)
    print(f"Último período disponível: {ultimo_registro['Periodo']}")
    print(f"Código do período: {ultimo_registro['Codigo_Periodo']}")
    print(f"Último valor do IPCA mensal: {ultimo_registro['IPCA']:.2f}%")
    print()
    print(SEPARADOR)
    print("ANÁLISE ESTATÍSTICA - SÉRIE COMPLETA")
    print(SEPARADOR)
    print(f"Média mensal da série completa: {estatisticas['media_geral']:.2f}%")
    print(f"Maior valor histórico: {estatisticas['maior_valor']:.2f}% em {estatisticas['periodo_maior_valor']}")
    print(f"Menor valor histórico: {estatisticas['menor_valor']:.2f}% em {estatisticas['periodo_menor_valor']}")
    print(
        f"Ano com maior média: {estatisticas['ano_maior_media']} "
        f"({estatisticas['valor_ano_maior_media']:.2f}%)"
    )
    print(
        f"Ano com menor média: {estatisticas['ano_menor_media']} "
        f"({estatisticas['valor_ano_menor_media']:.2f}%)"
    )
    print()
    print(SEPARADOR)
    print("ANÁLISE ESTATÍSTICA - APÓS O PLANO REAL (jul/1994 em diante)")
    print(SEPARADOR)
    print(f"Média mensal após o Plano Real: {estatisticas['media_pos_1994']:.2f}%")
    print(
        f"Maior valor após o Plano Real: {estatisticas['maior_valor_pos_1994']:.2f}% "
        f"em {estatisticas['periodo_maior_valor_pos_1994']}"
    )
    print(
        f"Menor valor após o Plano Real: {estatisticas['menor_valor_pos_1994']:.2f}% "
        f"em {estatisticas['periodo_menor_valor_pos_1994']}"
    )
    print(
        f"Ano com maior média após o Plano Real: {estatisticas['ano_maior_media_pos_1994']} "
        f"({estatisticas['valor_ano_maior_media_pos_1994']:.2f}%)"
    )
    print(
        f"Ano com menor média após o Plano Real: {estatisticas['ano_menor_media_pos_1994']} "
        f"({estatisticas['valor_ano_menor_media_pos_1994']:.2f}%)"
    )
    print()
    print(SEPARADOR)
    print("ARQUIVOS GERADOS")
    print(SEPARADOR)
    print("CSV:")
    print(f"- {CAMINHO_RELATIVO_CSV}")
    print()
    print("Gráficos:")
    print(f"- {CAMINHO_RELATIVO_GRAFICO_EVOLUCAO}")
    print(f"- {CAMINHO_RELATIVO_GRAFICO_MEDIA_ANUAL}")
    print(f"- {CAMINHO_RELATIVO_GRAFICO_TENDENCIA}")
    print()
    print(
        "Observação: a média da série completa é influenciada pelos períodos de "
        "hiperinflação anteriores ao Plano Real. Por isso, a análise após o Plano Real "
        "oferece uma visão mais adequada da inflação brasileira recente."
    )


def main() -> None:
    """Executa o fluxo completo de coleta, analise e visualizacao do IPCA."""
    try:
        criar_pastas()
        dados_brutos = coletar_dados()
        dataframe = tratar_dados(dados_brutos)
        estatisticas, medias_anuais = calcular_estatisticas(dataframe)
        salvar_csv(dataframe)
        gerar_grafico_evolucao(dataframe)
        gerar_grafico_media_anual(medias_anuais)
        gerar_grafico_tendencia(dataframe)
        exibir_resumo(dataframe, estatisticas)
    except RuntimeError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
