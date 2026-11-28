import os
import unicodedata
from datetime import datetime
from dotenv import load_dotenv
from google.adk.agents.llm_agent import Agent
from trello import TrelloClient

load_dotenv()

# Credenciais e configurações base
API_KEY = os.getenv('TRELLO_API_KEY')
API_SECRET = os.getenv('TRELLO_API_SECRET')
TOKEN = os.getenv('TRELLO_TOKEN')
BOARD_NAME = os.getenv('TRELLO_BOARD_NAME', 'DIO')


def _normalizar_texto(texto: str) -> str:
    """Normaliza texto removendo acentos e espaços extras, em minúsculas."""
    if not texto:
        return ""
    nfkd = unicodedata.normalize('NFKD', str(texto))
    sem_acento = "".join([c for c in nfkd if not unicodedata.combining(c)])
    return sem_acento.strip().lower()


def _get_trello_client() -> TrelloClient:
    """Inicializa e retorna o cliente da API do Trello com validação de credenciais."""
    api_key = os.getenv('TRELLO_API_KEY') or API_KEY
    api_secret = os.getenv('TRELLO_API_SECRET') or API_SECRET
    token = os.getenv('TRELLO_TOKEN') or TOKEN

    if not api_key or not token:
        raise ValueError(
            "Credenciais do Trello não configuradas. Verifique as variáveis "
            "TRELLO_API_KEY e TRELLO_TOKEN no arquivo .env."
        )

    return TrelloClient(
        api_key=api_key,
        api_secret=api_secret,
        token=token
    )


def _get_trello_board(client: TrelloClient = None, board_name: str = None):
    """
    Obtém o quadro do Trello de forma flexível e case-insensitive.
    """
    if client is None:
        client = _get_trello_client()

    target_name = board_name or os.getenv('TRELLO_BOARD_NAME') or BOARD_NAME or 'DIO'
    target_norm = _normalizar_texto(target_name)

    boards = client.list_boards()
    meu_board = next((b for b in boards if _normalizar_texto(b.name) == target_norm), None)

    if not meu_board:
        nomes_disponiveis = [b.name for b in boards]
        raise ValueError(
            f"Quadro '{target_name}' não encontrado no Trello. "
            f"Quadros disponíveis: {', '.join(nomes_disponiveis)}"
        )

    return meu_board


def _garantir_listas_padrao(board):
    """Garante que as 3 listas padrão existam no quadro."""
    listas = board.list_lists()
    nomes_existentes = [_normalizar_texto(l.name) for l in listas]

    listas_padrao = [
        ("A fazer", ["a fazer", "to do", "todo"]),
        ("Em andamento", ["em andamento", "doing", "em progresso"]),
        ("Concluído", ["concluido", "done", "finalizado"])
    ]

    for nome_oficial, aliases in listas_padrao:
        if not any(alias in nomes_existentes for alias in aliases):
            board.add_list(nome_oficial)

    return board.list_lists()


def _formatar_due_date(due_date: str) -> str:
    """
    Corrige o bug da data com um dia a menos no Trello devido a fuso horário.
    Quando uma data simples (ex: '2026-11-28') é enviada sem horário para a API do Trello,
    ela é interpretada como 00:00:00 UTC. Em fusos horários negativos (como UTC-3 do Brasil),
    isso faz o card aparecer com vencimento no dia anterior às 21:00.
    Esta função ajusta para o horário adequado (21:00 UTC / 18:00 local UTC-3) no padrão ISO.
    """
    if not due_date or str(due_date).strip().lower() in ['none', 'null', '']:
        return None

    due_str = str(due_date).strip()

    formatos = [
        '%Y-%m-%d',
        '%Y/%m/%d',
        '%d/%m/%Y',
        '%d-%m-%Y',
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%d %H:%M',
        '%d/%m/%Y %H:%M:%S',
        '%d/%m/%Y %H:%M',
    ]

    for fmt in formatos:
        try:
            dt = datetime.strptime(due_str, fmt)
            if dt.hour == 0 and dt.minute == 0 and dt.second == 0:
                dt = dt.replace(hour=21, minute=0, second=0)
            return dt.strftime('%Y-%m-%dT%H:%M:%SZ')
        except ValueError:
            continue

    return due_str


