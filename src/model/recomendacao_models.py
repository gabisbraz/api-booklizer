from pydantic import BaseModel
from fastapi import Query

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
