# # src/services/api_recomendacao.py

# from fastapi import FastAPI, HTTPException, Query
# from fastapi.middleware.cors import CORSMiddleware
# from typing import List, Optional
# import math
# import pickle
# import logging
# from pathlib import Path
# import re, ast

# import pandas as pd

# from src.model.recomendacao_models import (
#     RecomendacaoRequest,
#     LivroRecomendado,
#     LivroItem,
#     PaginatedLivros,
#     LivrosFiltroRequest,
# )
# from src.utils.recomendar_livros import recomendar_livros

# # --------------------------- Infra básica ---------------------------

# logger = logging.getLogger("uvicorn.error")

# # Caminhos absolutos (independente de onde você roda o uvicorn)
# BASE_DIR = Path(__file__).resolve().parent.parent      # .../src
# DATA_DIR = BASE_DIR / "data"
# DF_PATH = DATA_DIR / "df_processed.pkl"
# SIMILARITY_PATH = DATA_DIR / "similarity_matrix.pkl"

# app = FastAPI(title="Sistema de Recomendação de Livros")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origin_regex=r"^http://(localhost|127\.0\.0\.1)(:\d+)?$",
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # --------------------------- Helpers ---------------------------

# def _to_list_gen(value):
#     """Converte 'A, B, C' ou lista em List[str], senão []."""
#     if value is None or (isinstance(value, float) and pd.isna(value)):
#         return []
#     if isinstance(value, list):
#         return [str(v).strip() for v in value if str(v).strip()]
#     return [s.strip() for s in str(value).split(",") if s.strip()]

# def _load_df_processed() -> pd.DataFrame:
#     """Lê o dataframe processado de livros com mensagens de erro claras."""
#     try:
#         return pd.read_pickle(DF_PATH)
#     except FileNotFoundError:
#         raise HTTPException(500, detail=f"Arquivo não encontrado: {DF_PATH}")
#     except Exception as e:
#         raise HTTPException(500, detail=f"Falha ao ler {DF_PATH.name}: {e}")

# def _load_similarity():
#     """Lê a matriz de similaridade dos livros."""
#     try:
#         with open(SIMILARITY_PATH, "rb") as f:
#             return pickle.load(f)
#     except FileNotFoundError:
#         raise HTTPException(500, detail=f"Arquivo não encontrado: {SIMILARITY_PATH}")
#     except Exception as e:
#         raise HTTPException(500, detail=f"Falha ao ler {SIMILARITY_PATH.name}: {e}")

# def _to_list_gen_any(value) -> List[str]:
#     """
#     Converte diferentes formatos de gêneros em List[str]:
#     - lista real: ["A","B"]
#     - string CSV: "A, B, C"
#     - string de lista: '["A","B"]'
#     - separadores ; / | também são aceitos
#     """
#     if value is None or (isinstance(value, float) and pd.isna(value)):
#         return []
#     if isinstance(value, list):
#         return [str(v).strip() for v in value if str(v).strip()]

#     s = str(value).strip()
#     if not s:
#         return []
#     if (s.startswith("[") and s.endswith("]")) or (s.startswith("(") and s.endswith(")")):
#         try:
#             parsed = ast.literal_eval(s)
#             if isinstance(parsed, list):
#                 return [str(v).strip() for v in parsed if str(v).strip()]
#         except Exception:
#             pass
#     parts = re.split(r"[;,/|]", s)
#     return [p.strip() for p in parts if p.strip()]

# def _detect_genre_col(df: pd.DataFrame) -> str:
#     """Descobre automaticamente a coluna de gêneros no DataFrame."""
#     candidates = ["generos", "genero", "genres", "genre", "lista_de_generos"]
#     for c in candidates:
#         if c in df.columns:
#             return c
#     for c in df.columns:
#         if "gener" in c.lower():   # fallback por substring
#             return c
#     raise HTTPException(500, detail=f"Nenhuma coluna de gêneros encontrada em {list(df.columns)}")


# # --------------------------- Rotas ---------------------------

# @app.post("/recomendar", response_model=List[LivroRecomendado], summary="Recomendar livros a partir de um título")
# def recomendar(req: RecomendacaoRequest) -> List[LivroRecomendado]:
#     """
#     Endpoint para recomendar livros baseado em um livro fornecido pelo usuário.

