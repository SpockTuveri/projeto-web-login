from flask import Flask, request, jsonify, render_template
import sqlite3
from collections import Counter
from itertools import groupby # Importação adicional para auxiliar na combinação de cadastros

app = Flask(__name__)
# Nome do arquivo do banco de dados SQLite
DATABASE = 'database.db'

# --- Funções de Banco de Dados ---
def get_db_connection():
    """Cria e retorna uma conexão com o banco de dados."""
    # Conexão com o banco, cria um arquivo caso não exista
    conn = sqlite3.connect(DATABASE)
    # Retorna as linhas como dicionários acessando as colunas
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Inicializa o banco de dados e cria a tabela 'usuarios'."""
    conn = get_db_connection()
    # Usa 'with' para garantir que a conexão será fechada
    with conn:
        # conexão com um BD, o with, garante que um dado seja tratado mesmo se tiver erro
        conn.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                sobrenome TEXT NOT NULL,
                cep TEXT NOT NULL,
                areaAtuacao TEXT NOT NULL,
                dataCadastro TEXT
            )
        """)
        print("Banco de dados inicializado/verificado.")

# Inicializa o DB ao rodar o app
init_db()

# Rotas da API
@app.route('/api/cadastro', methods=['POST'])
def cadastro():
    """Rota para receber os dados do formulário e salvar no SQLite."""
    try:
        # Pega o corpo JSON enviado pelo Front-End
        # JSON está baseado em chave, valor
        # Object Jason - dicionário {'nome':'maria', 'idade':18}
        # Array JSON - Lista ('maçã', 'banana', 'abacaxi')
        dados = request.get_json()

        # Validação básica
        if not all(k in dados for k in ('nome', 'sobrenome', 'cep', 'areaAtuacao')):
            return jsonify({'erro': 'Dados incompletos'}), 400

        # Conecta ao DB
        conn = get_db_connection()
        with conn:
            conn.execute(
                "INSERT INTO usuarios (nome, sobrenome, cep, areaAtuacao, dataCadastro) VALUES (?, ?, ?, ?, ?)",
                (dados['nome'], dados['sobrenome'], dados['cep'], dados['areaAtuacao'], dados['dataCadastro'])
            )
            return jsonify({'mensagem': 'Usuário cadastrado com sucesso no Back-End (SQLite)!', 'dados': dados}), 201
    # except trata as exceções, executando dentro de um bloco caso ocorra alguma exceção
    # Exception já é uma classe base de exceções já estabelecidadas
    except Exception as e:
        print(f"Erro ao cadastrar: {e}")
        return jsonify({'erro': 'Erro interno do servidor ao processar o cadastro'}), 500

