from fastapi import FastAPI, HTTPException
from typing import List
import pickle
import pandas as pd

from src.model.recomendacao_models import RecomendacaoRequest, LivroRecomendado
from src.utils.recomendar_livros import recomendar_livros

app = FastAPI(title="Sistema de Recomendação de Livros")


@app.post("/recomendar", response_model=List[LivroRecomendado])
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

    # Carrega o DataFrame processado com informações dos livros
    df_processed: pd.DataFrame = pd.read_pickle("src/data/df_processed.pkl")

    # Carrega a matriz de similaridade entre os livros
    with open("src/data/similarity_matrix.pkl", "rb") as f:
        similarity_matrix = pickle.load(f)

    nome_livro: str = req.nome_livro  # Nome do livro base para recomendação
    n_recomendacoes: int = req.n_recomendacoes  # Número de recomendações desejadas

    try:
        # Chama a função de recomendação de livros
        resultado: pd.DataFrame = recomendar_livros(
            nome_livro=nome_livro,
            n_recomendacoes=n_recomendacoes,
            df=df_processed,
            similarity_matrix=similarity_matrix,
        )

        # Converte o resultado para lista de dicionários
        recomendacoes: list = resultado.to_dict(orient="records")
        return recomendacoes[1:]  # Remove o próprio livro da lista de recomendações

    except ValueError as e:
        # Retorna erro HTTP caso o livro não seja encontrado
        raise HTTPException(status_code=404, detail=str(e))
