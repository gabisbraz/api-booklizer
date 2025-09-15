# src/services/api_recomendacao.py

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
import math
import pickle
import logging
from pathlib import Path

import pandas as pd

from src.model.recomendacao_models import (
    RecomendacaoRequest,
    LivroRecomendado,
    LivroItem,
    PaginatedLivros,
)
from src.utils.recomendar_livros import recomendar_livros

# --------------------------- Infra básica ---------------------------

logger = logging.getLogger("uvicorn.error")

# Caminhos absolutos (independente de onde você roda o uvicorn)
BASE_DIR = Path(__file__).resolve().parent.parent      # .../src
DATA_DIR = BASE_DIR / "data"
DF_PATH = DATA_DIR / "df_processed.pkl"
SIMILARITY_PATH = DATA_DIR / "similarity_matrix.pkl"

app = FastAPI(title="Sistema de Recomendação de Livros")

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^http://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------- Helpers ---------------------------

def _to_list_gen(value):
    """Converte 'A, B, C' ou lista em List[str], senão []."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return [s.strip() for s in str(value).split(",") if s.strip()]

def _load_df_processed() -> pd.DataFrame:
    """Lê o dataframe processado de livros com mensagens de erro claras."""
    try:
        return pd.read_pickle(DF_PATH)
    except FileNotFoundError:
        raise HTTPException(500, detail=f"Arquivo não encontrado: {DF_PATH}")
    except Exception as e:
        raise HTTPException(500, detail=f"Falha ao ler {DF_PATH.name}: {e}")

def _load_similarity():
    """Lê a matriz de similaridade dos livros."""
    try:
        with open(SIMILARITY_PATH, "rb") as f:
            return pickle.load(f)
    except FileNotFoundError:
        raise HTTPException(500, detail=f"Arquivo não encontrado: {SIMILARITY_PATH}")
    except Exception as e:
        raise HTTPException(500, detail=f"Falha ao ler {SIMILARITY_PATH.name}: {e}")

# --------------------------- Rotas ---------------------------

@app.post("/recomendar", response_model=List[LivroRecomendado], summary="Recomendar livros a partir de um título")
def recomendar(req: RecomendacaoRequest) -> List[LivroRecomendado]:
    """
    Endpoint para recomendar livros baseado em um livro fornecido pelo usuário.

    Args:
        req (RecomendacaoRequest): Dados da requisição contendo o nome do livro base e o número de recomendações.

    Returns:
        List[LivroRecomendado]: Lista de livros recomendados com informações de similaridade.

    Raises:
        HTTPException: Caso o livro não seja encontrado ou ocorra algum erro na recomendação.
    """
    df_processed = _load_df_processed()
    similarity_matrix = _load_similarity()

    nome_livro: str = req.nome_livro
    n_recomendacoes: int = req.n_recomendacoes

    # Validação simples: livro precisa existir na base
    if nome_livro not in df_processed["livro"].values:
        raise HTTPException(status_code=404, detail=f"Livro '{nome_livro}' não encontrado na base")

    try:
        resultado: pd.DataFrame = recomendar_livros(
            nome_livro=nome_livro,
            n_recomendacoes=n_recomendacoes,
            df=df_processed,
            similarity_matrix=similarity_matrix,
        )
        # Converte para lista de dicts; remove o próprio livro se vier na primeira posição
        recomendacoes: list = resultado.to_dict(orient="records")
        if recomendacoes and recomendacoes[0].get("livro") == nome_livro:
            recomendacoes = recomendacoes[1:]
        return recomendacoes
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao recomendar: {e}")

@app.get("/livros", response_model=PaginatedLivros, summary="Lista livros com paginação")
def listar_livros(
    q: Optional[str] = Query(None, description="Filtro por parte do título (case-insensitive)"),
    page: int = Query(1, ge=1, description="Página (1-based)"),
    page_size: int = Query(20, ge=1, le=100, description="Itens por página (máx 100)"),
):
    """
    Endpoint para listar livros com suporte a paginação e filtro opcional por título.

    Args:
        q (str, opcional): Trecho do título para filtrar resultados (case-insensitive).
        page (int): Número da página (inicia em 1).
        page_size (int): Quantidade de itens por página (1 a 100).

    Returns:
        PaginatedLivros: Envelope com total, paginação e a lista de livros (items).

    Raises:
        HTTPException:
            - 500 se o arquivo de dados não for encontrado ou ocorrer falha na leitura.
            - 500 se a coluna 'livro' não existir no DataFrame.
    """
    df: pd.DataFrame = _load_df_processed()

    if "livro" not in df.columns:
        raise HTTPException(
            500,
            detail=f"Coluna 'livro' não encontrada. Colunas: {list(df.columns)}",
        )

    # Filtro por título
    if q:
        mask = df["livro"].astype(str).str.contains(q, case=False, na=False)
        df = df.loc[mask]

    # Normaliza gêneros
    if "generos" in df.columns:
        df["generos"] = df["generos"].apply(_to_list_gen)
    else:
        df["generos"] = [[] for _ in range(len(df))]

    # Aliases para capa
    if "image" in df.columns:
        df["capa"] = df["image"]
    if "cover" in df.columns:
        df["capa"] = df.get("capa").fillna(df["cover"]) if "capa" in df.columns else df["cover"]

    # Garante colunas opcionais
    for col in ["descricao", "autor", "ano", "capa", "rating", "similaridade"]:
        if col not in df.columns:
            df[col] = None

    # Paginação
    total = int(len(df))
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1

    # Se pedirem uma página fora do range, traga a última com itens
    if total > 0 and (page - 1) * page_size >= total:
        page = total_pages

    start = (page - 1) * page_size
    end = start + page_size
    page_df = df.iloc[start:end] if total > 0 else df.iloc[0:0]

    wanted = ["livro", "generos", "descricao", "autor", "ano", "capa", "rating", "similaridade"]
    items = page_df[wanted].to_dict(orient="records")

    return PaginatedLivros(
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=end < total,
        has_prev=page > 1,
        items=[LivroItem(**it) for it in items],
    )
