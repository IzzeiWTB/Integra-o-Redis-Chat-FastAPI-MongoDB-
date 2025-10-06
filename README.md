# Chat em Tempo Real com FastAPI, Redis e MongoDB

Este projeto é uma aplicação de chat em tempo real construída com FastAPI, utilizando WebSockets para a comunicação instantânea. O sistema foi arquitetado para ser performático e escalável, integrando Redis para gerenciamento de cache e mensageria (Pub/Sub), e MongoDB para a persistência durável dos dados. Todo o ambiente é orquestrado com Docker Compose.

Este projeto foi desenvolvido como solução para a "Atividade 2", evoluindo de uma base de chat simples para uma arquitetura robusta.

##  Objetivos de Aprendizagem Cumpridos

- **Integração com Redis:** Adicionar Redis a uma API FastAPI existente, aproveitando suas funcionalidades de alta performance.
- **Diferenciação de Armazenamento:** Separar as responsabilidades entre **armazenamento quente** (Redis) para dados voláteis e de acesso rápido, e **persistência durável** (MongoDB) para o armazenamento definitivo.
- **Uso de Estruturas do Redis:** Aplicar `Pub/Sub` para distribuição de mensagens, `LIST` para cache de histórico recente, e demonstrar o uso de `SET` e `STRING` para funcionalidades de presença e rate limiting.
- **Empacotamento com Docker:** Utilizar Docker e Docker Compose para criar um ambiente de desenvolvimento e produção consistente e facilmente replicável.

##  Funcionalidades

- **Chat em Tempo Real:** Comunicação via WebSockets por salas.
- **Histórico Recente em Cache:** As últimas 50 mensagens de cada sala são carregadas instantaneamente a partir do Redis ao se conectar.
- **Persistência de Mensagens:** Todas as mensagens são salvas de forma durável no MongoDB.
- **Arquitetura Escalável:** O uso de Redis Pub/Sub permite que a aplicação seja escalada horizontalmente (múltiplas instâncias do servidor).
- **Ambiente Containerizado:** Todos os serviços (API, MongoDB, Redis) são gerenciados pelo Docker Compose.

## 🏛️ Arquitetura

O fluxo de uma mensagem no sistema segue os seguintes passos:

1.  O **Cliente** envia uma mensagem via WebSocket para o servidor **FastAPI**.
2.  O servidor FastAPI recebe a mensagem e executa três ações em paralelo:
    a. **Persiste** a mensagem no **MongoDB** (armazenamento durável).
    b. **Adiciona** a mensagem ao cache de histórico recente no **Redis** (usando uma `LIST` com `LPUSH` + `LTRIM`).
    c. **Publica** a mensagem em um canal **Redis Pub/Sub** específico da sala.
3.  Todas as instâncias do servidor FastAPI que estão subscritas no canal recebem a mensagem.
4.  Cada servidor, então, envia a mensagem para os seus respectivos clientes conectados àquela sala via WebSocket.

##  Tecnologias Utilizadas

- **Backend:** 🐍 Python 3.10+, FastAPI
- **Banco de Dados:** 🍃 MongoDB (para persistência)
- **Cache & Message Broker:** redis Redis
- **Comunicação em Tempo Real:** WebSockets
- **Containerização:** 🐳 Docker & Docker Compose

##  Como Executar o Projeto

### Pré-requisitos

- [Docker](https://www.docker.com/get-started)
- [Docker Compose](https://docs.docker.com/compose/install/)

### Passos para a Instalação

1.  **Clone o repositório:**
    ```bash
    git clone [URL_DO_SEU_REPOSITORIO]
    cd [NOME_DA_PASTA_DO_PROJETO]
    ```

2.  **Construa e inicie os contêineres:**
    Execute o seguinte comando na raiz do projeto (onde o arquivo `docker-compose.yml` está localizado):
    ```bash
    docker-compose up --build
    ```
    Este comando irá baixar as imagens necessárias, construir a imagem da sua API e iniciar todos os serviços. O servidor FastAPI estará disponível em `http://localhost:8000`.

## 🧪 Como Testar

Para testar o chat, você precisará de um cliente WebSocket. Recomendamos usar uma extensão para navegador ou uma ferramenta como o Postman.

1.  **Instale uma extensão** como o "Simple WebSocket Client" para o Google Chrome ou Firefox.
2.  **Abra duas janelas/abas** para simular dois usuários diferentes.

    -   **Cliente 1 (Alice):**
        -   Conecte-se à URL: `ws://localhost:8000/ws/geral/Alice`

    -   **Cliente 2 (Bob):**
        -   Conecte-se à URL: `ws://localhost:8000/ws/geral/Bob`

3.  Envie mensagens de um cliente e veja-as aparecer em tempo real no outro. Se você desconectar e reconectar, o histórico recente será carregado a partir do cache do Redis.

## 📋 Endpoints da API

| Método | Rota                      | Descrição                                                              |
| :----- | :------------------------ | :--------------------------------------------------------------------- |
| `GET`  | `/`                       | Endpoint raiz para verificar se o servidor está online.                |
| `GET`  | `/docs`                   | Acessa a documentação interativa da API (Swagger UI).                  |
| `WS`   | `/ws/{room}/{user}`       | Endpoint principal para a conexão WebSocket do chat.                   |

---

Feito por **[Wesley]**