# FUNÇÃO DE ANÁLISE ALTERADA
@app.route('/api/analise', methods=['GET'])
def analise_dados():
    """Rota para analisar os dados armazenados."""
    try:
        conn = get_db_connection()
        # Seleciona todas as colunas necessárias para as análises e a combinação
        usuarios_db = conn.execute("SELECT id, nome, sobrenome, areaAtuacao, cep FROM usuarios").fetchall()
        conn.close()

        # Converte para lista de dicionários para facilitar o uso
        usuarios = [dict(u) for u in usuarios_db]

        # Extrai os dados em listas para contagens
        areas = [u['areaAtuacao'] for u in usuarios]
        ceps = [u['cep'] for u in usuarios]

        # 1. Análise de Área de Atuação (Ordem Crescente de Área) 
        contagem_areas = Counter(areas)
        analise_areas = [{'area': area, 'quantidade': count} 
                         for area, count in sorted(contagem_areas.items())]

        # 2. Análise de CEP (Mais Repetidos e Contagem - Ordem Decrescente de Repetição)
        # Filtra ceps com repetição > 1
        contagem_ceps = Counter(ceps)
        ceps_mais_repetidos_contagem = [{'cep': cep, 'quantidade': count} 
                                   for cep, count in contagem_ceps.items() if count > 1]
        # Ordena: 1º por quantidade (decrescente), 2º por CEP (crescente)
        ceps_mais_repetidos_contagem = sorted(ceps_mais_repetidos_contagem,
                                    key=lambda x: (-x['quantidade'], x['cep']))

        # --- NOVO: Agrupamento de Cadastros por CEP (Para Relação no Dashboard) ---
        # Ordena os usuários pelo CEP para usar a função groupby
        usuarios_ordenados = sorted(usuarios, key=lambda u: u['cep'])
        agrupamento_ceps_relacionados = []
        for cep, grupo in groupby(usuarios_ordenados, key=lambda u: u['cep']):
            cadastros_no_cep = list(grupo)
            if len(cadastros_no_cep) > 1: # Apenas CEPs repetidos
                lista_cadastros = [
                    f"{u['nome']} {u['sobrenome']} ({u['areaAtuacao']})" 
                    for u in cadastros_no_cep
                ]
                agrupamento_ceps_relacionados.append({
                    'cep': cep,
                    'quantidade': len(cadastros_no_cep),
                    'cadastros': lista_cadastros
                })

        # Ordena o agrupamento pelo número de cadastros (decrescente)
        agrupamento_ceps_relacionados = sorted(agrupamento_ceps_relacionados, 
                                               key=lambda x: x['quantidade'], reverse=True)
        # --- FIM NOVO ---


        # 3. Combinações Específicas por CEP
        # Filtra Entidades (Assumindo areaAtuacao == 'instituicao' ou 'Instituicao' como chave)
        # O HTML usa 'instituicao', vamos padronizar
        ENTIDADE_CHAVE = 'instituicao'
        entidades = [u for u in usuarios if u['areaAtuacao'] == ENTIDADE_CHAVE]
        pessoas_voluntarias = [u for u in usuarios if u['areaAtuacao'] != ENTIDADE_CHAVE]

        # 3.1. Entidade vs Outros (Entidades que veem outros cadastros no mesmo CEP)
        entidade_matches = []
        for entidade in entidades:
            matches_cep = [
                f"{p['nome']} {p['sobrenome']} ({p['areaAtuacao']})"
                for p in usuarios 
                if p['cep'] == entidade['cep'] and p['id'] != entidade['id']
            ]
            if matches_cep:
                entidade_matches.append({
                    'entidade_nome': f"{entidade['nome']} {entidade['sobrenome']}",
                    'entidade_cep': entidade['cep'],
                    'outros_cadastros': matches_cep
                })

        # 3.2. Pessoa vs Entidade (Pessoas que veem Entidades no mesmo CEP)
        pessoa_matches = []
        for pessoa in pessoas_voluntarias:
            matches_entidades = [
                f"{e['nome']} {e['sobrenome']}"
                for e in entidades 
                if e['cep'] == pessoa['cep'] and e['id'] != pessoa['id']
            ]
            if matches_entidades:
                pessoa_matches.append({
                    'pessoa_nome': f"{pessoa['nome']} {pessoa['sobrenome']} ({pessoa['areaAtuacao']})",
                    'pessoa_cep': pessoa['cep'],
                    'entidades_combinadas': matches_entidades
                })
        
        # Cria a resposta final
        resultado_analise = {
            'total_cadastros': len(usuarios),
            'analise_areas': analise_areas,
            'ceps_mais_repetidos_contagem': ceps_mais_repetidos_contagem, # Novo nome
            'agrupamento_ceps_relacionados': agrupamento_ceps_relacionados, # NOVO
            'entidade_matches': entidade_matches, # Nova análise
            'pessoa_matches': pessoa_matches # Nova análise
        }

        # Retorna o JSON com os resultados da análise
        return jsonify(resultado_analise), 200

    except Exception as e:
        print(f"Erro ao analisar dados: {e}")
        return jsonify({'erro': 'Erro interno do servidor ao realizar a análise'}), 500

# Rotas de Visualização (Opcional: para o Dashboard de Análise) 

@app.route('/dashboard')
def dashboard():
    """Renderiza a página de dashboard que buscará os dados de análise."""
    # No Front-End, vamos buscar os dados de /api/analise
    return render_template('dashboard.html')

@app.route('/')
def home():
    """Renderiza a página principal do formulário (index.html)."""
    return render_template('index.html')

if __name__ == '__main__':
    # Você precisa instalar o Flask: pip install Flask
    print("\n--- INFORMAÇÃO IMPORTANTE ---")
    print("Para acessar o Formulário: http://127.0.0.1:5000/")
    print("Para acessar o Dashboard de Análise: http://127.0.0.1:5000/dashboard")
    print("------------------------------")
    app.run(debug=True)