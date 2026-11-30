from flask import Flask, render_template, request, session, redirect, flash
from database import consultar_tarefas, inserir_tarefa, buscar_tarefa, concluir_tarefa, alterar_tarefa, apagar_tarefa
from datetime import date

CATEGORIAS = ["Escola", "Trabalho", "Projetos", "Pessoal", "Saúde", "Outros"]

# A aplicação precisa ser criada ANTES de usar o decorador @app.route
app = Flask(__name__)
app.secret_key = "dssenai"


# Dados de acesso do ADMIN
ADMIN_EMAIL = "pedrolucas@gmail.com"
ADMIN_SENHA = "123456"


@app.route("/")  # HomePage - Página Inicial
def home():
    if "login" not in session:
        return redirect("/login")

    # Usuário logado: consulta as tarefas e envia para o template
    tarefas = consultar_tarefas()
    return render_template("index.html", tarefas=tarefas)


# -----------------------------------------
# Rota de Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if "login" in session:
        return redirect("/")

    if request.method == "GET":
        return render_template("login.html")

    # POST
    email = request.form.get("email")
    senha = request.form.get("senha")

    if email == ADMIN_EMAIL and senha == ADMIN_SENHA:
        session["login"] = True
        return redirect("/")
    else:
        return render_template("login.html", msgerro="E-mail ou senha estão incorretos!")


# ----------------------
# Rota Logout
@app.route("/logout")
def logout():
    session.clear()
    flash("Você saiu do sistema.")
    return redirect("/login")


# -----------------------------------------
# Função para validar tarefa
def validar_tarefa(nome, descricao, categoria, prazo, prioridade,
                   prazo_atual=None):
    erros = []

    if len(nome) < 5 or len(nome) > 30 or nome.isdigit():
        erros.append("Nome: de 5 a 30 caracteres, não só números.")

    if len(descricao) > 100:
        erros.append("Descrição: no máximo 100 caracteres.")

    if len(categoria) < 5 or len(categoria) > 30 or categoria.isdigit():
        erros.append("Categoria: de 5 a 30 caracteres, não só números.")

    if prioridade not in ("ALTA", "MEDIA", "BAIXA"):
        erros.append("Prioridade inválida.")

    try:
        data = date.fromisoformat(prazo)

        if data < date.today() and prazo != prazo_atual:
            erros.append("Prazo: a data não pode ser no passado.")

    except ValueError:
        erros.append("Prazo: informe uma data válida.")

    return erros


# -----------------------------------------
# Rota para adicionar tarefa
@app.route("/adicionar", methods=["GET", "POST"])
def adicionar():

    if request.method == "GET":
        return render_template("formulario.html", categorias=CATEGORIAS, dados={}, erros=[])

    # POST: ler o que veio do formulário
    nome_tarefa = request.form.get("nome_tarefa", "").strip()
    descricao = request.form.get("descricao", "").strip()
    categoria = request.form.get("categoria", "").strip()
    data_prazo = request.form.get("data_prazo", "")
    prioridade = request.form.get("prioridade", "")

    # Validar os dados da tarefa
    erros = validar_tarefa(nome_tarefa, descricao, categoria,
                           data_prazo, prioridade)

    if erros:
        return render_template("formulario.html", categorias=CATEGORIAS,
                               dados=request.form, erros=erros)

    if inserir_tarefa(nome_tarefa, descricao, categoria, data_prazo, prioridade):
        flash("Tarefa adicionada com sucesso!")
    else:
        flash("Não foi possível salvar. Confira a conexão com o banco.")

    return redirect("/")


# -----------------------------------------
# Rota para concluir tarefa
@app.route("/concluir/<int:idtarefa>", methods=["POST"])
def concluir(idtarefa):

    if concluir_tarefa(idtarefa):
        flash("Tarefa concluída com sucesso!")
    else:
        flash("Não foi possível concluir a tarefa.")

    return redirect("/")


# -----------------------------------------
# Rota para editar tarefa
@app.route("/editar/<int:idtarefa>", methods=["GET", "POST"])
def editar(idtarefa):
    tarefa = buscar_tarefa(idtarefa)

    if tarefa is None:
        flash("Tarefa não encontrada.")
        return redirect("/")

    if request.method == "GET":
        return render_template("formulario.html", categorias=CATEGORIAS,
                               dados=tarefa, erros=[])

    # POST: nome vazio mantém o valor atual
    nome_tarefa = request.form.get("nome_tarefa", "").strip()
    nome_tarefa = nome_tarefa or tarefa["nome_tarefa"]
    descricao = request.form.get("descricao", "").strip()
    categoria = request.form.get("categoria", "").strip()
    prazo_atual = tarefa["data_prazo"].isoformat()
    data_prazo = request.form.get("data_prazo", "") or prazo_atual
    prioridade = request.form.get("prioridade", "")

    # Passo 6: validar os campos
    erros = validar_tarefa(nome_tarefa, descricao, categoria,
                           data_prazo, prioridade, prazo_atual)

    if erros:
        return render_template("formulario.html", categorias=CATEGORIAS,
                               dados=request.form, erros=erros)

    # Passo 7: gravar no banco
    if alterar_tarefa(idtarefa, nome_tarefa, descricao, categoria,
                      data_prazo, prioridade):
        flash("Tarefa atualizada.")
    else:
        flash("Não foi possível atualizar a tarefa.")

    return redirect("/")


# --------------------------------------
# Tratamento de erro - Código 404
@app.errorhandler(404)
def not_found(erro):
    return render_template("erro404.html"), 404


@app.before_request
def proteger_rotas():
    publicas = ("login", "static")
    if request.endpoint not in publicas and not session.get("login"):
        return redirect("/login")


if __name__ == "__main__":
    app.run(debug=True, port=5000)
    # host='0.0.0.0' Habilita o IP Público