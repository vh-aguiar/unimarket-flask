from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
import os

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///ecommerce.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'chave_secreta')

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    if request.method == "POST":
        nome = request.form.get("nome")
        email = request.form.get("email")
        senha = request.form.get("senha")

        user_existente = Usuario.query.filter_by(email=email).first()
        if user_existente:
            flash("Este e-mail já está cadastrado.")
            return redirect(url_for("cadastro"))

        novo_usuario = Usuario(nome=nome, email=email, senha=senha)
        db.session.add(novo_usuario)
        db.session.commit()
        
        flash("Conta criada com sucesso! Faça o login.")
        return redirect(url_for("login"))
        
    return render_template("cadastro.html")

@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))

db = SQLAlchemy(app)

class Usuario(db.Model, UserMixin):
    __tablename__ = "usuario"
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    senha = db.Column(db.String(255), nullable=False)
    data_cadastro = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

class Categoria(db.Model):
    __tablename__ = "categoria"
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(50), unique=True, nullable=False)
    descricao = db.Column(db.String(255), nullable=False)

class Anuncio(db.Model):
    __tablename__ = "anuncio"
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), nullable=False)
    categoria_id = db.Column(db.Integer, db.ForeignKey('categoria.id'), nullable=False)
    titulo = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.String(500), nullable=False)
    preco = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Ativo")
    data_publicacao = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    usuario = db.relationship('Usuario', backref='anuncios')
    categoria = db.relationship('Categoria', backref='anuncios')

class Pergunta(db.Model):
    __tablename__ = "pergunta"
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), nullable=False)
    anuncio_id = db.Column(db.Integer, db.ForeignKey('anuncio.id'), nullable=False)
    texto = db.Column(db.String(500), nullable=False)
    data_pergunta = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

class Resposta(db.Model):
    __tablename__ = "resposta"
    id = db.Column(db.Integer, primary_key=True)
    pergunta_id = db.Column(db.Integer, db.ForeignKey('pergunta.id'), unique=True, nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), nullable=False)
    texto = db.Column(db.String(500), nullable=False)
    data_resposta = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

class Compra(db.Model):
    __tablename__ = "compra"
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), nullable=False)
    anuncio_id = db.Column(db.Integer, db.ForeignKey('anuncio.id'), nullable=False)
    quantidade = db.Column(db.Integer, nullable=False)
    valor_total = db.Column(db.Numeric(10, 2), nullable=False)
    data_compra = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    usuario = db.relationship('Usuario', backref='compras_feitas')
    anuncio = db.relationship('Anuncio', backref='vendas_realizadas')

class Favorito(db.Model):
    __tablename__ = "favorito"
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), nullable=False)
    anuncio_id = db.Column(db.Integer, db.ForeignKey('anuncio.id'), nullable=False)
    data_inclusao = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

with app.app_context():
    db.create_all()

@app.route("/")
def index():
    return render_template('index.html')

# --- USUÁRIO ---
@app.route("/usuarios")
@login_required
def usuario():
    lista_usuarios = Usuario.query.all()
    edit_id = request.args.get('edit')
    usuario_edit = Usuario.query.get(edit_id) if edit_id else None
    return render_template("usuario.html", usuarios=lista_usuarios, usuario_edit=usuario_edit, titulo="Usuários")

@app.route("/usuario/criar", methods=["POST"])
def criar_usuario():
    email = request.form.get("email")

    user_existente = Usuario.query.filter_by(email=email).first()
    if user_existente:
        flash("Erro: Este e-mail já está cadastrado no sistema.")
        return redirect(url_for("usuario"))
        
    novo_usuario = Usuario(
        nome=request.form.get("nome"), 
        email=email, 
        senha=request.form.get("senha")
    )
    db.session.add(novo_usuario)
    db.session.commit()
    flash("Usuário cadastrado com sucesso!")
    return redirect(url_for("usuario"))

@app.route("/usuario/editar/<int:id>", methods=["POST"])
@login_required
def editar_usuario(id):
    obj = Usuario.query.get(id)
    if obj:
        obj.nome = request.form.get("nome")
        obj.email = request.form.get("email")
        if request.form.get("senha"):
            obj.senha = request.form.get("senha")
        db.session.commit()
    return redirect(url_for("usuario"))

@app.route("/usuario/deletar/<int:id>")
@login_required
def deletar_usuario(id):
    if current_user.id != id:
        flash("Você só pode deletar a sua própria conta!")
        return redirect(url_for("usuario"))
        
    obj = Usuario.query.get(id)
    if obj:
        db.session.delete(obj)
        db.session.commit()
        logout_user()
    return redirect(url_for("cadastro"))

