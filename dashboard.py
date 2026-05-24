from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.linear_model import LinearRegression

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "dados" / "dados_ipca.csv"
PLANO_REAL_INICIO = pd.Timestamp("1994-07-01")
COLUNAS_ESPERADAS = {"Data", "Codigo_Periodo", "Periodo", "IPCA", "Ano", "Mes"}

st.set_page_config(page_title="Painel IPCA", layout="centered")


@st.cache_data
def carregar_dados(caminho_csv: str) -> pd.DataFrame:
    """Lê e valida a base tratada do IPCA gerada pelo main.py."""
    dataframe = pd.read_csv(caminho_csv)
    colunas_ausentes = COLUNAS_ESPERADAS.difference(dataframe.columns)

    if colunas_ausentes:
        texto_colunas = ", ".join(sorted(colunas_ausentes))
        raise ValueError(f"O CSV não contém as colunas esperadas: {texto_colunas}.")

    dataframe["Data"] = pd.to_datetime(dataframe["Data"], errors="coerce")
    dataframe["IPCA"] = pd.to_numeric(dataframe["IPCA"], errors="coerce")
    dataframe["Ano"] = pd.to_numeric(dataframe["Ano"], errors="coerce")
    dataframe["Mes"] = pd.to_numeric(dataframe["Mes"], errors="coerce")
    dataframe = dataframe.dropna(subset=["Data", "IPCA", "Ano", "Mes"]).copy()

    if dataframe.empty:
        raise ValueError("O CSV existe, mas não possui dados válidos para exibição.")

    dataframe["Ano"] = dataframe["Ano"].astype(int)
    dataframe["Mes"] = dataframe["Mes"].astype(int)
    dataframe = dataframe.sort_values("Data").reset_index(drop=True)

    return dataframe


def calcular_indicadores(dataframe: pd.DataFrame) -> dict[str, pd.Series | float | pd.DataFrame]:
    """Calcula os indicadores exibidos no painel."""
    dataframe_pos_real = dataframe[dataframe["Data"] >= PLANO_REAL_INICIO].copy()

    if dataframe_pos_real.empty:
        raise ValueError("A base não possui registros a partir de julho de 1994.")

    medias_anuais = dataframe.groupby("Ano", as_index=False)["IPCA"].mean()
    ultimo_registro = dataframe.iloc[-1]
    maior_valor_historico = dataframe.loc[dataframe["IPCA"].idxmax()]
    menor_valor_historico = dataframe.loc[dataframe["IPCA"].idxmin()]
    maior_valor_pos_real = dataframe_pos_real.loc[dataframe_pos_real["IPCA"].idxmax()]
    menor_valor_pos_real = dataframe_pos_real.loc[dataframe_pos_real["IPCA"].idxmin()]

    return {
        "ultimo_registro": ultimo_registro,
        "media_serie_completa": float(dataframe["IPCA"].mean()),
        "maior_valor_historico": maior_valor_historico,
        "menor_valor_historico": menor_valor_historico,
        "media_pos_real": float(dataframe_pos_real["IPCA"].mean()),
        "maior_valor_pos_real": maior_valor_pos_real,
        "menor_valor_pos_real": menor_valor_pos_real,
        "medias_anuais": medias_anuais,
        "dataframe_pos_real": dataframe_pos_real,
    }


def formatar_percentual(valor: float) -> str:
    """Formata valores percentuais para exibição."""
    return f"{valor:.2f}%"


def exibir_cabecalho(ultimo_registro: pd.Series) -> None:
    """Renderiza o cabeçalho principal do painel."""
    st.title("Painel Interativo do IPCA Brasileiro")
    st.write(
        "Visualização acadêmica da evolução histórica do IPCA com base em dados públicos "
        "da API SIDRA/IBGE."
    )
    st.markdown("**Fonte dos dados:** API SIDRA/IBGE - Tabela 1737, variável 63 (IPCA - variação mensal)")
    st.markdown(
        f"**Período mais recente disponível:** {ultimo_registro['Periodo']} "
        f"({ultimo_registro['Codigo_Periodo']})"
    )
    st.info(
        "Os dados exibidos neste painel são lidos do arquivo `dados/dados_ipca.csv`, "
        "gerado automaticamente pelo `main.py`."
    )