#     Args:
#         req (RecomendacaoRequest): Dados da requisição contendo o nome do livro base e o número de recomendações.

#     Returns:
#         List[LivroRecomendado]: Lista de livros recomendados com informações de similaridade.

#     Raises:
#         HTTPException: Caso o livro não seja encontrado ou ocorra algum erro na recomendação.
#     """
#     df_processed = _load_df_processed()
#     similarity_matrix = _load_similarity()

#     nome_livro: str = req.nome_livro
#     n_recomendacoes: int = req.n_recomendacoes

#     # Validação simples: livro precisa existir na base
#     if nome_livro not in df_processed["livro"].values:
#         raise HTTPException(status_code=404, detail=f"Livro '{nome_livro}' não encontrado na base")

#     try:
#         resultado: pd.DataFrame = recomendar_livros(
#             nome_livro=nome_livro,
#             n_recomendacoes=n_recomendacoes,
#             df=df_processed,
#             similarity_matrix=similarity_matrix,
#         )
#         # Converte para lista de dicts; remove o próprio livro se vier na primeira posição
#         recomendacoes: list = resultado.to_dict(orient="records")
#         if recomendacoes and recomendacoes[0].get("livro") == nome_livro:
#             recomendacoes = recomendacoes[1:]
#         return recomendacoes
#     except ValueError as e:
#         raise HTTPException(status_code=404, detail=str(e))
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Erro ao recomendar: {e}")

# @app.get("/livros", response_model=PaginatedLivros, summary="Lista livros com paginação (filtros: título/autor/gênero)")
# def listar_livros(
#     q: Optional[str] = Query(None, description="Trecho do título (case-insensitive)"),
#     genero: Optional[List[str]] = Query(
#         None,
#         description="Um ou mais gêneros (parâmetro repetível: ?genero=Romance&genero=Fantasia).",
#     ),
#     match_all_generos: bool = Query(
#         False,
#         description="Se True, exige que TODOS os gêneros informados estejam presentes.",
#     ),
#     autor: Optional[List[str]] = Query(
#         None,
#         description="Um ou mais autores (substring, case-insensitive; parâmetro repetível).",
#     ),
#     page: int = Query(1, ge=1, description="Página (1-based)"),
#     page_size: int = Query(20, ge=1, le=100, description="Itens por página (máx 100)"),
# ):
#     """
#     Endpoint para listar livros com suporte a paginação e filtros por título parcial, gênero(s) e autor(es).

#     Args:
#         q (str, opcional): Trecho do título para filtrar resultados (case-insensitive).
#         genero (List[str], opcional): Um ou mais gêneros (parâmetro repetível).
#         match_all_generos (bool): Se True, exige que TODOS os gêneros informados estejam presentes.
#         autor (List[str], opcional): Um ou mais autores (substring, case-insensitive; parâmetro repetível).
#         page (int): Número da página (inicia em 1).
#         page_size (int): Quantidade de itens por página (1 a 100).

#     Returns:
#         PaginatedLivros: Envelope com total, paginação e a lista de livros (items).

#     Raises:
#         HTTPException:
#             - 500 se o arquivo de dados não for encontrado ou ocorrer falha na leitura.
#             - 500 se a coluna 'livro' não existir no DataFrame.
#     """
#     df: pd.DataFrame = _load_df_processed()

#     if "livro" not in df.columns:
#         raise HTTPException(
#             500,
#             detail=f"Coluna 'livro' não encontrada. Colunas: {list(df.columns)}",
#         )

#     # -------- Filtro por título (q) --------
#     if q:
#         mask = df["livro"].astype(str).str.contains(q, case=False, na=False)
#         df = df.loc[mask]

#     # -------- Normaliza gêneros para List[str] --------
#     if "generos" in df.columns:
#         df["generos"] = df["generos"].apply(_to_list_gen)
#     else:
#         df["generos"] = [[] for _ in range(len(df))]

#     # Aliases para capa e colunas opcionais
#     if "image" in df.columns:
#         df["capa"] = df["image"]
#     if "cover" in df.columns:
#         df["capa"] = df.get("capa").fillna(df["cover"]) if "capa" in df.columns else df["cover"]
#     for col in ["descricao", "autor", "ano", "capa", "rating", "similaridade"]:
#         if col not in df.columns:
#             df[col] = None