# --- CATEGORIA ---
@app.route("/categorias")
def categoria():
    lista_categorias = Categoria.query.all()
    edit_id = request.args.get('edit')
    cat_edit = Categoria.query.get(edit_id) if edit_id else None
    return render_template("categoria.html", categorias=lista_categorias, cat_edit=cat_edit, titulo="Categorias")

@app.route("/categoria/criar", methods=["POST"])
@login_required
def criar_categoria():
    nova_categoria = Categoria(nome=request.form.get("nome"), descricao=request.form.get("descricao"))
    db.session.add(nova_categoria)
    db.session.commit()
    return redirect(url_for("categoria"))

@app.route("/categoria/editar/<int:id>", methods=["POST"])
@login_required
def editar_categoria(id):
    obj = Categoria.query.get(id)
    if obj:
        obj.nome = request.form.get("nome")
        obj.descricao = request.form.get("descricao")
        db.session.commit()
    return redirect(url_for("categoria"))

@app.route("/categoria/deletar/<int:id>")
@login_required
def deletar_categoria(id):
    obj = Categoria.query.get(id)
    if obj:
        db.session.delete(obj)
        db.session.commit()
    return redirect(url_for("categoria"))

# --- ANÚNCIO ---
@app.route("/anuncios")
def anuncio():
    lista_anuncios = Anuncio.query.all()
    edit_id = request.args.get('edit')
    anuncio_edit = Anuncio.query.get(edit_id) if edit_id else None
    return render_template("anuncio.html", anuncios=lista_anuncios, usuarios=Usuario.query.all(), categorias=Categoria.query.all(), anuncio_edit=anuncio_edit, titulo="Anúncios")

@app.route("/anuncio/criar", methods=["POST"])
@login_required
def criar_anuncio():
    preco_str = request.form.get("preco")
    preco_formatado = float(preco_str.replace(',', '.')) if preco_str else 0.0
    
    novo_anuncio = Anuncio(
        usuario_id=request.form.get("usuario_id"),
        categoria_id=request.form.get("categoria_id"),
        titulo=request.form.get("titulo"),
        descricao=request.form.get("descricao"),
        preco=preco_formatado
    )
    db.session.add(novo_anuncio)
    db.session.commit()
    return redirect(url_for("anuncio"))

@app.route("/anuncio/editar/<int:id>", methods=["POST"])
@login_required
def editar_anuncio(id):
    obj = Anuncio.query.get(id)
    if obj:
        obj.usuario_id = request.form.get("usuario_id")
        obj.categoria_id = request.form.get("categoria_id")
        obj.titulo = request.form.get("titulo")
        obj.descricao = request.form.get("descricao")
        
        preco_str = request.form.get("preco")
        if preco_str:
            obj.preco = float(preco_str.replace(',', '.'))
            
        db.session.commit()
    return redirect(url_for("anuncio"))

@app.route("/anuncio/deletar/<int:id>")
@login_required
def deletar_anuncio(id):
    obj = Anuncio.query.get(id)
    if obj:
        db.session.delete(obj)
        db.session.commit()
    return redirect(url_for("anuncio"))

# --- PERGUNTA ---
@app.route("/perguntas")
def pergunta():
    lista_perguntas = Pergunta.query.all()
    edit_id = request.args.get('edit')
    perg_edit = Pergunta.query.get(edit_id) if edit_id else None
    return render_template("pergunta.html", perguntas=lista_perguntas, usuarios=Usuario.query.all(), anuncios=Anuncio.query.all(), perg_edit=perg_edit, titulo="Perguntas")

@app.route("/pergunta/criar", methods=["POST"])
@login_required
def criar_pergunta():
    nova_pergunta = Pergunta(usuario_id=request.form.get("usuario_id"), anuncio_id=request.form.get("anuncio_id"), texto=request.form.get("texto"))
    db.session.add(nova_pergunta)
    db.session.commit()
    return redirect(url_for("pergunta"))

@app.route("/pergunta/editar/<int:id>", methods=["POST"])
@login_required
def editar_pergunta(id):
    obj = Pergunta.query.get(id)
    if obj:
        obj.usuario_id = request.form.get("usuario_id")
        obj.anuncio_id = request.form.get("anuncio_id")
        obj.texto = request.form.get("texto")
        db.session.commit()
    return redirect(url_for("pergunta"))

@app.route("/pergunta/deletar/<int:id>")
@login_required
def deletar_pergunta(id):
    obj = Pergunta.query.get(id)
    if obj:
        db.session.delete(obj)
        db.session.commit()
    return redirect(url_for("pergunta"))

# --- RESPOSTA ---
@app.route("/respostas")
def resposta():
    lista_respostas = Resposta.query.all()
    edit_id = request.args.get('edit')
    resp_edit = Resposta.query.get(edit_id) if edit_id else None
    return render_template("resposta.html", respostas=lista_respostas, perguntas=Pergunta.query.all(), usuarios=Usuario.query.all(), resp_edit=resp_edit, titulo="Respostas")