def exibir_metricas(indicadores: dict[str, pd.Series | float | pd.DataFrame]) -> None:
    """Mostra os principais indicadores em cards."""
    ultimo_registro = indicadores["ultimo_registro"]
    maior_valor_historico = indicadores["maior_valor_historico"]
    menor_valor_historico = indicadores["menor_valor_historico"]
    maior_valor_pos_real = indicadores["maior_valor_pos_real"]
    menor_valor_pos_real = indicadores["menor_valor_pos_real"]

    st.subheader("Indicadores principais")
    linha_1 = st.columns(4)
    with linha_1[0]:
        st.metric("Último IPCA mensal", formatar_percentual(float(ultimo_registro["IPCA"])))
        st.caption(f"Referência: {ultimo_registro['Periodo']}")
    with linha_1[1]:
        st.metric("Média mensal da série completa", formatar_percentual(float(indicadores["media_serie_completa"])))
    with linha_1[2]:
        st.metric("Maior valor histórico", formatar_percentual(float(maior_valor_historico["IPCA"])))
        st.caption(f"Em {maior_valor_historico['Periodo']}")
    with linha_1[3]:
        st.metric("Menor valor histórico", formatar_percentual(float(menor_valor_historico["IPCA"])))
        st.caption(f"Em {menor_valor_historico['Periodo']}")

    linha_2 = st.columns(3)
    with linha_2[0]:
        st.metric("Média mensal após o Plano Real", formatar_percentual(float(indicadores["media_pos_real"])))
        st.caption("Recorte a partir de julho de 1994")
    with linha_2[1]:
        st.metric("Maior valor após o Plano Real", formatar_percentual(float(maior_valor_pos_real["IPCA"])))
        st.caption(f"Em {maior_valor_pos_real['Periodo']}")
    with linha_2[2]:
        st.metric("Menor valor após o Plano Real", formatar_percentual(float(menor_valor_pos_real["IPCA"])))
        st.caption(f"Em {menor_valor_pos_real['Periodo']}")


def plotar_evolucao_historica(dataframe: pd.DataFrame) -> None:
    """Renderiza o gráfico da evolução histórica do IPCA."""
    figura, eixo = plt.subplots(figsize=(10, 4.8))
    eixo.plot(dataframe["Data"], dataframe["IPCA"], color="#0f766e", linewidth=1.8)
    eixo.axvline(PLANO_REAL_INICIO, color="#dc2626", linestyle="--", linewidth=1.2, label="Plano Real")
    eixo.set_title("Evolução histórica do IPCA mensal")
    eixo.set_xlabel("Período")
    eixo.set_ylabel("Inflação mensal (%)")
    eixo.legend()
    figura.tight_layout()
    st.pyplot(figura)
    plt.close(figura)


def plotar_media_anual(medias_anuais: pd.DataFrame) -> None:
    """Renderiza o gráfico de barras da média anual."""
    figura, eixo = plt.subplots(figsize=(10, 4.8))
    eixo.bar(medias_anuais["Ano"], medias_anuais["IPCA"], color="#2563eb")
    eixo.set_title("Média anual do IPCA mensal")
    eixo.set_xlabel("Ano")
    eixo.set_ylabel("Média do IPCA (%)")
    figura.tight_layout()
    st.pyplot(figura)
    plt.close(figura)