#     # -------- Filtro por autor(es) (substring) --------
#     if autor:
#         terms = [a.strip().lower() for a in autor if a and a.strip()]
#         if terms:
#             autor_norm = df["autor"].fillna("").astype(str).str.lower()
#             mask_autor = autor_norm.apply(lambda s: any(t in s for t in terms))
#             df = df.loc[mask_autor]

#     # -------- Filtro por gênero(s) (ANY vs ALL) --------
#     if genero:
#         wanted = {g.strip().lower() for g in genero if g and g.strip()}
#         if wanted:
#             def _match_gen(gen_list):
#                 row = {str(x).lower() for x in (gen_list or [])}
#                 return wanted.issubset(row) if match_all_generos else bool(row & wanted)
#             df = df.loc[df["generos"].apply(_match_gen)]

#     # -------- Paginação --------
#     total = int(len(df))
#     total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
#     if total > 0 and (page - 1) * page_size >= total:
#         page = total_pages

#     start = (page - 1) * page_size
#     end = start + page_size
#     page_df = df.iloc[start:end] if total > 0 else df.iloc[0:0]

#     wanted_cols = ["livro", "generos", "descricao", "autor", "ano", "capa", "rating", "similaridade"]
#     items = page_df[wanted_cols].to_dict(orient="records")

#     return PaginatedLivros(
#         total=total,
#         page=page,
#         page_size=page_size,
#         total_pages=total_pages,
#         has_next=end < total,
#         has_prev=page > 1,
#         items=[LivroItem(**it) for it in items],
#     )

# @app.post("/livros/filtrar", response_model=PaginatedLivros, summary="Filtra e pagina livros (body JSON)")
# def filtrar_livros(req: LivrosFiltroRequest):
#     """
#     Endpoint para listar livros via **body JSON**, com filtros por título parcial, gênero(s) e autor(es).

#     Args:
#         req (LivrosFiltroRequest): Parâmetros de filtro e paginação.

#     Returns:
#         PaginatedLivros: Envelope com total, paginação e a lista de livros (items).

#     Raises:
#         HTTPException:
#             - 500 se o arquivo de dados não for encontrado ou ocorrer falha na leitura.
#             - 500 se a coluna 'livro' não existir no DataFrame.
#     """
#     df: pd.DataFrame = _load_df_processed()

#     if "livro" not in df.columns:
#         raise HTTPException(500, detail=f"Coluna 'livro' não encontrada. Colunas: {list(df.columns)}")

#     # -------- Filtro por título (q) --------
#     if req.q:
#         mask = df["livro"].astype(str).str.contains(req.q, case=False, na=False)
#         df = df.loc[mask]

#     # -------- Normaliza gêneros p/ List[str] (detecta nome real da coluna) --------
#     genre_col = _detect_genre_col(df)  # considera 'generos', 'genero', 'genres', 'genre', 'lista_de_generos', etc.
#     df["generos"] = df[genre_col].apply(_to_list_gen_any)

#     # Aliases para capa e colunas opcionais
#     if "image" in df.columns:
#         df["capa"] = df["image"]
#     if "cover" in df.columns:
#         df["capa"] = df.get("capa").fillna(df["cover"]) if "capa" in df.columns else df["cover"]
#     for col in ["descricao", "autor", "ano", "capa", "rating", "similaridade"]:
#         if col not in df.columns:
#             df[col] = None

#     # Garante coluna 'rating' a partir de Avg_Rating/average_rating, se preciso
#     df = _ensure_rating_col(df)

#     # -------- Filtro por autor(es) (substring) --------
#     if req.autor:
#         terms = [a.strip().lower() for a in req.autor if a and a.strip()]
#         if terms:
#             autor_norm = df["autor"].fillna("").astype(str).str.lower()
#             mask_autor = autor_norm.apply(lambda s: any(t in s for t in terms))
#             df = df.loc[mask_autor]

#     # -------- Filtro por gênero(s) (ANY vs ALL) --------
#     if req.genero:
#         wanted = {g.strip().lower() for g in req.genero if g and g.strip()}
#         if wanted:
#             def _match_gen(gen_list):
#                 row = {str(x).lower() for x in (gen_list or [])}
#                 return wanted.issubset(row) if req.match_all_generos else bool(row & wanted)
#             df = df.loc[df["generos"].apply(_match_gen)]