@app.route("/resposta/criar", methods=["POST"])
@login_required
def criar_resposta():
    nova_resposta = Resposta(pergunta_id=request.form.get("pergunta_id"), usuario_id=request.form.get("usuario_id"), texto=request.form.get("texto"))
    db.session.add(nova_resposta)
    db.session.commit()
    return redirect(url_for("resposta"))

@app.route("/resposta/editar/<int:id>", methods=["POST"])
@login_required
def editar_resposta(id):
    obj = Resposta.query.get(id)
    if obj:
        obj.pergunta_id = request.form.get("pergunta_id")
        obj.usuario_id = request.form.get("usuario_id")
        obj.texto = request.form.get("texto")
        db.session.commit()
    return redirect(url_for("resposta"))

@app.route("/resposta/deletar/<int:id>")
@login_required
def deletar_resposta(id):
    obj = Resposta.query.get(id)
    if obj:
        db.session.delete(obj)
        db.session.commit()
    return redirect(url_for("resposta"))

# --- COMPRA ---
@app.route("/compras")
@login_required
def compra():
    lista_compras = Compra.query.all()
    edit_id = request.args.get('edit')
    compra_edit = Compra.query.get(edit_id) if edit_id else None
    return render_template("compra.html", compras=lista_compras, usuarios=Usuario.query.all(), anuncios=Anuncio.query.all(), compra_edit=compra_edit, titulo="Compras")

@app.route("/compra/criar", methods=["POST"])
@login_required
def criar_compra():

    anuncio_id = int(request.form.get("anuncio_id"))
    quantidade = int(request.form.get("quantidade"))

    anuncio = Anuncio.query.get(anuncio_id)

    valor_total = float(anuncio.preco) * quantidade

    nova_compra = Compra(
        usuario_id=request.form.get("usuario_id"),
        anuncio_id=anuncio_id,
        quantidade=quantidade,
        valor_total=valor_total
    )

    db.session.add(nova_compra)
    db.session.commit()

    return redirect(url_for("compra"))

@app.route("/compra/editar/<int:id>", methods=["POST"])
@login_required
def editar_compra(id):
    obj = Compra.query.get(id)
    if obj:
        obj.usuario_id = request.form.get("usuario_id")
        obj.anuncio_id = request.form.get("anuncio_id")
        obj.quantidade = int(request.form.get("quantidade"))
        obj.valor_total = float(request.form.get("valor_total"))
        db.session.commit()
    return redirect(url_for("compra"))

@app.route("/compra/deletar/<int:id>")
@login_required
def deletar_compra(id):
    obj = Compra.query.get(id)
    if obj:
        db.session.delete(obj)
        db.session.commit()
    return redirect(url_for("compra"))

# --- FAVORITOS ---
@app.route("/favoritos")
def favoritos():
    lista_favoritos = Favorito.query.all()
    edit_id = request.args.get('edit')
    fav_edit = Favorito.query.get(edit_id) if edit_id else None
    return render_template("favoritos.html", favoritos=lista_favoritos, usuarios=Usuario.query.all(), anuncios=Anuncio.query.all(), fav_edit=fav_edit, titulo="Favoritos")

@app.route("/favorito/criar", methods=["POST"])
@login_required
def criar_favorito():
    novo_favorito = Favorito(usuario_id=request.form.get("usuario_id"), anuncio_id=request.form.get("anuncio_id"))
    db.session.add(novo_favorito)
    db.session.commit()
    return redirect(url_for("favoritos"))

@app.route("/favorito/editar/<int:id>", methods=["POST"])
@login_required
def editar_favorito(id):
    obj = Favorito.query.get(id)
    if obj:
        obj.usuario_id = request.form.get("usuario_id")
        obj.anuncio_id = request.form.get("anuncio_id")
        db.session.commit()
    return redirect(url_for("favoritos"))

@app.route("/favorito/deletar/<int:id>")
@login_required
def deletar_favorito(id):
    obj = Favorito.query.get(id)
    if obj:
        db.session.delete(obj)
        db.session.commit()
    return redirect(url_for("favoritos"))

# --- RELATÓRIOS ---
@app.route('/relatorios/compras')
def relatorio_compras():
    return render_template('relatorio_compras.html', compras=Compra.query.all())

@app.route('/relatorios/vendas')
def relatorio_vendas():
    return render_template('relatorio_vendas.html', vendas=Compra.query.all())

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        senha = request.form.get("senha")
        
        user = Usuario.query.filter_by(email=email).first()
        
        if user and user.senha == senha:
            login_user(user)
            return redirect(url_for("index"))
        
        flash("E-mail ou senha incorretos.")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))

if __name__ == '__main__':
    app.run(debug=True)