def plotar_comparacao_distribuicoes(dataframe: pd.DataFrame, dataframe_pos_real: pd.DataFrame) -> None:
    """Substitui a comparação por uma linha temporal focada na mudança histórica."""
    dataframe_grafico = dataframe.copy()
    dataframe_grafico["media_movel_12_meses"] = dataframe_grafico["IPCA"].rolling(12).mean()

    figura, eixo = plt.subplots(figsize=(14, 6))
    eixo.plot(
        dataframe_grafico["Data"],
        dataframe_grafico["IPCA"],
        color="#2563eb",
        linewidth=2.0,
        alpha=0.65,
        label="IPCA mensal",
    )
    eixo.plot(
        dataframe_grafico["Data"],
        dataframe_grafico["media_movel_12_meses"],
        color="#dc2626",
        linewidth=2.4,
        label="Média móvel de 12 meses",
    )
    eixo.axvline(
        x=PLANO_REAL_INICIO,
        color="#0f172a",
        linestyle="--",
        linewidth=1.8,
        label="Plano Real",
    )
    eixo.annotate(
        "Plano Real (jul/1994)",
        xy=(PLANO_REAL_INICIO, dataframe_pos_real["IPCA"].max()),
        xytext=(pd.Timestamp("1998-01-01"), dataframe["IPCA"].max() * 0.82),
        arrowprops={"arrowstyle": "->", "color": "#0f172a", "linewidth": 1.2},
        fontsize=10,
        color="#0f172a",
        bbox={"facecolor": "#ffffff", "edgecolor": "#cbd5e1", "alpha": 0.9, "boxstyle": "round,pad=0.3"},
    )
    eixo.text(
        0.98,
        0.95,
        "A queda da volatilidade após 1994\nreflete a estabilização econômica.",
        transform=eixo.transAxes,
        ha="right",
        va="top",
        fontsize=10,
        color="#334155",
        bbox={"facecolor": "#ffffff", "edgecolor": "#cbd5e1", "alpha": 0.9, "boxstyle": "round,pad=0.35"},
    )
    eixo.set_title("Evolução da Inflação Mensal (IPCA) no Brasil", fontsize=16, pad=12)
    eixo.set_xlabel("Tempo", fontsize=12)
    eixo.set_ylabel("Inflação mensal (%)", fontsize=12)
    eixo.grid(True, linestyle="--", alpha=0.35)
    eixo.legend(frameon=False)
    figura.tight_layout()
    st.pyplot(figura)
    plt.close(figura)


def plotar_tendencia(dataframe: pd.DataFrame) -> None:
    """Renderiza a série histórica com linha de tendência linear."""
    eixo_temporal = np.arange(len(dataframe), dtype=float).reshape(-1, 1)
    modelo = LinearRegression()
    modelo.fit(eixo_temporal, dataframe["IPCA"])
    linha_tendencia = modelo.predict(eixo_temporal)

    figura, eixo = plt.subplots(figsize=(10, 4.8))
    eixo.plot(dataframe["Data"], dataframe["IPCA"], color="#1d4ed8", linewidth=1.6, label="IPCA mensal")
    eixo.plot(dataframe["Data"], linha_tendencia, color="#dc2626", linewidth=2.0, label="Tendência linear")
    eixo.set_title("Tendência simples do IPCA mensal")
    eixo.set_xlabel("Período")
    eixo.set_ylabel("Inflação mensal (%)")
    eixo.legend()
    figura.tight_layout()
    st.pyplot(figura)
    plt.close(figura)


def exibir_orientacao_atualizacao() -> None:
    """Mostra orientações para atualização da base de dados."""
    st.subheader("Atualização dos dados")
    st.write(
        "Se desejar atualizar a base antes de abrir o painel, execute novamente o fluxo principal "
        "do projeto e depois inicie o Streamlit."
    )
    st.code("pip install -r requirements.txt\npython main.py\nstreamlit run dashboard.py", language="bash")


def main() -> None:
    """Monta o painel interativo do projeto."""
    if not CSV_PATH.exists():
        st.error("O arquivo `dados/dados_ipca.csv` não foi encontrado.")
        st.write("Para gerar a base e abrir o painel, execute primeiro:")
        st.code("pip install -r requirements.txt\npython main.py\nstreamlit run dashboard.py", language="bash")
        st.stop()

    try:
        dataframe = carregar_dados(str(CSV_PATH))
        indicadores = calcular_indicadores(dataframe)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    exibir_cabecalho(indicadores["ultimo_registro"])
    st.divider()
    exibir_metricas(indicadores)
    st.divider()

    st.subheader("Visualizações")
    st.write(
        "Os gráficos abaixo foram gerados diretamente a partir do CSV tratado. O recorte após o "
        "Plano Real ajuda a interpretar a inflação brasileira recente sem a distorção causada "
        "pelos meses de hiperinflação anteriores a julho de 1994."
    )

    plotar_evolucao_historica(dataframe)
    plotar_media_anual(indicadores["medias_anuais"])
    plotar_comparacao_distribuicoes(dataframe, indicadores["dataframe_pos_real"])
    plotar_tendencia(dataframe)

    st.divider()
    exibir_orientacao_atualizacao()


if __name__ == "__main__":
    main()
