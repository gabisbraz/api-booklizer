# api-booklizer

## Sobre o Projeto

A **api-booklizer** é uma API desenvolvida em FastAPI para recomendação de livros baseada em similaridade. O usuário informa o nome de um livro e recebe recomendações de outros títulos semelhantes, junto com gêneros, descrição e grau de similaridade. O objetivo é facilitar a descoberta de novas leituras personalizadas.

## Instalação e Execução

Siga os passos abaixo para rodar a API localmente:

### 1. Clone o repositório

```bash
git clone https://github.com/seu-usuario/api-booklizer.git
cd api-booklizer
```

### 2. Instale as dependências

Certifique-se de ter o Python 3.8+ instalado. Instale os pacotes necessários:

```bash
pip install -r requirements.txt
```

### 3. Execute a API

No diretório do projeto, rode o comando abaixo:

```bash
uvicorn src.services.api_recomendacao:app --reload
```

- O parâmetro `--reload` faz o servidor reiniciar automaticamente ao alterar o código.

### 4. Acesse a documentação interativa

Abra o navegador e acesse:

- [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) — Interface Swagger para testar os endpoints.

## Funcionamento da API

- **Endpoint principal:** `POST /recomendar`
- **Entrada:** Nome do livro base (`nome_livro`) e quantidade de recomendações (`n_recomendacoes`).
- **Saída:** Lista de livros recomendados, cada um com título, gêneros, descrição e grau de similaridade.

A API utiliza um modelo de similaridade pré-processado para encontrar os livros mais próximos ao informado pelo usuário.

## Observações

- Certifique-se de que os arquivos de dados (`df_processed.pkl` e `similarity_matrix.pkl`) estejam presentes em `src/data/`.
- Para dúvidas ou sugestões, abra uma issue