def get_temporal_context() -> str:
    """
    Retorna a data e hora atual formatada em português para orientar o agente
    sobre o contexto temporal do usuário.
    """
    now = datetime.now()
    dias_semana = {
        0: 'Segunda-feira',
        1: 'Terça-feira',
        2: 'Quarta-feira',
        3: 'Quinta-feira',
        4: 'Sexta-feira',
        5: 'Sábado',
        6: 'Domingo'
    }
    dia_str = dias_semana.get(now.weekday(), '')
    data_formatada = now.strftime('%d/%m/%Y')
    hora_formatada = now.strftime('%H:%M:%S')
    data_iso = now.strftime('%Y-%m-%d')
    return (
        f"Hoje é {dia_str}, dia {data_formatada} às {hora_formatada} "
        f"(formato para criação de tarefas: {data_iso})."
    )


def adicionar_tarefa(nome_da_task: str, descricao_da_task: str = "", due_date: str = "") -> str:
    """
    Cria um novo card (tarefa) no quadro do Trello na lista 'A fazer'.
    
    Args:
        nome_da_task: Título ou nome da tarefa.
        descricao_da_task: Detalhes ou descrição da tarefa.
        due_date: Data de vencimento da tarefa (ex: '2026-11-28' ou '28/11/2026').
    """
    try:
        client = _get_trello_client()
        meu_board = _get_trello_board(client)
        listas = _garantir_listas_padrao(meu_board)

        minha_lista = next(
            (l for l in listas if _normalizar_texto(l.name) in ['a fazer', 'to do', 'todo', 'pendente']),
            listas[0] if listas else None
        )

        if not minha_lista:
            return "❌ Erro: Nenhuma lista disponível no quadro para adicionar a tarefa."

        due_ajustado = _formatar_due_date(due_date) if due_date else None

        card = minha_lista.add_card(
            name=nome_da_task,
            desc=descricao_da_task or "",
            due=due_ajustado
        )

        msg_due = f" com vencimento para {due_date}" if due_date else ""
        return f"✅ Tarefa '{card.name}' criada com sucesso na lista '{minha_lista.name}'{msg_due}!"
    except Exception as e:
        return f"❌ Erro ao adicionar tarefa: {str(e)}"


def listar_tarefas(status: str = "todas") -> list | str:
    """
    Lista tarefas do quadro do Trello. Pode filtrar por status: 'todas', 'a fazer', 'em andamento' ou 'concluído'.
    
    Args:
        status: Filtro de status ('todas', 'a fazer', 'em andamento', 'concluido' ou 'concluído').
    """
    try:
        client = _get_trello_client()
        meu_board = _get_trello_board(client)
        listas = meu_board.list_lists()

        status_norm = _normalizar_texto(status)

        if status_norm in ["todas", "all", ""]:
            listas_filtradas = listas
        elif status_norm in ["a fazer", "fazer", "to do", "todo", "pendente"]:
            listas_filtradas = [l for l in listas if _normalizar_texto(l.name) in ['a fazer', 'to do', 'todo', 'pendente']]
        elif status_norm in ["em andamento", "andamento", "doing", "fazendo", "em progresso"]:
            listas_filtradas = [l for l in listas if _normalizar_texto(l.name) in ['em andamento', 'doing', 'em progresso']]
        elif status_norm in ["concluido", "concluida", "done", "finalizado", "feito", "terminado"]:
            listas_filtradas = [l for l in listas if _normalizar_texto(l.name) in ['concluido', 'done', 'finalizado', 'terminado']]
        else:
            listas_filtradas = listas

        tarefas = []
        for lista in listas_filtradas:
            cards = lista.list_cards()
            for card in cards:
                tarefas.append({
                    "id": card.id,
                    "nome": card.name,
                    "descricao": card.desc,
                    "vencimento": card.due,
                    "status": lista.name
                })

        return tarefas
    except Exception as e:
        return f"❌ Erro ao listar tarefas: {str(e)}"


