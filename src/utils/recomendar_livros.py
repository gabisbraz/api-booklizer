import pandas as pd


def recomendar_livros(
    nome_livro: str, n_recomendacoes: int, df: pd.DataFrame, similarity_matrix: list
) -> pd.DataFrame:
    """
    Função para recomendar livros similares a partir de um livro base.

    Args:
        nome_livro (str): Nome do livro base para recomendação.
        n_recomendacoes (int): Número de recomendações desejadas.
        df (pd.DataFrame): DataFrame contendo informações dos livros.
        similarity_matrix (list): Matriz de similaridade entre os livros.

    Returns:
        pd.DataFrame: DataFrame contendo os livros recomendados, seus gêneros, descrição e grau de similaridade.

    Raises:
        ValueError: Caso o livro base não seja encontrado no DataFrame.
    """

    # Verifica se o livro está no DataFrame
    if nome_livro not in df["livro"].values:
        raise ValueError(f"Livro '{nome_livro}' não encontrado no DataFrame.")

    # Obtém o índice da linha do livro base
    row_idx: int = df[df["livro"] == nome_livro].index[0]

    # Obtém as similaridades do livro base com todos os outros livros
    similaridades: list = list(enumerate(similarity_matrix[row_idx]))
    similares_ordenados: list = sorted(similaridades, key=lambda x: x[1], reverse=True)

    # Seleciona os índices dos livros mais similares, ignorando o próprio livro
    recomendados_idx: list = [i for i, _ in similares_ordenados if i != row_idx][
        :n_recomendacoes
    ]

    # Cria o DataFrame dos livros recomendados
    livros_recomendados: pd.DataFrame = df.iloc[recomendados_idx].copy()
    livros_recomendados["similaridade"] = [
        similarity_matrix[row_idx][i] for i in recomendados_idx
    ]

    # Adiciona o livro base no topo do resultado
    livro_base: pd.DataFrame = df.iloc[[row_idx]].copy()
    livro_base["similaridade"] = 1.0  # similaridade máxima consigo mesmo

    # Concatena o livro base com os recomendados
    resultado: pd.DataFrame = pd.concat(
        [livro_base, livros_recomendados], ignore_index=True
    )

    # Concatena os gêneros em uma única string separada por vírgula
    resultado["generos"] = resultado["lista_de_generos"].apply(lambda x: ", ".join(x))

    # Retorna apenas as colunas relevantes para a recomendação
    return resultado[["livro", "generos", "descricao", "similaridade"]]