#     # -------- Paginação --------
#     total = int(len(df))
#     total_pages = max(1, math.ceil(total / req.page_size)) if total > 0 else 1

#     page = req.page
#     if total > 0 and (page - 1) * req.page_size >= total:
#         page = total_pages

#     start = (page - 1) * req.page_size
#     end = start + req.page_size
#     page_df = df.iloc[start:end] if total > 0 else df.iloc[0:0]

#     wanted_cols = ["livro", "generos", "descricao", "autor", "ano", "capa", "rating", "similaridade"]
#     items = page_df[wanted_cols].to_dict(orient="records")

#     return PaginatedLivros(
#         total=total,
#         page=page,
#         page_size=req.page_size,
#         total_pages=total_pages,
#         has_next=end < total,
#         has_prev=page > 1,
#         items=[LivroItem(**it) for it in items],
#     )

# @app.get("/generos", response_model=List[str], summary="Lista de gêneros disponíveis")
# def listar_generos(
#     q: Optional[str] = Query(None, description="Trecho do gênero para filtrar (case-insensitive)"),
# ):
#     """
#     Endpoint para obter a lista única de gêneros presentes na base.

#     Args:
#         q (str, opcional): Trecho para filtrar os gêneros (case-insensitive).

#     Returns:
#         List[str]: Lista de gêneros ordenada alfabeticamente.
#     """
#     df: pd.DataFrame = _load_df_processed()

#     # Detecta a coluna de gêneros e normaliza para List[str]
#     genre_col = _detect_genre_col(df)
#     gens = df[genre_col].apply(_to_list_gen_any)

#     # Achata e deduplica
#     seen: set[str] = set()
#     for row in gens:
#         for g in row:
#             if g:
#                 seen.add(str(g).strip())

#     generos = sorted(seen, key=lambda s: s.casefold())

#     # Filtro opcional por substring
#     if q:
#         ql = q.strip().lower()
#         generos = [g for g in generos if ql in g.lower()]

#     return generos


# src/services/api_recomendacao.py

# src/services/api_recomendacao.py

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from pathlib import Path
import logging, math, re, ast, pickle
import pandas as pd