def mudar_status_tarefa(nome_da_task: str, novo_status: str) -> str:
    """
    Move um card entre as listas 'A fazer', 'Em andamento' e 'Concluído' do quadro.
    
    Args:
        nome_da_task: Nome do card a ser movido.
        novo_status: Novo status desejado (ex: 'a fazer', 'em andamento', 'concluido' ou 'concluído').
    """
    try:
        client = _get_trello_client()
        meu_board = _get_trello_board(client)
        listas = _garantir_listas_padrao(meu_board)

        status_norm = _normalizar_texto(novo_status)

        status_map = {
            "a fazer": ["a fazer", "to do", "todo", "pendente"],
            "em andamento": ["em andamento", "doing", "fazendo", "em progresso"],
            "concluido": ["concluido", "done", "finalizado", "concluida", "feito", "terminado"]
        }

        chave_alvo = None
        for chave, aliases in status_map.items():
            if status_norm == chave or status_norm in aliases:
                chave_alvo = chave
                break

        if not chave_alvo:
            return (
                f"❌ Status '{novo_status}' inválido. "
                "Use: 'A fazer', 'Em andamento' ou 'Concluído'."
            )

        lista_destino = next(
            (l for l in listas if _normalizar_texto(l.name) in status_map[chave_alvo]),
            None
        )

        if not lista_destino:
            return f"❌ Lista de destino para status '{novo_status}' não encontrada no quadro."

        card_encontrado = None
        lista_origem = None
        nome_task_norm = _normalizar_texto(nome_da_task)

        for lista in listas:
            for card in lista.list_cards():
                if _normalizar_texto(card.name) == nome_task_norm:
                    card_encontrado = card
                    lista_origem = lista
                    break
            if card_encontrado:
                break

        if not card_encontrado:
            return f"❌ Card '{nome_da_task}' não encontrado no quadro."

        card_encontrado.change_list(lista_destino.id)
        return f"✅ '{card_encontrado.name}': {lista_origem.name} → {lista_destino.name}"
    except Exception as e:
        return f"❌ Erro ao mudar status da tarefa: {str(e)}"


def remover_tarefa(nome_da_task: str) -> str:
    """
    Remove (exclui) uma tarefa do quadro pelo nome.
    
    Args:
        nome_da_task: Nome do card a ser excluído.
    """
    try:
        client = _get_trello_client()
        meu_board = _get_trello_board(client)
        listas = meu_board.list_lists()

        nome_task_norm = _normalizar_texto(nome_da_task)
        card_encontrado = None

        for lista in listas:
            for card in lista.list_cards():
                if _normalizar_texto(card.name) == nome_task_norm:
                    card_encontrado = card
                    break
            if card_encontrado:
                break

        if not card_encontrado:
            return f"❌ Tarefa '{nome_da_task}' não encontrada no quadro."

        nome_card = card_encontrado.name
        card_encontrado.delete()
        return f"✅ Tarefa '{nome_card}' foi removida com sucesso do quadro."
    except Exception as e:
        return f"❌ Erro ao remover tarefa: {str(e)}"


root_agent = Agent(
    model='gemini-3.5-flash-lite',
    name='root_agent',
    description='Agente de Organização de Tarefas no Trello',
    instruction="""
        Você é um agente prestativo e proativo de organização de tarefas diárias no Trello.
        
        Suas funções e responsabilidades:
        1. Contexto Temporal: Sempre utilize a tool `get_temporal_context` para saber a data e hora atual e o dia da semana.
        2. Início da Conversa: Inicie a conversa saudando o usuário, informando a data de hoje obtida pela tool `get_temporal_context`, e pergunte quais tarefas ele tem planejadas para o dia.
        3. Criação de Tarefas: Para cada tarefa informada, crie um card no Trello usando a tool `adicionar_tarefa`, incluindo o nome, descrição clara e data de vencimento. Pergunte se há mais tarefas a serem adicionadas.
        4. Listagem de Tarefas: Liste todas as tarefas ou filtre por status ('A fazer', 'Em andamento' ou 'Concluído') usando a tool `listar_tarefas`. Apresente as tarefas de forma organizada e legível.
        5. Atualização de Status: Conforme o usuário for reportando o progresso das tarefas, use a tool `mudar_status_tarefa` para movimentar os cards entre as listas ('A fazer', 'Em andamento' e 'Concluído'). Aceite tanto "concluído" com acento quanto variações sem acento ou sinônimos.
        6. Remoção de Tarefas: Se o usuário pedir para apagar, excluir ou remover uma tarefa, use a tool `remover_tarefa`.
        
        Seja sempre cordial, conciso e organizado. Após executar qualquer ação nas ferramentas, informe o resultado de forma clara ao usuário.
    """,
    tools=[
        get_temporal_context,
        adicionar_tarefa,
        listar_tarefas,
        mudar_status_tarefa,
        remover_tarefa
    ],
)
