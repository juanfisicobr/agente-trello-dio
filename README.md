# 🤖 Agente Inteligente de Tarefas no Trello com Google ADK & Gemini

Projeto desenvolvido como parte do desafio prático da **DIO (Digital Innovation One)**, focado na criação de um agente conversacional autônomo capaz de gerenciar tarefas diárias diretamente em um quadro do **Trello** utilizando o **Google Agent Development Kit (ADK)** e o modelo **Gemini**.

---

## 📌 Visão Geral do Projeto

O agente atua como um assistente pessoal diário de produtividade. Ele:
1. Inicia o diálogo cumprimentando o usuário, trazendo a **data e hora atuais** e o dia da semana.
2. Pergunta quais tarefas você tem planejadas para o dia.
3. Cria automaticamente os cards no Trello na lista **A fazer**, com nome, descrição e data de vencimento.
4. Lista tarefas pendentes, em andamento ou concluídas conforme solicitado.
5. Move cards entre as listas (**A fazer** → **Em andamento** → **Concluído**) à medida que você relata seu progresso.
6. Remove ou exclui tarefas do quadro quando solicitado.

---

## 🛠️ Tecnologias Utilizadas

- **Python 3.10+** (Testado em Python 3.12)
- **[Google Agent Development Kit (ADK)](https://github.com/google/agent-development-kit)**: Framework oficial do Google para orquestração de agentes de IA e exposição de funções Python como ferramentas (*tools*).
- **Google Gemini**: Modelo de linguagem multimodal de alta performance (`gemini-3.5-flash-lite`).
- **[py-trello](https://github.com/sarumont/py-trello)**: Biblioteca Python para integração com a API REST do Trello.
- **python-dotenv**: Gerenciamento seguro de variáveis de ambiente.

---

## 🧰 Ferramentas (Tools) do Agente

Cada função Python abaixo foi decorada e registrada no `root_agent` do ADK:

| Ferramenta | Descrição |
| :--- | :--- |
| `get_temporal_context()` | Fornece a data, hora e dia da semana atuais formatados para contextualizar o agente e calcular datas de vencimento. |
| `adicionar_tarefa(nome, descricao, due_date)` | Cria um card no Trello na lista de entrada com título, descrição e data de vencimento ajustada. |
| `listar_tarefas(status)` | Lista os cards do quadro com opção de filtro (`"todas"`, `"a fazer"`, `"em andamento"`, `"concluido"` / `"concluído"`). |
| `mudar_status_tarefa(nome, novo_status)` | Move o card correspondente para a lista de destino (**A fazer**, **Em andamento** ou **Concluído**). |
| `remover_tarefa(nome)` | Localiza e exclui definitivamente o card informado do quadro do Trello. |

---

## 🚀 Melhorias e Evoluções Implementadas

Além da reprodução do agente base, foram implementadas as seguintes melhorias:

### 1. 🕒 Correção do Fuso Horário na Data de Vencimento (`due_date`)
- **Problema Original**: O Trello interpreta datas simples no formato `YYYY-MM-DD` como meia-noite em UTC (`00:00:00Z`). Em fusos horários ocidentais como o do Brasil (UTC-3), isso fazia com que a tarefa aparecesse no Trello com a data do dia anterior às 21:00.
- **Solução**: Implementação da função `_formatar_due_date` que reconhece formatos brasileiros (`DD/MM/YYYY`) e ISO (`YYYY-MM-DD`) e ajusta a hora para `21:00:00Z` (18:00 no horário local do Brasil), garantindo que a data no card coincida perfeitamente com o dia escolhido.

### 2. 🔤 Suporte a Acentuação e Sinônimos de Status
- **Problema Original**: O código original falhava se o usuário dissesse `"concluído"` (com acento), `"finalizado"`, `"doing"` ou `"to do"`.
- **Solução**: Normalização de texto via `unicodedata` e mapeamento flexível de sinônimos (`a fazer`, `em andamento`, `concluido`/`concluído`, `done`, `doing`, `todo`), tornando a conversação natural.

### 3. 🗑️ Implementação da Ferramenta de Remoção (`remover_tarefa`)
- **Problema Original**: A instrução do agente prometia a exclusão de tarefas, mas a ferramenta não existia no código.
- **Solução**: Criação da tool `remover_tarefa(nome_da_task: str)` com busca e deleção via `card.delete()`.

### 4. 🛡️ Tratamento de Erros com `try/except` e Retornos Amigáveis
- **Melhoria**: Todas as ferramentas agora são envolvidas em blocos `try/except` e retornam mensagens claras com emojis de confirmação (`✅`) ou erro (`❌`), permitindo que o LLM explique o que aconteceu caso ocorra alguma falha.

### 5. 🔌 Conexão Centralizada com o Trello
- **Melhoria**: Eliminação da duplicação de instâncias `TrelloClient` repetidas em cada função, unificando nas funções `_get_trello_client()` e `_get_trello_board()`.

### 6. 📋 Verificação e Criação Automática de Listas
- **Melhoria**: Caso o quadro selecionado não possua ainda as listas padrão (**A fazer**, **Em andamento**, **Concluído**), a função `_garantir_listas_padrao` as cria automaticamente para evitar erros de índice.

---

## ⚙️ Pré-requisitos e Configuração

### 1. Obtenha a Chave do Google AI Studio
1. Acesse [Google AI Studio](https://aistudio.google.com/).
2. Crie uma chave de API gratuita e guarde o valor de `GOOGLE_API_KEY`.

### 2. Prepare o Quadro e Credenciais no Trello
1. Crie uma conta no [Trello](https://trello.com/) se ainda não tiver.
2. Crie um quadro chamado **DIO** (ou outro nome de sua preferência).
3. Acesse o portal de desenvolvedores do Trello: [https://trello.com/power-ups/admin](https://trello.com/power-ups/admin).
4. Clique em **Novo Power-Up**, preencha os dados básicos e crie.
5. Vá na aba **Chaves de API**:
   - Copie a **Chave de API** (`TRELLO_API_KEY`).
   - Copie o **Segredo da API** (`TRELLO_API_SECRET`).
   - Clique no link **"Gerar manualmente um Token"**, autorize a aplicação e copie o **Token** (`TRELLO_TOKEN`).

---

## 💻 Instalação e Execução

### Passo 1: Clone o Repositório
```bash
git clone https://github.com/seu-usuario/agente-trello-dio.git
cd agente-trello-dio
```

### Passo 2: Crie e Ative um Ambiente Virtual
```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux / MacOS
python3 -m venv .venv
source .venv/bin/activate
```

### Passo 3: Instale as Dependências
```bash
pip install -r requirements.txt
```

### Passo 4: Configure as Variáveis de Ambiente
Copie o arquivo `.env.exemplo` para `.env` e preencha com suas chaves:
```bash
cp .env.exemplo .env
```

Edite o arquivo `.env`:
```env
GOOGLE_API_KEY=sua_chave_do_google_ai_studio
TRELLO_API_KEY=sua_chave_da_api_trello
TRELLO_API_SECRET=seu_segredo_da_api_trello
TRELLO_TOKEN=seu_token_gerado_no_trello
TRELLO_BOARD_NAME=DIO
```

### Passo 5: Inicie a Interface do Agente (ADK Web)
Execute o comando do ADK apontando para a pasta do agente:
```bash
adk web tarefa_trello
```
Abra o navegador no endereço exibido no terminal (geralmente `http://localhost:8000` ou `http://127.0.0.1:8000`).

---

## 💬 Exemplo de Conversa no ADK Web

> **Agente**: Olá! Hoje é Sábado, dia 28/11/2026. Quais são as suas tarefas planejadas para o dia?  
> **Você**: Preciso estudar ADK da DIO e depois comprar café.  
> **Agente**: Criei os cards no Trello:  
> - ✅ Tarefa 'Estudar ADK da DIO' criada na lista 'A fazer'.  
> - ✅ Tarefa 'Comprar café' criada na lista 'A fazer'.  
> Tem mais alguma tarefa hoje?  
> **Você**: Não, só isso. Já terminei de comprar café!  
> **Agente**: Parabéns! Movi a tarefa 'Comprar café' para a lista 'Concluído'.  
> **Você**: Liste minhas tarefas pendentes.  
> **Agente**: Na lista 'A fazer' você ainda tem:  
> - 📌 Estudar ADK da DIO (Vencimento: 28/11/2026).

---

## 📸 Demonstração e Evidências

Abaixo estão as evidências do funcionamento do agente integrado ao Trello:

### 1. Conversa com o Agente no ADK Web
O agente identifica a data atual (`get_temporal_context`), cria os cards solicitados, move tarefas para **Concluído** e lista os afazeres pendentes:

![Conversa no ADK Web](assets/conversa_adk_web.png)

### 2. Quadro no Trello Atualizado em Tempo Real
Resultado imediato no quadro **Dio**, com as listas **A fazer**, **Em andamento** e **Concluído** devidamente sincronizadas com a conversa:

![Quadro Trello Dio](assets/quadro_trello.png)

---

## 📁 Estrutura de Arquivos

```text
├── assets/                # Screenshots de demonstração do projeto
│   ├── conversa_adk_web.png
│   └── quadro_trello.png
├── .env.exemplo           # Exemplo de configuração das chaves
├── .gitignore              # Ignora .env, .adk/ e caches do Python
├── README.md               # Documentação completa do projeto
├── requirements.txt        # Dependências do projeto (ADK, py-trello, dotenv)
└── tarefa_trello/          # Pasta do agente ADK
    ├── __init__.py         # Inicializador do pacote
    ├── .env.exemplo        # Cópia do modelo de credenciais
    ├── .gitignore          # Regras de ignore locais
    └── agent.py            # Código fonte do agente e ferramentas
```

---

## ✅ Checklist de Entrega

- [x] Agente cria, lista, move e remove cards no quadro do Trello.
- [x] O `.env` está devidamente listado no `.gitignore` (sem credenciais versionadas).
- [x] Todos os arquivos citados no README existem e possuem conteúdo.
- [x] Repositório público com código limpo, comentado e testado.
- [x] Melhorias implementadas e documentadas em detalhes.

---

Desenvolvido para fins de aprendizado e certificação no ecossistema **DIO** & **Google AI**.