from src.model.recomendacao_models import (
    RecomendacaoRequest,
    LivroRecomendado,
    LivroItem,
    PaginatedLivros,
    LivrosFiltroRequest,   # modelo do body para POST /livros/filtrar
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
    # libera localhost, 127.0.0.1 e 10.0.2.2 (emulador Android) em QUALQUER porta (desenvolvimento)
    allow_origin_regex=r"^http://(localhost|127\.0\.0\.1|10\.0\.2\.2)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------- Helpers ---------------------------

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

def _to_list_gen_any(value) -> List[str]:
    """
    Converte diferentes formatos de gêneros em List[str]:
    - lista real: ["A","B"]
    - string CSV: "A, B, C"
    - string de lista: '["A","B"]'
    - separadores ; / | também são aceitos
    """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    s = str(value).strip()
    if not s:
        return []
    if (s.startswith("[") and s.endswith("]")) or (s.startswith("(") and s.endswith(")")):
        try:
            parsed = ast.literal_eval(s)
            if isinstance(parsed, list):
                return [str(v).strip() for v in parsed if str(v).strip()]
        except Exception:
            pass
    parts = re.split(r"[;,/|]", s)
    return [p.strip() for p in parts if p.strip()]

def _detect_genre_col(df: pd.DataFrame) -> str:
    """Descobre automaticamente a coluna de gêneros no DataFrame."""
    candidates = ["generos", "genero", "genres", "genre", "lista_de_generos"]
    for c in candidates:
        if c in df.columns:
            return c
    for c in df.columns:
        if "gener" in c.lower():   # fallback por substring
            return c
    raise HTTPException(500, detail=f"Nenhuma coluna de gêneros encontrada em {list(df.columns)}")

def _ensure_rating_col(df: pd.DataFrame) -> pd.DataFrame:
    """Garante a coluna 'rating' (mapeando de Avg_Rating/average_rating se existir)."""
    if "rating" not in df.columns:
        if "Avg_Rating" in df.columns:
            df["rating"] = pd.to_numeric(df["Avg_Rating"], errors="coerce")
        elif "average_rating" in df.columns:
            df["rating"] = pd.to_numeric(df["average_rating"], errors="coerce")
        else:
            df["rating"] = None
    return df

# --------------------------- Rotas ---------------------------

# @app.post("/recomendar", response_model=List[LivroRecomendado], summary="Recomendar livros a partir de um título")
# def recomendar(req: RecomendacaoRequest) -> List[LivroRecomendado]:
#     """
#     Endpoint para recomendar livros baseado em um livro fornecido pelo usuário.

#     Args:
#         req (RecomendacaoRequest): Dados da requisição contendo o nome do livro base e o número de recomendações.

#     Returns:
#         List[LivroRecomendado]: Lista de livros recomendados com informações de similaridade.

#     Raises:
#         HTTPException: Caso o livro não seja encontrado ou ocorra algum erro na recomendação.
#     """
#     df_processed = _load_df_processed()
#     similarity_matrix = _load_similarity()

#     if "livro" not in df_processed.columns:
#         raise HTTPException(500, detail="Coluna 'livro' não encontrada no dataset processado.")

#     nome_livro: str = req.nome_livro
#     n_recomendacoes: int = req.n_recomendacoes

#     # Validação simples: livro precisa existir na base
#     if nome_livro not in df_processed["livro"].values:
#         raise HTTPException(status_code=404, detail=f"Livro '{nome_livro}' não encontrado na base")

#     try:
#         resultado: pd.DataFrame = recomendar_livros(
#             nome_livro=nome_livro,
#             n_recomendacoes=n_recomendacoes,
#             df=df_processed,
#             similarity_matrix=similarity_matrix,
#         )
#         # Converte para lista de dicts; remove o próprio livro se vier na primeira posição
#         recomendacoes: list = resultado.to_dict(orient="records")
#         if recomendacoes and recomendacoes[0].get("livro") == nome_livro:
#             recomendacoes = recomendacoes[1:]
#         return recomendacoes
#     except ValueError as e:
#         raise HTTPException(status_code=404, detail=str(e))
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Erro ao recomendar: {e}")

@app.post("/recomendar", response_model=List[LivroRecomendado], summary="Recomendar livros a partir de um título")
def recomendar(req: RecomendacaoRequest) -> List[LivroRecomendado]:
    df_processed = _load_df_processed()
    similarity_matrix = _load_similarity()

    if "livro" not in df_processed.columns:
        raise HTTPException(500, detail="Coluna 'livro' não encontrada no dataset processado.")

    nome_livro: str = req.nome_livro
    n_recomendacoes: int = req.n_recomendacoes

    if nome_livro not in df_processed["livro"].values:
        raise HTTPException(status_code=404, detail=f"Livro '{nome_livro}' não encontrado na base")

    try:
        resultado: pd.DataFrame = recomendar_livros(
            nome_livro=nome_livro,
            n_recomendacoes=n_recomendacoes,
            df=df_processed,
            similarity_matrix=similarity_matrix,
        )

        # Remove o próprio livro se vier na primeira posição
        recomendacoes: list = resultado.to_dict(orient="records")
        if recomendacoes and recomendacoes[0].get("livro") == nome_livro:
            recomendacoes = recomendacoes[1:]

        # Enriquecer com autor do df_original
        for rec in recomendacoes:
            title = rec.get("livro")
            author_row = df_processed.loc[df_processed["livro"] == title, "autor"]
            rec["autor"] = author_row.values[0] if not author_row.empty else "Autor desconhecido"

        return recomendacoes

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao recomendar: {e}")


@app.post("/livros/filtrar", response_model=PaginatedLivros, summary="Lista livros com filtro (body JSON)")
def filtrar_livros(req: LivrosFiltroRequest):
    """
    Endpoint para listar livros via **body JSON**, com filtros por título parcial, gênero(s) e autor(es).

    Args:
        req (LivrosFiltroRequest): Parâmetros de filtro e paginação.

    Returns:
        PaginatedLivros: Envelope com total, paginação e a lista de livros (items).

    Raises:
        HTTPException:
            - 500 se o arquivo de dados não for encontrado ou ocorrer falha na leitura.
            - 500 se a coluna 'livro' não existir no DataFrame.
    """
    df: pd.DataFrame = _load_df_processed()

    if "livro" not in df.columns:
        raise HTTPException(500, detail=f"Coluna 'livro' não encontrada. Colunas: {list(df.columns)}")

    # -------- Filtro por título (q) - opcional --------
    if req.q:
        mask = df["livro"].astype(str).str.contains(req.q, case=False, na=False)
        df = df.loc[mask]

    # -------- Normaliza gêneros p/ List[str] (detecta nome real da coluna) --------
    genre_col = _detect_genre_col(df)  # ex.: 'lista_de_generos'
    df["generos"] = df[genre_col].apply(_to_list_gen_any)

    # -------- Aliases/colunas opcionais --------
    if "image" in df.columns:
        df["capa"] = df["image"]
    if "cover" in df.columns:
        df["capa"] = df.get("capa").fillna(df["cover"]) if "capa" in df.columns else df["cover"]
    for col in ["descricao", "autor", "ano", "capa", "rating", "similaridade"]:
        if col not in df.columns:
            df[col] = None

    # -------- Padroniza rating --------
    df = _ensure_rating_col(df)

    # -------- Remove linhas sem título (evita retornos vazios indevidos) --------
    df = df[df["livro"].astype(str).str.strip().ne("")]

    # -------- Filtro por autor(es) (substring, case-insensitive) --------
    if req.autor:
        terms = [a.strip().lower() for a in req.autor if a and a.strip()]
        if terms:
            autor_norm = df["autor"].fillna("").astype(str).str.lower()
            mask_autor = autor_norm.apply(lambda s: any(t in s for t in terms))
            df = df.loc[mask_autor]

    # -------- Filtro por gênero(s) via SUBSTRING --------
    # ANY (padrão): passa se algum termo aparece em algum gênero da linha
    # ALL: cada termo precisa aparecer em pelo menos um gênero da linha
    if req.genero:
        wanted = [g.strip().lower() for g in req.genero if g and g.strip()]
        if wanted:
            def _match_any(gen_list: List[str]) -> bool:
                row = [str(x).lower() for x in (gen_list or [])]
                return any(any(term in g for g in row) for term in wanted)

            def _match_all(gen_list: List[str]) -> bool:
                row = [str(x).lower() for x in (gen_list or [])]
                return all(any(term in g for g in row) for term in wanted)

            df = df.loc[df["generos"].apply(_match_all if req.match_all_generos else _match_any)]

    # -------- Paginação --------
    total = int(len(df))
    total_pages = max(1, math.ceil(total / req.page_size)) if total > 0 else 1

    page = req.page
    if total > 0 and (page - 1) * req.page_size >= total:
        page = total_pages

    start = (page - 1) * req.page_size
    end = start + req.page_size
    page_df = df.iloc[start:end] if total > 0 else df.iloc[0:0]

    wanted_cols = ["livro", "generos", "descricao", "autor", "ano", "capa", "rating", "similaridade"]
    # garante colunas para evitar KeyError
    for c in wanted_cols:
        if c not in page_df.columns:
            page_df[c] = None

    items = page_df[wanted_cols].to_dict(orient="records")

    return PaginatedLivros(
        total=total,
        page=page,
        page_size=req.page_size,
        total_pages=total_pages,
        has_next=end < total,
        has_prev=page > 1,
        items=[LivroItem(**it) for it in items],
    )

@app.get("/generos", response_model=List[str], summary="Lista de gêneros disponíveis")
def listar_generos(
    q: Optional[str] = Query(None, description="Trecho do gênero para filtrar (case-insensitive)"),
):
    """
    Endpoint para obter a lista única de gêneros presentes na base.

    Args:
        q (str, opcional): Trecho para filtrar os gêneros (case-insensitive).

    Returns:
        List[str]: Lista de gêneros ordenada alfabeticamente.
    """
    df: pd.DataFrame = _load_df_processed()

    # Detecta a coluna de gêneros e normaliza para List[str]
    genre_col = _detect_genre_col(df)
    gens = df[genre_col].apply(_to_list_gen_any)

    # Achata e deduplica
    seen: set[str] = set()
    for row in gens:
        for g in row:
            if g:
                seen.add(str(g).strip())

    generos = sorted(seen, key=lambda s: s.casefold())

    # Filtro opcional por substring
    if q:
        ql = q.strip().lower()
        generos = [g for g in generos if ql in g.lower()]

    return generos
