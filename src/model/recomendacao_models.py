from fastapi import Query
from pydantic import BaseModel, Field
from typing import List, Optional

"""
Modelos de dados para requisições e respostas de recomendações de livros.
Utilizado na API de recomendação.
"""

class RecomendacaoRequest(BaseModel):
    """
    Modelo para requisição de recomendação de livros.
    Args:
        nome_livro (str): Nome do livro base para recomendação.
        n_recomendacoes (int): Número de recomendações desejadas (padrão: 5, mínimo: 1, máximo: 20).
    """

    nome_livro: str  # Nome do livro para buscar recomendações
    n_recomendacoes: int = Query(5, gt=0, le=20)  # Quantidade de recomendações


class LivroRecomendado(BaseModel):
    """
    Modelo para resposta de livro recomendado.
    Args:
        livro (str): Título do livro recomendado.
        generos (str): Gêneros literários do livro.
        descricao (str): Descrição do livro.
        similaridade (float): Grau de similaridade com o livro base.
    """

    livro: str  # Título do livro recomendado
    generos: str  # Gêneros do livro
    descricao: str  # Descrição do livro
    similaridade: float  # Similaridade com o livro base


class LivroItem(BaseModel):
    """
    Modelo para item de livro paginado (usado no GET /livros).
    Args:
        livro (str): Título do livro.
        generos (List[str]): Lista de gêneros do livro.
        descricao (Optional[str]): Descrição/sinopse do livro.
        autor (Optional[str]): Autor(es) do livro.
        ano (Optional[str]): Ano de publicação.
        capa (Optional[str]): URL da capa.
        rating (Optional[float]): Nota média do livro.
        similaridade (Optional[float]): Similaridade (quando houver).
    """

    livro: str = Field(..., description="Título do livro")
    generos: List[str] = Field(default_factory=list)
    descricao: Optional[str] = None
    autor: Optional[str] = None
    ano: Optional[str] = None
    capa: Optional[str] = None
    rating: Optional[float] = None
    similaridade: Optional[float] = None  


class PaginatedLivros(BaseModel):
    """
    Modelo para envelope de paginação de livros.
    Args:
        total (int): Quantidade total de itens que atendem ao filtro.
        page (int): Número da página retornada (base 1).
        page_size (int): Quantidade de itens por página.
        total_pages (int): Quantidade total de páginas.
        has_next (bool): Indica se há próxima página.
        has_prev (bool): Indica se há página anterior.
        items (List[LivroItem]): Lista de livros da página corrente.
    """
    
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool
    items: List[LivroItem]
