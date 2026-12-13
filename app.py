# -*- coding: utf-8 -*-
"""
Borboleta Estudio Criativo — gestao da empresa (impressao 3D).
Pedidos, clientes, produtos & precificacao, estoque e financeiro.
"""
import base64
import io
import math
import os
import sys
from datetime import date, datetime, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
from streamlit.delta_generator import DeltaGenerator


# O Streamlit le "$...$" como formula matematica: "R$ 10 ... R$ 20" virava texto embaralhado.
# Nos textos simples (sem HTML), o "$" passa a aparecer sempre como cifrao.
def _cifrao_literal(funcao, tem_html, metodo):
    pos = 1 if metodo else 0  # metodo da classe: o 1o argumento e a propria coluna/container

    def envolvida(*args, **kwargs):
        com_html = tem_html and (kwargs.get("unsafe_allow_html") or (len(args) > pos + 1 and args[pos + 1] is True))
        if len(args) > pos and isinstance(args[pos], str) and not com_html:
            texto = args[pos].replace("\\$", "$").replace("$", "\\$")
            args = args[:pos] + (texto,) + args[pos + 1:]
        return funcao(*args, **kwargs)
    envolvida._cifrao = True
    return envolvida


# O app.py roda de novo a cada clique, mas o modulo streamlit nao: so envolve uma vez
if not getattr(st.markdown, "_cifrao", False):
    for _nome, _html in [("markdown", True), ("caption", True), ("success", False), ("info", False),
                         ("warning", False), ("error", False)]:
        setattr(DeltaGenerator, _nome, _cifrao_literal(getattr(DeltaGenerator, _nome), _html, True))
        setattr(st, _nome, _cifrao_literal(getattr(st, _nome), _html, False))
    st.toast = _cifrao_literal(st.toast, False, False)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

import database as db

# --- Identidade visual (Manual da marca v1.1, out/2026) ---
ASSETS = os.path.join(BASE_DIR, "assets")
LOGO_FUNDO_AZUL = os.path.join(ASSETS, "logo-fundo-azul.png")    # versao principal (nome branco)
LOGO_FUNDO_CLARO = os.path.join(ASSETS, "logo-fundo-claro.png")  # nome em azul, p/ fundo branco
SIMBOLO = os.path.join(ASSETS, "simbolo.png")                    # B com asas
SLOGAN = "Feito para transformar."
VERSAO = "1.53 · 13/12/2026"  # atualizar a cada publicacao: aparece no login e no menu

AZUL = "#190A76"      # fundo principal, textos
ROSA = "#F1287C"      # o B e titulos grandes
LARANJA = "#FF5110"   # asas e destaques
VERDE = "#4BB74F"     # assinatura
ROXO = "#9428B3"      # asas
LILAS = "#D2CBF4"     # textos de apoio sobre o azul
LAVANDA = "#EEEBFC"   # quadros e detalhes sobre o branco
# Papeis semanticos usados nas telas
VERMELHO = LARANJA    # despesas / alerta
AMBAR = ROSA          # a receber

# --- Page Config (DEVE vir antes de qualquer outro comando st) ---
st.set_page_config(
    page_title="Borboleta · Estúdio Criativo",
    page_icon=Image.open(SIMBOLO),
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap');

    /* Fonte da marca em tudo, menos nos icones do Streamlit */
    html, body, .stApp *:not([data-testid="stIconMaterial"]):not(code):not(pre) {{
        font-family: 'Plus Jakarta Sans', 'Source Sans Pro', sans-serif;
    }}
    .stApp h1 {{ color:{AZUL}; font-weight:800; letter-spacing:-.01em; }}
    .stApp h2, .stApp h3, .stApp h4, .stApp h5 {{ color:{AZUL}; font-weight:700; }}

    /* Camadas: faixas nas cores da marca (no branco, a primeira e azul) */
    .camadas {{ display:flex; gap:4px; margin:-6px 0 18px 0; }}
    .camadas span {{ height:6px; width:44px; border-radius:3px; }}
    .slogan {{ color:{ROXO}; font-weight:600; margin:-4px 0 4px 0; }}

    /* Cartoes de numeros */
    .card {{ background:#FFFFFF; border:1px solid {LAVANDA}; border-radius:14px; padding:14px 16px;
             box-shadow:0 1px 3px rgba(25,10,118,.07); margin-bottom:10px; }}
    .card-t {{ color:{ROXO}; font-size:.72em; font-weight:700; text-transform:uppercase; letter-spacing:.08em; }}
    .card-v {{ color:{AZUL}; font-size:1.45em; font-weight:800; margin-top:2px; }}
    .card-s {{ color:#6B6597; font-size:.8em; margin-top:2px; }}

    /* Barra lateral no azul da marca */
    section[data-testid="stSidebar"] {{ background-color:{AZUL}; }}
    section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label {{ color:#FFFFFF; }}
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{ color:{LILAS}; }}
    section[data-testid="stSidebar"] hr {{ border-color:rgba(255,255,255,.15); }}
    section[data-testid="stSidebar"] [data-testid="stIconMaterial"] {{ color:#FFFFFF; }}
    section[data-testid="stSidebar"] .stButton button {{ justify-content:flex-start; border-radius:10px; }}
    section[data-testid="stSidebar"] button[kind="secondary"],
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] {{
        background:transparent; border:1px solid rgba(255,255,255,.16); color:#FFFFFF; }}
    section[data-testid="stSidebar"] button[kind="secondary"]:hover,
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover {{
        background:rgba(255,255,255,.08); border-color:{ROSA}; color:#FFFFFF; }}
    section[data-testid="stSidebar"] button[kind="primary"],
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {{
        background:{ROSA}; border-color:{ROSA}; color:#FFFFFF; font-weight:700; }}
    section[data-testid="stSidebar"] [data-testid="stAlert"] {{ background:#FFE4EC; border-radius:10px; }}
    section[data-testid="stSidebar"] [data-testid="stAlert"] p {{ color:#7A1630; font-weight:600; }}
</style>
""", unsafe_allow_html=True)


def camadas(fundo_azul=False):
    # Manual: no azul a primeira faixa e branca; no branco, ela e azul
    cores = ["#FFFFFF" if fundo_azul else AZUL, ROSA, LARANJA, VERDE, ROXO]
    return '<div class="camadas">' + "".join(f'<span style="background:{c}"></span>' for c in cores) + "</div>"


def titulo(texto, slogan=False):
    """Titulo de pagina no padrao da marca: titulo + faixas 'camadas'."""
    st.title(texto)
    if slogan:
        st.markdown(f'<div class="slogan">{SLOGAN}</div>', unsafe_allow_html=True)
    st.markdown(camadas(), unsafe_allow_html=True)


# === TELA DE LOGIN ===
def check_password():
    """Retorna True se o usuario esta autenticado."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
        st.session_state.username = ""

    if st.session_state.authenticated:
        return True

    # Tela de entrada no azul da marca, com a versao principal do logo (nome em branco)
    st.markdown(f"""
    <style>
        .stApp {{ background:{AZUL}; }}
        header[data-testid="stHeader"] {{ background:transparent; }}
        .block-container {{ max-width: 430px; padding-top: 3rem; }}
        [data-testid="stForm"] {{ background:#FFFFFF; border:none; border-radius:18px; padding:22px; }}
        .login-slogan {{ text-align:center; color:#FFFFFF; font-size:1.25em; font-weight:700; margin:6px 0 2px 0; }}
        .login-rodape {{ text-align:center; color:{LILAS}; font-size:.82em; margin-top:26px; }}
    </style>
    """, unsafe_allow_html=True)
    _, c_logo, _ = st.columns([1, 3, 1])
    c_logo.image(LOGO_FUNDO_AZUL, use_container_width=True)
    st.markdown(f'<div class="login-slogan">{SLOGAN}</div>'
                f'<div style="display:flex;justify-content:center;">{camadas(fundo_azul=True)}</div>',
                unsafe_allow_html=True)

    with st.form("login_form"):
        usuario = st.text_input("👤 Usuário", placeholder="Digite seu nome")
        senha = st.text_input("🔒 Senha", type="password", placeholder="Digite sua senha")
        submitted = st.form_submit_button("Entrar", type="primary", use_container_width=True)

        if submitted:
            usuario_lower = usuario.strip().lower()
            try:
                senhas = dict(st.secrets["passwords"])
            except Exception:
                senhas = {}

            if not senhas:
                # Fecha o acesso se as senhas nao estiverem nos Secrets (sem senha reserva)
                print("[ACESSO] FALHA senhas nao configuradas nos Secrets", flush=True)
                st.error("Login indisponível: as senhas não estão configuradas nos Secrets do app.")
            elif usuario_lower in senhas and senha == senhas[usuario_lower]:
                st.session_state.authenticated = True
                st.session_state.username = usuario_lower.capitalize()
                st.rerun()
            else:
                print(f"[ACESSO] FALHA login usuario='{usuario_lower}'", flush=True)
                st.error("Usuário ou senha incorretos.")

    st.markdown(f'<div class="login-rodape">🔒 Acesso restrito a Luana e Tayrone<br>versão {VERSAO}</div>',
                unsafe_allow_html=True)
    return False


if not check_password():
    st.stop()


# --- Sync: puxa dados mais recentes do GitHub (na nuvem) ---
from sync import (pull_database, push_database, is_cloud, get_last_sync_status,  # noqa: E402
                  importar_pendentes, diagnostico, tem_pendencia, reconectar)

if is_cloud() and "db_pulled" not in st.session_state:
    pull_database()
    st.session_state.db_pulled = True
elif is_cloud() and reconectar():
    # O app foi atualizado com esta tela aberta: o que ficou so no servidor foi enviado agora
    st.toast("☁️ Reconectado à nuvem: alterações salvas.", icon="✅")

db.init_db()
USUARIO = st.session_state.get("username", "")

# --- Cargas de dados deixadas no repositorio de dados (importar/*.json), uma vez por sessao ---
if is_cloud() and "importacao_feita" not in st.session_state:
    st.session_state.importacao_feita = True
    try:
        st.session_state["importacao_msgs"] = importar_pendentes(db.aplicar_importacao)
    except Exception as _e:
        print(f"[IMPORTACAO] erro: {_e}", flush=True)

# --- Despesas fixas: lanca os meses que faltam (ate o mes que vem), uma vez por sessao ---
if "fixas_geradas" not in st.session_state:
    st.session_state.fixas_geradas = True
    try:
        if db.gerar_despesas_fixas() and is_cloud():
            push_database()
    except Exception as _e:
        print(f"[FIXAS] erro: {_e}", flush=True)

# --- Custo das pecas nos pedidos = custo atual do catalogo (uma vez por sessao; depois, a cada salvamento) ---
if "custos_sincronizados" not in st.session_state:
    st.session_state.custos_sincronizados = True
    try:
        if db.sincronizar_custos_pedidos() and is_cloud():
            push_database()
    except Exception as _e:
        print(f"[CUSTOS] erro: {_e}", flush=True)

if "acesso_logado" not in st.session_state:
    st.session_state.acesso_logado = True
    try:
        db.registrar_acesso(USUARIO)
        print(f"[ACESSO] OK usuario='{USUARIO}'", flush=True)
        if is_cloud():
            push_database()
    except Exception as _e:
        print(f"[ACESSO] erro ao registrar: {_e}", flush=True)


# =====================================================================
# Utilidades
# =====================================================================

MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
EMOJI_STATUS = {"Orçamento": "📝", "Confirmado": "📌", "Produzindo": "🖨️", "Pronto": "📦",
                "Entregue": "✅", "Cancelado": "❌"}
DINHEIRO = "R$ %.2f"


def salvo(msg="Salvo!"):
    """Envia o banco para a nuvem (quando publicado) e avisa."""
    # Recria as tabelas editaveis do zero (edicoes antigas nao "pulam" para outra linha)
    st.session_state["ed_v"] = st.session_state.get("ed_v", 0) + 1
    try:
        # Qualquer mudanca (catalogo, insumos, filamentos, configuracoes) reflete no custo/lucro dos pedidos
        db.sincronizar_custos_pedidos()
    except Exception as e:
        print(f"[CUSTOS] sincronizacao falhou: {e}", flush=True)
    if is_cloud():
        try:
            ok = push_database()
            erro = None if ok else get_last_sync_status().get("msg", "?")
        except Exception as e:
            erro = str(e)
        if erro:
            # Aviso fixo no topo da proxima tela (o balaozinho some rapido demais)
            st.session_state["falha_nuvem"] = (f"⚠️ **{msg.rstrip('!')}**, mas **não foi para a nuvem** ({erro}). "
                                               "Não feche o app: clique em **☁️ Tentar salvar agora** na barra lateral.")
            st.toast(f"Erro ao salvar na nuvem: {erro}", icon="❌")
            return
    st.toast(msg, icon="✅")


def ev():
    """Versao das tabelas editaveis (muda a cada salvamento)."""
    return st.session_state.get("ed_v", 0)


def brl(v):
    v = v or 0
    s = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"-R$ {s}" if v < 0 else f"R$ {s}"


def fmt_data(s):
    if not s:
        return "—"
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return str(s)


def para_data(s):
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def mes_label(ym):
    y, m = ym.split("-")
    return f"{MESES[int(m) - 1]}/{y}"


def lista_meses(n=24):
    hoje = date.today()
    y, m = hoje.year, hoje.month
    out = []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        m -= 1
        if m == 0:
            m, y = 12, y - 1
    return out


def intervalo_mes(ym):
    y, m = map(int, ym.split("-"))
    ini = date(y, m, 1)
    prox = date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)
    return ini.isoformat(), (prox - timedelta(days=1)).isoformat()


TODOS_MESES = "todos"


def meses_do_estudio():
    """Meses do 1o registro da Borboleta ate o ultimo (parcelas futuras), sempre incluindo o mes atual."""
    atual = date.today().strftime("%Y-%m")
    primeiro, ultimo = db.periodo_registros()
    primeiro = min(primeiro or atual, atual)
    ultimo = max(ultimo or atual, atual)
    meses, ym = [], primeiro
    while ym <= ultimo:
        meses.append(ym)
        y, m = map(int, ym.split("-"))
        ym = f"{y + (m == 12):04d}-{1 if m == 12 else m + 1:02d}"
    return meses


def seletor_mes(key, com_todos=False):
    """Mes escolhido ('YYYY-MM'), do mais novo (parcelas futuras) ao inicio; abre no mes atual."""
    meses = list(reversed(meses_do_estudio()))
    opcoes = ([TODOS_MESES] if com_todos else []) + meses
    atual = date.today().strftime("%Y-%m")
    if st.session_state.get(key) not in opcoes:
        st.session_state[key] = atual
    return st.selectbox("Mês", opcoes, key=key,
                        format_func=lambda m: "📊 Todos os meses (desde o início)" if m == TODOS_MESES
                        else mes_label(m) + (" · mês atual" if m == atual else ""))


def _num(v, padrao=0.0):
    try:
        if v is None or pd.isna(v):
            return padrao
        return float(v)
    except (TypeError, ValueError):
        return padrao


def _txt(v):
    if v is None:
        return ""
    try:
        if pd.isna(v):
            return ""
    except (TypeError, ValueError):
        pass
    return str(v).strip()


def _bool(v):
    try:
        return bool(v) and not pd.isna(v)
    except (TypeError, ValueError):
        return bool(v)


def card(titulo, valor, cor=ROXO, sub=""):
    return (f'<div class="card" style="border-left:5px solid {cor}">'
            f'<div class="card-t">{titulo}</div><div class="card-v">{valor}</div>'
            f'<div class="card-s">{sub or "&nbsp;"}</div></div>')


def card_saldo():
    """Cartao do saldo: enquanto as vendas nao cobrem o que os socios pagaram, mostra o valor a recuperar."""
    saldo = db.saldo_caixa()
    if saldo < 0:
        return ("Investido pelos sócios (a recuperar)", brl(-saldo), ROXO,
                "pago por vocês e ainda não devolvido pelas vendas")
    return ("Saldo em caixa", brl(saldo), VERDE, "investimento recuperado · já entrou e já foi pago")


def linha_cards(cards):
    for col, c in zip(st.columns(len(cards)), cards):
        col.markdown(card(*c), unsafe_allow_html=True)


def opcoes_filamentos(apenas_ativos=True):
    return {f"#{f['id']} {db.nome_filamento(f)}": f for f in db.listar("filamentos", apenas_ativos)}


def opcoes_impressoras(apenas_ativos=True):
    return {f"#{i['id']} {i['nome']}": i for i in db.listar("impressoras", apenas_ativos)}


def opcoes_insumos(apenas_ativos=True, so_extras=False, incluir_ids=()):
    """Insumos para escolher. so_extras: so os marcados como 'Item extra?' no Estoque
    (mais os de incluir_ids, ja ligados ao produto, para nao sumirem do custo)."""
    return {f"{i['nome']} · {brl(i['custo_unit'] or 0)}/{i['unidade'] or 'un'} (#{i['id']})": i
            for i in db.listar("insumos", apenas_ativos)
            if not so_extras or (i.get("item_extra") if i.get("item_extra") is not None else 1)
            or i["id"] in incluir_ids}


def itens_insumos(df, opcoes):
    """Linhas de um editor 'Insumo / Qtd por peça' -> [(insumo, qtd)] (sem vazios; repetidos somados)."""
    soma = {}
    for _, r in df.iterrows():
        ins = opcoes.get(_txt(r.get("Insumo")))
        qtd = _num(r.get("Qtd por peça"))
        if ins and qtd > 0:
            soma[ins["id"]] = (ins, soma.get(ins["id"], (ins, 0))[1] + qtd)
    return list(soma.values())


def data_uri(jpeg):
    """Imagem JPEG em bytes -> texto que a coluna de imagem da tabela entende."""
    return "data:image/jpeg;base64," + base64.b64encode(jpeg).decode() if jpeg else None


# Editor de foto (escolher, colar ou arrastar + recorte quadrado): componente proprio em componentes/colar_foto
_colar_foto = components.declare_component("colar_foto", path=os.path.join(BASE_DIR, "componentes", "colar_foto"))


def editor_foto(key, botao="💾 Salvar foto", texto_ok=""):
    """Mostra o editor de foto e devolve os bytes do recorte quadrado confirmado (ou None)."""
    v = _colar_foto(key=key, default=None, botao=botao, texto_ok=texto_ok)
    if isinstance(v, dict) and str(v.get("data", "")).startswith("data:image"):
        try:
            return base64.b64decode(v["data"].split(",", 1)[1])
        except Exception:
            return None
    return None


def rotulo_por_id(opcoes, item_id):
    if item_id is None:
        return None
    return next((k for k, v in opcoes.items() if v["id"] == item_id), None)


def impressora_padrao():
    imps = db.listar("impressoras", apenas_ativos=True)
    return imps[0] if imps else None


def layout_grafico(fig, altura=340):
    fig.update_layout(height=altura, margin=dict(l=10, r=10, t=30, b=10), separators=",.",
                      font=dict(family="Plus Jakarta Sans, sans-serif", color=AZUL),
                      legend=dict(orientation="h", y=1.12), plot_bgcolor="rgba(0,0,0,0)",
                      paper_bgcolor="rgba(0,0,0,0)")
    return fig


def aplicar_edicoes(tabela, df_editado, converter):
    """Salva um st.data_editor com colunas 'id' e 'Excluir?'. Retorna (alterados, excluidos)."""
    alterados = excluidos = 0
    for _, r in df_editado.iterrows():
        rid = int(r["id"])
        if _bool(r.get("Excluir?")):
            db.excluir(tabela, rid)
            excluidos += 1
            continue
        dados = converter(r)
        if dados:
            db.atualizar(tabela, rid, dados)
            alterados += 1
    return alterados, excluidos


SEM_CLIENTE = "— sem cliente —"


def _data_iso(v):
    """Valor de uma coluna de data do data_editor (texto ISO, date ou vazio) -> 'YYYY-MM-DD' ou None."""
    if v is None or (isinstance(v, float) and pd.isna(v)) or v == "":
        return None
    return v.isoformat()[:10] if hasattr(v, "isoformat") else str(v)[:10]


def _salvar_pedidos_editados(chave, ids, cli_rot, status_rot):
    """Salva na hora o que foi editado na tabela de pedidos, pelo mesmo caminho do formulario
    (estoque e recebimento no Financeiro sao sincronizados)."""
    mudancas = (st.session_state.get(chave) or {}).get("edited_rows", {})
    feitos = []
    for linha, campos in mudancas.items():
        pid = int(ids[int(linha)])
        pedido, itens = db.obter_pedido(pid)
        if not pedido:
            continue
        p = {k: pedido.get(k) for k in ["cliente_id", "data", "prazo", "status", "canal", "forma_pagamento",
                                         "desconto", "frete", "valor_recebido", "obs"]}
        total = (sum((i["qtd"] or 0) * (i["preco_unit"] or 0) for i in itens)
                 - (pedido.get("desconto") or 0) + (pedido.get("frete") or 0))
        for col, v in campos.items():
            if col == "Cliente" and v in cli_rot:
                p["cliente_id"] = cli_rot[v]
            elif col == "Data" and _data_iso(v):
                p["data"] = _data_iso(v)
            elif col == "Prazo":
                p["prazo"] = _data_iso(v)
            elif col == "Status" and v in status_rot:
                p["status"] = status_rot[v]
            elif col == "Canal":
                p["canal"] = _txt(v)
            elif col == "Pagamento":
                p["forma_pagamento"] = _txt(v)
            elif col == "Recebido":
                p["valor_recebido"] = max(0.0, _num(v))
            elif col == "💰 Pago" and "Recebido" not in campos:
                p["valor_recebido"] = total if _bool(v) else 0.0
        db.salvar_pedido(p, itens, pid, USUARIO)
        feitos.append(f"#{pid}")
    if feitos:
        st.session_state["ped_v"] = st.session_state.get("ped_v", 0) + 1  # o formulario abaixo recarrega
        salvo(f"Pedido {', '.join(feitos)} salvo!")


def _salvar_notas_patrimonio(chave, chaves):
    """Salva na hora a observacao editada na tabela de patrimonio."""
    mudancas = (st.session_state.get(chave) or {}).get("edited_rows", {})
    feitos = 0
    for linha, campos in mudancas.items():
        if "Observação" in campos:
            db.salvar_nota_patrimonio(chaves[int(linha)], _txt(campos["Observação"]))
            feitos += 1
    if feitos:
        salvo("Observação salva!")


COLUNAS_INSUMO = {"Insumo": "nome", "Unidade": "unidade", "Custo un.": "custo_unit", "Mínimo": "estoque_minimo",
                  "Ativo": "ativo", "Item extra?": "item_extra"}


def _salvar_insumos_editados(chave, ids):
    """Salva na hora o que foi editado na tabela de insumos do Estoque."""
    mudancas = (st.session_state.get(chave) or {}).get("edited_rows", {})
    nomes = []
    for linha, campos in mudancas.items():
        dados = {}
        for col, v in campos.items():
            campo = COLUNAS_INSUMO.get(col)
            if campo in ("nome", "unidade"):
                if _txt(v):
                    dados[campo] = _txt(v)
            elif campo in ("custo_unit", "estoque_minimo"):
                dados[campo] = _num(v)
            elif campo in ("ativo", "item_extra"):
                dados[campo] = 1 if _bool(v) else 0
        if dados:
            iid = int(ids[int(linha)])
            db.atualizar("insumos", iid, dados)
            nomes.append((db.obter("insumos", iid) or {}).get("nome", ""))
    if nomes:
        salvo(f"Insumo salvo: {', '.join(nomes)}")


CAMPOS_CUSTO = {"Tipo", "Impressora", "Gramas", "Horas", "Min. trabalho", "Outros extras"}


def margem_do_preco(preco, custo, taxa_venda):
    """Margem % que leva o custo ate o preco (inverso de db.preco_sugerido). None se nao da para calcular."""
    if not custo or custo <= 0 or not preco:
        return None
    return round((preco * (1 - (taxa_venda or 0) / 100) / custo - 1) * 100, 1)


def _aplicar_edicao_produto(pid, campos, fils_todos, imps_todas, cfg, medias):
    """Grava as colunas editadas de um produto e mantem preco e margem coerentes:
    mudou o preco -> recalcula a margem; mudou a margem -> recalcula o preco (arredondado em ,90);
    mudou algo do custo -> o preco fica e a margem acompanha. Retorna o nome (ou None se nada mudou)."""
    dados = {}
    for col, v in campos.items():
        if col == "Produto" and _txt(v):
            dados["nome"] = _txt(v)
        elif col == "Categoria":
            dados["categoria"] = _txt(v)
        elif col == "Tipo" and _txt(v):
            dados["tipo_filamento"] = _txt(v)
        elif col == "Filamento":
            f = fils_todos.get(_txt(v))
            dados["filamento_id"] = f["id"] if f else None
        elif col == "Impressora":
            i = imps_todas.get(_txt(v))
            dados["impressora_id"] = i["id"] if i else None
        elif col in ("Gramas", "Horas", "Min. trabalho", "Outros extras", "Margem %", "Preço venda", "Mínimo"):
            dados[{"Gramas": "gramas", "Horas": "horas_impressao", "Min. trabalho": "minutos_trabalho",
                   "Outros extras": "custo_extra", "Margem %": "margem_pct", "Preço venda": "preco_venda",
                   "Mínimo": "estoque_minimo"}[col]] = _num(v)
        elif col == "Ativo":
            dados["ativo"] = 1 if _bool(v) else 0
    if not dados:
        return None
    db.atualizar("produtos", pid, dados)
    p = db.obter("produtos", pid)
    custo = db.custo_produto(p, cfg, medias)["total"]
    taxa = cfg["taxa_venda"]
    if "Preço venda" in campos or (CAMPOS_CUSTO & set(campos) and "Margem %" not in campos):
        mg = margem_do_preco(p["preco_venda"], custo, taxa)
        if mg is not None:
            db.atualizar("produtos", pid, {"margem_pct": mg})
    elif "Margem %" in campos and custo > 0:
        novo = arredondar_preco(db.preco_sugerido(custo, p["margem_pct"], taxa))
        db.atualizar("produtos", pid, {"preco_venda": novo})
    return p["nome"]


def _salvar_produtos_editados(chave, ids, fils_todos, imps_todas, cfg, medias):
    """Salva na hora o que foi editado na tabela do catalogo."""
    mudancas = (st.session_state.get(chave) or {}).get("edited_rows", {})
    nomes = [n for n in (_aplicar_edicao_produto(int(ids[int(linha)]), campos, fils_todos, imps_todas, cfg, medias)
                         for linha, campos in mudancas.items()) if n]
    if nomes:
        salvo(f"Catálogo atualizado: {', '.join(nomes)}")


def _salvar_pecas_editadas(chave, ids, fils_todos, imps_todas, cfg, medias):
    """Salva na hora a tabela de pecas prontas: 'Prontas' vira um ajuste de estoque (fica no historico);
    categoria, minimo e preco vao para o catalogo (preco recalcula a margem)."""
    mudancas = (st.session_state.get(chave) or {}).get("edited_rows", {})
    nomes = []
    for linha, campos in mudancas.items():
        pid = int(ids[int(linha)])
        if "Prontas" in campos:
            p = db.obter("produtos", pid)
            dif = int(_num(campos["Prontas"])) - int(p["estoque_pronto"] or 0)
            if dif:
                db.ajustar_estoque("produto", pid, dif, "Conferência (tabela de peças prontas)")
                nomes.append(p["nome"])
        outros = {k: v for k, v in campos.items() if k != "Prontas"}
        nome = _aplicar_edicao_produto(pid, outros, fils_todos, imps_todas, cfg, medias) if outros else None
        if nome and nome not in nomes:
            nomes.append(nome)
    if nomes:
        salvo(f"Atualizado: {', '.join(nomes)}")


COLUNAS_CLIENTE = {"Nome": "nome", "WhatsApp": "telefone", "Instagram": "instagram", "E-mail": "email",
                   "CEP": "cep", "Rua": "endereco", "Número": "numero", "Complemento": "complemento",
                   "Bairro": "bairro", "Cidade": "cidade", "UF": "uf", "Ponto de referência": "referencia",
                   "Obs": "obs"}


def _salvar_clientes_editados(chave, ids):
    """Salva na hora o que foi editado na tabela de clientes (o pedido mostra o cliente pelo id, entao muda junto)."""
    mudancas = (st.session_state.get(chave) or {}).get("edited_rows", {})
    nomes = []
    for linha, campos in mudancas.items():
        dados = {COLUNAS_CLIENTE[c]: _txt(v) for c, v in campos.items() if c in COLUNAS_CLIENTE}
        if "nome" in dados and not dados["nome"]:
            del dados["nome"]  # nome apagado sem querer: mantem o anterior
        if dados:
            cid = int(ids[int(linha)])
            db.atualizar("clientes", cid, dados)
            nomes.append((db.obter("clientes", cid) or {}).get("nome", ""))
    if nomes:
        salvo(f"Cliente salvo: {', '.join(nomes)}")


# =====================================================================
# Menu lateral
# =====================================================================

PG_INICIO = "🏠 Início"
PG_PLANEJAMENTO = "📋 Planejamento"
PG_PEDIDOS = "🧾 Pedidos"
PG_CLIENTES = "👥 Clientes"
PG_PRODUTOS = "🏷️ Produtos & Preços"
PG_ESTOQUE = "📦 Estoque"
PG_FINANCEIRO = "💰 Financeiro"
PG_INVEST = "📈 Investimento"
PG_CONFIG = "⚙️ Configurações"
PAGINAS = [PG_INICIO, PG_PLANEJAMENTO, PG_PEDIDOS, PG_CLIENTES, PG_PRODUTOS, PG_ESTOQUE, PG_FINANCEIRO, PG_INVEST, PG_CONFIG]

if "pagina" not in st.session_state:
    st.session_state.pagina = PG_INICIO

with st.sidebar:
    _, _c_logo, _ = st.columns([1, 5, 1])
    _c_logo.image(LOGO_FUNDO_AZUL, use_container_width=True)
    st.markdown(camadas(fundo_azul=True), unsafe_allow_html=True)
    for _p in PAGINAS:
        if st.button(_p, key=f"nav_{_p}", use_container_width=True,
                     type="primary" if _p == st.session_state.pagina else "secondary"):
            st.session_state.pagina = _p
            st.rerun()
    st.divider()
    if is_cloud() and get_last_sync_status().get("ok") is False:
        st.error(f"☁️ {get_last_sync_status().get('msg')}")
    if is_cloud() and tem_pendencia():
        st.warning("☁️ Há alterações que ainda **não foram para a nuvem**.")
        if st.button("☁️ Tentar salvar agora", key="retry_push", use_container_width=True):
            salvo("Tudo salvo na nuvem!")
            st.rerun()
    st.caption(f"Olá, {USUARIO}! · {SLOGAN}")
    st.caption(f"versão {VERSAO}")
    if st.button("Sair", key="logout", use_container_width=True):
        for _k in list(st.session_state.keys()):
            del st.session_state[_k]
        st.rerun()


# =====================================================================
# 📋 Planejamento (producao e to-dos)
# =====================================================================

TIPO_EMOJI = {"Produção": "🖨️", "Orçamento": "💬", "Teste": "🧪", "Compra": "🛒", "Outro": "📌"}
SEM_PRODUTO = "— sem produto —"


def _rotulos_tarefa():
    """Rotulos para os seletores: produtos, clientes e tipos (emoji + nome)."""
    prod_rot = {SEM_PRODUTO: None}
    prod_rot.update({p["nome"]: p["id"] for p in db.listar("produtos")})
    cli_rot = {SEM_CLIENTE: None}
    cli_rot.update({c["nome"]: c["id"] for c in db.listar("clientes")})
    tipo_rot = {f"{TIPO_EMOJI.get(t, '')} {t}": t for t in db.TIPOS_TAREFA}
    return prod_rot, cli_rot, tipo_rot


def form_nova_tarefa(key):
    prod_rot, cli_rot, tipo_rot = _rotulos_tarefa()
    eu = (USUARIO or "").capitalize()
    with st.form(f"form_tarefa_{key}", clear_on_submit=True):
        desc = st.text_input("O que fazer *", placeholder="Ex.: Produzir chaveiros · Passar orçamento para… · Testar…")
        a, b, c = st.columns(3)
        tipo = a.selectbox("Tipo", list(tipo_rot))
        resp = b.selectbox("Responsável", db.RESPONSAVEIS,
                           index=db.RESPONSAVEIS.index(eu) if eu in db.RESPONSAVEIS else 2)
        prazo = c.date_input("Prazo", value=None, format="DD/MM/YYYY")
        a, b, c = st.columns([2, 1, 2])
        prod = a.selectbox("Produto (opcional)", list(prod_rot))
        qtd = b.number_input("Quantidade", min_value=0, step=1, help="Para tarefas de produção")
        cli = c.selectbox("Cliente (opcional)", list(cli_rot))
        if st.form_submit_button("➕ Adicionar tarefa", type="primary", use_container_width=True):
            if not desc.strip():
                st.error("Escreva o que precisa ser feito.")
            else:
                db.inserir("tarefas", {
                    "tipo": tipo_rot[tipo], "descricao": desc.strip(), "produto_id": prod_rot[prod],
                    "qtd": int(qtd), "cliente_id": cli_rot[cli], "responsavel": resp,
                    "prazo": prazo.isoformat() if prazo else None, "status": "A fazer",
                    "criado_em": datetime.now().strftime("%Y-%m-%d %H:%M"), "criado_por": USUARIO})
                salvo("Tarefa adicionada!")
                st.rerun()


def _quando(t, hoje):
    if t["status"] == "Feito":
        return f"feita {fmt_data(t['feito_em'])}" if t["feito_em"] else "feita"
    prazo = para_data(t["prazo"])
    if not prazo:
        return "sem prazo"
    if prazo < hoje:
        return f"⚠️ atrasada {(hoje - prazo).days}d"
    if prazo == hoje:
        return "🔔 hoje"
    return f"em {(prazo - hoje).days} dia(s)"


def _salvar_tarefas_editadas(chave, ids, prod_rot, cli_rot, tipo_rot):
    """Salva na hora o que mudou na tabela de tarefas; o ✅ conclui (ou reabre) a tarefa."""
    mudancas = (st.session_state.get(chave) or {}).get("edited_rows", {})
    feitos, extras = [], []
    for linha, campos in mudancas.items():
        tid = int(ids[int(linha)])
        dados = {}
        for col, v in campos.items():
            if col == "O que fazer" and _txt(v):
                dados["descricao"] = _txt(v)
            elif col == "Tipo" and v in tipo_rot:
                dados["tipo"] = tipo_rot[v]
            elif col == "Produto":
                dados["produto_id"] = prod_rot.get(v)
            elif col == "Qtd":
                dados["qtd"] = int(_num(v))
            elif col == "Cliente":
                dados["cliente_id"] = cli_rot.get(v)
            elif col == "Responsável":
                dados["responsavel"] = _txt(v)
            elif col == "Prazo":
                dados["prazo"] = _data_iso(v)
            elif col == "Obs":
                dados["obs"] = _txt(v)
        if dados:
            db.atualizar("tarefas", tid, dados)
        status = None
        if "✅" in campos:
            status = "Feito" if _bool(campos["✅"]) else "A fazer"
        elif campos.get("Situação") in db.STATUS_TAREFA:
            status = campos["Situação"]
        if status:
            extra = db.mudar_status_tarefa(tid, status)
            if extra:
                extras.append(extra)
        if dados or status:
            feitos.append((db.obter("tarefas", tid) or {}).get("descricao", ""))
    if feitos:
        salvo("Tarefa salva: " + "; ".join(feitos) + (" · " + "; ".join(extras) if extras else ""))


def tabela_tarefas(tarefas, chave, compacta=False):
    """Tabela editavel de tarefas (salva na hora). Compacta = so o essencial (para o Inicio)."""
    if not tarefas:
        return
    prod_rot, cli_rot, tipo_rot = _rotulos_tarefa()
    rot_prod = {v: k for k, v in prod_rot.items()}
    rot_cli = {v: k for k, v in cli_rot.items()}
    hoje = date.today()
    df = pd.DataFrame([{
        "✅": t["status"] == "Feito",
        "O que fazer": t["descricao"],
        "Tipo": f"{TIPO_EMOJI.get(t['tipo'], '')} {t['tipo']}",
        "Produto": rot_prod.get(t["produto_id"], SEM_PRODUTO), "Qtd": int(t["qtd"] or 0),
        "Cliente": rot_cli.get(t["cliente_id"], SEM_CLIENTE),
        "Responsável": t["responsavel"] or "", "Prazo": para_data(t["prazo"]),
        "Quando": _quando(t, hoje), "Situação": t["status"], "Obs": t["obs"] or "",
        "Excluir?": False,
    } for t in tarefas])
    ordem = (["✅", "O que fazer", "Tipo", "Responsável", "Prazo", "Quando"] if compacta else
             ["✅", "O que fazer", "Tipo", "Produto", "Qtd", "Cliente", "Responsável", "Prazo", "Quando",
              "Situação", "Obs", "Excluir?"])
    edit = st.data_editor(
        df, hide_index=True, use_container_width=True, key=chave, column_order=ordem, disabled=["Quando"],
        on_change=_salvar_tarefas_editadas, args=(chave, [t["id"] for t in tarefas], prod_rot, cli_rot, tipo_rot),
        column_config={
            "✅": st.column_config.CheckboxColumn(width="small", help="Marque quando concluir"),
            "O que fazer": st.column_config.TextColumn(width="large", required=True),
            "Tipo": st.column_config.SelectboxColumn(options=list(tipo_rot), required=True),
            "Produto": st.column_config.SelectboxColumn(options=list(prod_rot)),
            "Qtd": st.column_config.NumberColumn(min_value=0, step=1, format="%d", width="small"),
            "Cliente": st.column_config.SelectboxColumn(options=list(cli_rot)),
            "Responsável": st.column_config.SelectboxColumn(options=db.RESPONSAVEIS),
            "Prazo": st.column_config.DateColumn(format="DD/MM/YYYY"),
            "Situação": st.column_config.SelectboxColumn(options=db.STATUS_TAREFA, required=True),
        })
    if not compacta:
        marcadas = [t for t, (_, r) in zip(tarefas, edit.iterrows()) if _bool(r.get("Excluir?"))]
        if marcadas and st.button(f"🗑️ Excluir {len(marcadas)} tarefa(s) marcada(s)", key=f"{chave}_excluir"):
            for t in marcadas:
                db.excluir("tarefas", t["id"])
            salvo(f"{len(marcadas)} tarefa(s) excluída(s)")
            st.rerun()


def tarefas_da_semana(tarefas):
    """Abertas que pedem atencao: atrasadas, ate 7 dias, em andamento ou sem prazo."""
    limite = (date.today() + timedelta(days=7)).isoformat()
    return [t for t in tarefas if t["status"] != "Feito"
            and (not t["prazo"] or t["prazo"] <= limite or t["status"] == "Fazendo")]


def pagina_planejamento():
    titulo("📋 Planejamento")
    tarefas = db.listar_tarefas()
    abertas = [t for t in tarefas if t["status"] != "Feito"]
    feitas = [t for t in tarefas if t["status"] == "Feito"]
    hoje = date.today()
    atrasadas = [t for t in abertas if t["prazo"] and t["prazo"] < hoje.isoformat()]
    semana = (hoje - timedelta(days=7)).isoformat()
    linha_cards([
        ("A fazer", str(sum(t["status"] == "A fazer" for t in abertas)), AZUL, ""),
        ("Fazendo", str(sum(t["status"] == "Fazendo" for t in abertas)), LARANJA, ""),
        ("Atrasadas", str(len(atrasadas)), VERMELHO if atrasadas else VERDE,
         "prazo já passou" if atrasadas else "tudo em dia"),
        ("Feitas na semana", str(sum((t["feito_em"] or "") >= semana for t in feitas)), VERDE, "últimos 7 dias"),
    ])
    with st.expander("➕ Nova tarefa", expanded=not abertas):
        form_nova_tarefa("plan")

    f1, f2 = st.columns(2)
    resp = f1.multiselect("Responsável", db.RESPONSAVEIS, key="plan_resp", placeholder="Todos")
    tipos = f2.multiselect("Tipo", db.TIPOS_TAREFA, key="plan_tipo", placeholder="Todos",
                           format_func=lambda t: f"{TIPO_EMOJI.get(t, '')} {t}")

    def filtrar(lista):
        return [t for t in lista if (not resp or t["responsavel"] in resp or t["responsavel"] == "Os dois")
                and (not tipos or t["tipo"] in tipos)]

    st.markdown("#### 🔜 Em aberto")
    st.caption("✏️ Edite direto na tabela (salva na hora). Marque **✅** quando concluir. Em tarefas de "
               "**🖨️ Produção** com produto e quantidade, concluir já soma as peças em 📦 Peças prontas e tira "
               "o filamento e os itens extras do estoque.")
    lista = filtrar(abertas)
    if lista:
        tabela_tarefas(lista, f"plan_abertas_{ev()}")
    else:
        st.success("Nada pendente por aqui. 🎉")
    with st.expander(f"✅ Concluídas ({len(feitas)})"):
        st.caption("Desmarque o ✅ para reabrir uma tarefa (a produção já registrada não é desfeita).")
        if feitas:
            tabela_tarefas(filtrar(feitas), f"plan_feitas_{ev()}")
        else:
            st.caption("Nenhuma ainda.")


# =====================================================================
# 🏠 Inicio
# =====================================================================

def pagina_inicio():
    titulo("Painel do estúdio", slogan=True)

    # ================= 0) Planejamento: o que fazer nesta semana
    pendentes = tarefas_da_semana(db.listar_tarefas(incluir_feitas=False))
    c_t, c_b = st.columns([4, 1], vertical_alignment="bottom")
    c_t.markdown("### 📋 Para esta semana")
    with c_b.popover("➕ Nova tarefa", use_container_width=True):
        form_nova_tarefa("inicio")
    if pendentes:
        st.caption("Marque **✅** quando concluir (salva na hora). Lista completa em **📋 Planejamento**.")
        tabela_tarefas(pendentes[:10], f"inicio_tarefas_{ev()}", compacta=True)
        if len(pendentes) > 10:
            st.caption(f"+ {len(pendentes) - 10} outra(s) em 📋 Planejamento")
    else:
        st.success("Nenhuma tarefa para esta semana. Use **➕ Nova tarefa** para anotar o que precisa ser feito.")
    st.divider()

    c1, _ = st.columns([1, 3])
    with c1:
        mes = seletor_mes("inicio_mes", com_todos=True)
    todos_meses = mes == TODOS_MESES
    if todos_meses:
        # Visao consolidada: do 1o registro ate hoje (parcelas futuras ficam em "A pagar")
        ini = intervalo_mes(meses_do_estudio()[0])[0]
        fim = date.today().isoformat()
        periodo_txt = f"Todos os meses · {mes_label(ini[:7])} até hoje"
        sufixo = "no período"
    else:
        ini, fim = intervalo_mes(mes)
        periodo_txt = mes_label(mes)
        sufixo = "no mês"

    lancs = db.listar_lancamentos(ini, fim)
    entradas = sum(l["valor"] for l in lancs if l["tipo"] == "entrada")
    saidas = sum(l["valor"] for l in lancs if l["tipo"] == "saida")
    recebido_vendas = sum(l["valor"] for l in lancs if l["tipo"] == "entrada" and l["categoria"] == "Venda")

    todos = db.listar_pedidos()
    validos = [p for p in todos if p["status"] not in ("Orçamento", "Cancelado")]
    do_mes = [p for p in validos if ini <= p["data"] <= fim]
    vendido = sum(p["total"] for p in do_mes)
    lucro_mes = sum(p["lucro"] for p in do_mes)
    abertos = [p for p in todos if p["status"] in db.STATUS_ABERTOS]
    a_receber = sum(p["a_receber"] for p in validos)
    orcamentos = [p for p in todos if p["status"] == "Orçamento"]

    contas = db.contas_a_pagar()
    hoje = date.today()
    a_pagar_30 = [l for l in contas if (para_data(l["data"]) or hoje) <= hoje + timedelta(days=30)]

    # ================= 1) Financeiro
    st.markdown(f"### 💰 Financeiro · {periodo_txt}")
    linha_cards([
        (f"Vendido {sufixo}", brl(vendido), ROXO, f"{len(do_mes)} pedido(s) · lucro est. {brl(lucro_mes)}"),
        (f"Recebido {sufixo}", brl(recebido_vendas), VERDE, f"entradas totais {brl(entradas)}"),
        (f"Despesas {sufixo}", brl(saidas), VERMELHO,
         "vencidas até hoje (inclui investimento)" if todos_meses else ""),
        (f"Resultado {sufixo}", brl(entradas - saidas), VERDE if entradas >= saidas else VERMELHO,
         "entradas − despesas"),
    ])
    linha_cards([
        ("A receber", brl(a_receber), AMBAR, "de pedidos já fechados"),
        ("A pagar em 30 dias", brl(sum(l["valor"] for l in a_pagar_30)), VERMELHO,
         f"inclui vencidas · total em aberto {brl(sum(l['valor'] for l in contas))}"),
        card_saldo(),
    ])

    st.markdown("#### 📌 Contas da semana")
    vencendo = [l for l in contas if (para_data(l["data"]) or hoje) <= hoje + timedelta(days=7)]
    if not vencendo:
        st.success("Nenhuma conta vencendo nos próximos 7 dias.")
    else:
        cols_v = st.columns(2)
        for i, l in enumerate(vencendo[:8]):
            cols_v[i % 2].warning(f"**{l['descricao']}** — {brl(l['valor'])} · "
                                  f"{situacao_vencimento(l['data'], False)}")
        if len(vencendo) > 8:
            st.caption(f"+ {len(vencendo) - 8} outra(s) em 💰 Financeiro → Contas a pagar")

    st.markdown("#### 📈 Entradas × despesas por mês")
    res = db.resumo_mensal(12)
    if not res:
        st.caption("O gráfico aparece quando houver lançamentos no Financeiro.")
    else:
        df = pd.DataFrame(res)
        df["Mês"] = df["mes"].map(mes_label)
        fig = go.Figure()
        fig.add_bar(x=df["Mês"], y=df["entradas"], name="Entradas", marker_color=VERDE)
        fig.add_bar(x=df["Mês"], y=df["saidas"], name="Despesas", marker_color=VERMELHO)
        fig.add_scatter(x=df["Mês"], y=df["resultado"], name="Resultado", mode="lines+markers",
                        line=dict(color=AZUL, width=3), marker=dict(color=AZUL))
        fig.update_layout(barmode="group", yaxis_tickprefix="R$ ")
        st.plotly_chart(layout_grafico(fig), key="graf_inicio_mensal")

    # ================= 2) Pedidos e produtos
    st.divider()
    st.markdown("### 🎁 Pedidos e produtos")
    atrasados = [p for p in abertos if (para_data(p["prazo"]) or date.max) < hoje]
    linha_cards([
        ("Pedidos em aberto", str(len(abertos)), AZUL, "confirmados, produzindo ou prontos"),
        ("Entregas atrasadas", str(len(atrasados)), VERMELHO if atrasados else VERDE,
         "prazo já passou" if atrasados else "tudo em dia"),
        ("Orçamentos pendentes", str(len(orcamentos)), AMBAR, "aguardando o cliente"),
    ])

    st.markdown("#### 🗓️ Próximas entregas")
    if not abertos:
        st.info("Nenhum pedido em aberto. 🎉")
    else:
        linhas = []
        abertos_ord = sorted(abertos, key=lambda x: x["prazo"] or "9999")
        for p in abertos_ord:
            prazo = para_data(p["prazo"])
            if not prazo:
                situ = "sem prazo"
            elif prazo < hoje:
                situ = f"⚠️ atrasado {(hoje - prazo).days}d"
            elif prazo == hoje:
                situ = "🔔 hoje"
            else:
                situ = f"em {(prazo - hoje).days} dia(s)"
            linhas.append({"Nº": p["id"], "Cliente": p["cliente"],
                           "Status": f"{EMOJI_STATUS.get(p['status'], '')} {p['status']}".strip(),
                           "Prazo": prazo, "Situação": situ, "Total": p["total"],
                           "Recebido": float(p["valor_recebido"] or 0), "A receber": p["a_receber"],
                           "💰 Pago": bool(p["total"] > 0 and p["a_receber"] <= 0.005)})
        status_rot = {f"{EMOJI_STATUS.get(s, '')} {s}".strip(): s for s in db.STATUS_PEDIDO}
        st.caption("✏️ Dá para mudar **status, prazo, valor recebido e 💰 Pago** direto aqui; salva na hora. "
                   "Ao marcar ✅ Entregue, o pedido sai desta lista e o estoque é baixado.")
        chave_ent = f"inicio_entregas_{ev()}"
        st.data_editor(
            pd.DataFrame(linhas), hide_index=True, use_container_width=True, key=chave_ent,
            disabled=["Nº", "Cliente", "Situação", "Total", "A receber"],
            on_change=_salvar_pedidos_editados, args=(chave_ent, [p["id"] for p in abertos_ord], {}, status_rot),
            column_config={
                "Status": st.column_config.SelectboxColumn(options=list(status_rot), required=True),
                "Prazo": st.column_config.DateColumn(format="DD/MM/YYYY"),
                "Recebido": st.column_config.NumberColumn(format=DINHEIRO, min_value=0),
                "💰 Pago": st.column_config.CheckboxColumn(help="Marque quando o cliente pagar o valor total"),
                "Total": st.column_config.NumberColumn(format=DINHEIRO),
                "A receber": st.column_config.NumberColumn(format=DINHEIRO)})
    st.markdown(f"#### 🏆 Mais vendidos {sufixo}")
    top = db.itens_vendidos(ini, fim)[:8]
    if not top:
        st.caption(f"Nenhuma venda registrada {'neste período' if todos_meses else 'neste mês'}.")
    else:
        st.dataframe(pd.DataFrame(top).rename(columns={"item": "Item", "qtd": "Qtd",
                                                       "receita": "Receita", "lucro": "Lucro"}),
                     hide_index=True, use_container_width=True,
                     column_config={"Receita": st.column_config.NumberColumn(format=DINHEIRO),
                                    "Lucro": st.column_config.NumberColumn(format=DINHEIRO)})


# =====================================================================
# 🧾 Pedidos
# =====================================================================

PERSONALIZADO = "✨ Personalizado"
COLS_ITENS = ["Produto", "Descrição", "Qtd", "Preço un.", "Filamento", "Gramas/un", "Horas/un", "Custo un.",
              "Subtotal"]


def _df_itens(linhas):
    return pd.DataFrame(linhas, columns=COLS_ITENS).astype({
        "Qtd": "float", "Preço un.": "float", "Gramas/un": "float", "Horas/un": "float", "Custo un.": "float",
        "Subtotal": "float", "Produto": "object", "Descrição": "object", "Filamento": "object"})


def _itens_pedido_mudou(chave_ed, chave_df, prod_opts):
    """Aplica o que mudou na tabela de itens e preenche preco/subtotal a partir do catalogo."""
    est = st.session_state.get(chave_ed) or {}
    linhas = st.session_state[chave_df].to_dict("records")
    nomes_catalogo = {p["nome"] for p in prod_opts.values()}

    def preencher(r, produto_mudou):
        prod = prod_opts.get(_txt(r.get("Produto")))
        if produto_mudou:
            if prod:
                r["Preço un."] = float(prod["preco_venda"] or 0)
                r["Descrição"] = prod["nome"]
                r["Custo un."] = None  # calculado ao salvar, com o custo atual do catalogo
            elif _txt(r.get("Descrição")) in nomes_catalogo:
                r["Descrição"] = None  # virou personalizado: a descricao do produto antigo nao vale mais
        if not _num(r.get("Qtd")):
            r["Qtd"] = 1.0
        r["Subtotal"] = _num(r.get("Qtd")) * _num(r.get("Preço un."))

    for i, campos in est.get("edited_rows", {}).items():
        i = int(i)
        if i < len(linhas):
            linhas[i].update(campos)
            preencher(linhas[i], "Produto" in campos)
    apagar = {int(i) for i in est.get("deleted_rows", [])}
    linhas = [r for i, r in enumerate(linhas) if i not in apagar]
    for nova in est.get("added_rows", []):
        r = dict(nova)
        preencher(r, "Produto" in r)
        linhas.append(r)
    st.session_state[chave_df] = _df_itens(linhas)
    st.session_state[chave_df + "_v"] = st.session_state.get(chave_df + "_v", 0) + 1  # tabela redesenha


def pagina_pedidos():
    titulo("🧾 Pedidos")
    if "ped_msg" in st.session_state:
        st.success(st.session_state.pop("ped_msg"))

    # ---------- Lista
    f1, f2 = st.columns([3, 1])
    with f1:
        status_sel = st.multiselect("Status", db.STATUS_PEDIDO,
                                    default=[s for s in db.STATUS_PEDIDO if s != "Cancelado"],
                                    key="ped_filtro_status")
    with f2:
        periodo = st.selectbox("Período", ["Todos", "Este mês", "Mês passado", "Últimos 90 dias"],
                               key="ped_filtro_periodo")
    ini = fim = None
    hoje = date.today()
    if periodo == "Este mês":
        ini, fim = intervalo_mes(hoje.strftime("%Y-%m"))
    elif periodo == "Mês passado":
        ini, fim = intervalo_mes(lista_meses(2)[1])
    elif periodo == "Últimos 90 dias":
        ini = (hoje - timedelta(days=90)).isoformat()

    peds = db.listar_pedidos(status_sel or None, ini, fim) if status_sel else []
    if peds:
        validos = [p for p in peds if p["status"] not in ("Orçamento", "Cancelado")]
        visao = st.radio("Visão", ["💰 Visão financeira", "📦 Status dos pedidos"], horizontal=True,
                         key="ped_visao", label_visibility="collapsed")
        if visao.startswith("💰"):
            linha_cards([
                ("Pedidos", str(len(peds)), ROXO, ""),
                ("Total vendido", brl(sum(p["total"] for p in validos)), VERDE, "sem orçamentos/cancelados"),
                ("A receber", brl(sum(p["a_receber"] for p in validos)), AMBAR, ""),
                ("Lucro estimado", brl(sum(p["lucro"] for p in validos)), ROSA, "vendas − custo das peças"),
            ])
        else:
            # Todas as fases no periodo escolhido (o filtro de status nao se aplica aqui)
            do_periodo = db.listar_pedidos(None, ini, fim)
            cores = {"Orçamento": AMBAR, "Confirmado": AZUL, "Produzindo": LARANJA, "Pronto": ROXO,
                     "Entregue": VERDE, "Cancelado": "#9e9e9e"}
            cards_st = []
            for s in db.STATUS_PEDIDO:
                ps = [p for p in do_periodo if p["status"] == s]
                cards_st.append((f"{EMOJI_STATUS.get(s, '')} {s}", str(len(ps)), cores.get(s, ROXO),
                                 f"{brl(sum(p['total'] for p in ps))} em pedidos" if ps else "nenhum"))
            linha_cards(cards_st[:3])
            linha_cards(cards_st[3:])
            st.caption("Conta os pedidos de todas as fases no período escolhido acima.")
        clientes_tab = db.listar("clientes")
        nomes_cli = [c["nome"] for c in clientes_tab]
        cli_rot = {SEM_CLIENTE: None}
        cli_rot.update({(f"{c['nome']} (#{c['id']})" if nomes_cli.count(c["nome"]) > 1 else c["nome"]): c["id"]
                        for c in clientes_tab})
        rot_por_id = {v: k for k, v in cli_rot.items()}
        status_rot = {f"{EMOJI_STATUS.get(s, '')} {s}".strip(): s for s in db.STATUS_PEDIDO}
        df = pd.DataFrame([{
            "Nº": p["id"], "Descrição do pedido": p["itens_txt"] or "(sem itens)",
            "Cliente": rot_por_id.get(p["cliente_id"], SEM_CLIENTE),
            "Status": f"{EMOJI_STATUS.get(p['status'], '')} {p['status']}".strip(),
            "Prazo": para_data(p["prazo"]),
            "Total": p["total"], "Recebido": float(p["valor_recebido"] or 0), "A receber": p["a_receber"],
            "💰 Pago": bool(p["total"] > 0 and p["a_receber"] <= 0.005),
            "Lucro est.": p["lucro"], "Canal": p["canal"] or "", "Pagamento": p["forma_pagamento"] or "",
        } for p in peds])
        st.caption("✏️ **Edite direto na tabela:** cliente, status, prazo, valor recebido, canal e pagamento "
                   "(ou marque **💰 Pago**). Cada alteração é salva na hora, com estoque e Financeiro juntos. "
                   "Para mudar os **itens**, abra o pedido logo abaixo. O **lucro** usa o custo atual de cada "
                   "produto no catálogo (o preço cobrado fica como foi vendido).")
        # A chave muda com os filtros e a cada salvamento: a tabela sempre mostra o que esta no banco
        chave_tab = f"ped_tab_{'-'.join(status_sel)}_{periodo}_{ev()}"
        st.data_editor(
            df, hide_index=True, use_container_width=True, key=chave_tab,
            disabled=["Nº", "Descrição do pedido", "Total", "A receber", "Lucro est."],
            on_change=_salvar_pedidos_editados, args=(chave_tab, list(df["Nº"]), cli_rot, status_rot),
            column_config={
                "Descrição do pedido": st.column_config.TextColumn(width="large", help="Quantidade e nome de cada item"),
                "Prazo": st.column_config.DateColumn(format="DD/MM/YYYY"),
                "Cliente": st.column_config.SelectboxColumn(options=list(cli_rot), width="medium", required=True),
                "Status": st.column_config.SelectboxColumn(options=list(status_rot), required=True,
                                                           help="✅ Entregue baixa o estoque automaticamente"),
                "Canal": st.column_config.SelectboxColumn(options=db.CANAIS),
                "Pagamento": st.column_config.SelectboxColumn(options=db.FORMAS_PAGAMENTO),
                "Recebido": st.column_config.NumberColumn(format=DINHEIRO, min_value=0,
                                                          help="Entra no Financeiro como venda"),
                "💰 Pago": st.column_config.CheckboxColumn(help="Marque quando o cliente pagar o valor total"),
                **{c: st.column_config.NumberColumn(format=DINHEIRO) for c in ["Total", "A receber", "Lucro est."]},
            })
    else:
        st.info("Nenhum pedido encontrado com esses filtros.")

    st.divider()

    # ---------- Novo / editar
    todos = db.listar_pedidos()
    opcoes = {"➕ Novo pedido": None}
    for p in todos:
        opcoes[f"#{p['id']} — {p['cliente']} · {p['status']} · {fmt_data(p['data'])}"] = p["id"]
    if "ped_sel_next_id" in st.session_state:
        alvo = st.session_state.pop("ped_sel_next_id")
        st.session_state["ped_sel"] = next((k for k, v in opcoes.items() if v == alvo), "➕ Novo pedido")
    if st.session_state.get("ped_sel") not in opcoes:
        st.session_state["ped_sel"] = "➕ Novo pedido"

    escolha = st.selectbox("🧩 Abrir pedido completo (itens, desconto, frete, observações) ou criar um novo", list(opcoes), key="ped_sel")
    pid = opcoes[escolha]
    pedido, itens = db.obter_pedido(pid) if pid else ({}, [])
    st.markdown(f"#### {'✏️ Editando pedido #' + str(pid) if pid else '➕ Novo pedido'}")
    if pedido.get("cliente_id"):
        end_cli = db.endereco_formatado(db.obter("clientes", pedido["cliente_id"]))
        st.caption(f"📍 Entrega: {end_cli}" if end_cli
                   else "📍 Esse cliente não tem endereço cadastrado (dá para incluir em 👥 Clientes).")

    cfg = db.get_config()
    clientes = db.listar("clientes")
    cli_opts = {"— sem cliente —": None, "➕ Cadastrar cliente novo": "novo"}
    cli_opts.update({f"{c['nome']} (#{c['id']})": c["id"] for c in clientes})
    cli_default = next((k for k, v in cli_opts.items() if v == pedido.get("cliente_id") and v), "— sem cliente —")

    produtos_todos = db.listar("produtos")
    prod_opts = {f"#{p['id']} {p['nome']}": p for p in produtos_todos}
    ids_no_pedido = {it["produto_id"] for it in itens}
    prod_ativos = [k for k, p in prod_opts.items() if p["ativo"] or p["id"] in ids_no_pedido]
    fil_opts = opcoes_filamentos(apenas_ativos=False)
    imp_padrao = impressora_padrao()

    # Itens ficam guardados na sessao: ao escolher o produto, preco e subtotal se preenchem sozinhos
    k = f"{pid or 'novo'}_{st.session_state.get('ped_v', 0)}"
    chave_df = f"ped_itens_df_{k}"
    if chave_df not in st.session_state:
        linhas = [{
            "Produto": rotulo_por_id(prod_opts, it["produto_id"]) or PERSONALIZADO,
            "Descrição": it["descricao"], "Qtd": float(it["qtd"]), "Preço un.": it["preco_unit"],
            "Filamento": rotulo_por_id(fil_opts, it["filamento_id"]), "Gramas/un": it["gramas_unit"],
            "Horas/un": None, "Custo un.": it["custo_unit"], "Subtotal": it["qtd"] * (it["preco_unit"] or 0),
        } for it in itens] or [{"Qtd": 1.0}]
        st.session_state[chave_df] = _df_itens(linhas)
    df_itens = st.session_state[chave_df]

    c1, c2, c3 = st.columns(3)
    with c1:
        cli_escolha = st.selectbox("Cliente", list(cli_opts), index=list(cli_opts).index(cli_default),
                                   key=f"ped_cli_{k}")
        if cli_opts[cli_escolha] == "novo":
            novo_cli_nome = st.text_input("Nome do cliente novo *", key=f"ped_ncli_{k}")
            novo_cli_contato = st.text_input("WhatsApp / Instagram do cliente novo", key=f"ped_ncont_{k}")
        else:
            novo_cli_nome = novo_cli_contato = ""
    with c2:
        data_ped = st.date_input("Data do pedido", value=para_data(pedido.get("data")) or date.today(),
                                 format="DD/MM/YYYY", key=f"ped_data_{k}")
        prazo = st.date_input("Prazo de entrega", value=para_data(pedido.get("prazo")),
                              format="DD/MM/YYYY", key=f"ped_prazo_{k}")
        status = st.selectbox("Status", db.STATUS_PEDIDO,
                              index=db.STATUS_PEDIDO.index(pedido.get("status") or "Confirmado"),
                              format_func=lambda s: f"{EMOJI_STATUS.get(s, '')} {s}", key=f"ped_status_{k}",
                              help="Ao marcar como ✅ Entregue, o estoque é baixado automaticamente.")
    with c3:
        canal_atual = pedido.get("canal") or "Instagram"
        canal = st.selectbox("Canal de venda", db.CANAIS,
                             index=db.CANAIS.index(canal_atual) if canal_atual in db.CANAIS else 0,
                             key=f"ped_canal_{k}")
        fp_atual = pedido.get("forma_pagamento") or "Pix"
        forma = st.selectbox("Forma de pagamento", db.FORMAS_PAGAMENTO,
                             index=db.FORMAS_PAGAMENTO.index(fp_atual) if fp_atual in db.FORMAS_PAGAMENTO else 0,
                             key=f"ped_forma_{k}")

    st.markdown("**🛒 Itens do pedido**")
    st.caption("Escolha o **produto** na lista e a **quantidade**: o preço do catálogo e o subtotal aparecem "
               "sozinhos (dá para mudar o preço, se precisar). Para mais itens, use o ➕ embaixo da tabela. "
               "Peça sob encomenda: escolha ✨ Personalizado e preencha descrição, preço, filamento, gramas e horas.")
    tem_pers = bool((df_itens["Produto"] == PERSONALIZADO).any())
    ordem = ["Produto", "Qtd", "Preço un.", "Subtotal"] + (
        ["Descrição", "Filamento", "Gramas/un", "Horas/un"] if tem_pers else [])
    chave_ed = f"ped_itens_{k}_{st.session_state.get(chave_df + '_v', 0)}"
    st.data_editor(
        df_itens, num_rows="dynamic", hide_index=True, use_container_width=True, key=chave_ed,
        column_order=ordem, disabled=["Subtotal"],
        on_change=_itens_pedido_mudou, args=(chave_ed, chave_df, prod_opts),
        column_config={
            "Produto": st.column_config.SelectboxColumn(options=prod_ativos + [PERSONALIZADO], width="large"),
            "Qtd": st.column_config.NumberColumn(min_value=1, step=1, format="%d", width="small"),
            "Preço un.": st.column_config.NumberColumn(min_value=0, format=DINHEIRO),
            "Subtotal": st.column_config.NumberColumn(format=DINHEIRO),
            "Descrição": st.column_config.TextColumn(width="medium", help="Só para itens personalizados"),
            "Filamento": st.column_config.SelectboxColumn(options=list(fil_opts), width="medium",
                                                          help="Só para itens personalizados"),
            "Gramas/un": st.column_config.NumberColumn(min_value=0, format="%.0f g"),
            "Horas/un": st.column_config.NumberColumn(min_value=0, format="%.2f h",
                                                      help="Tempo de impressão (personalizados)"),
        })
    soma_itens = float(df_itens["Subtotal"].fillna(0).sum())

    c4, c5, c6, c7 = st.columns(4)
    desconto = c4.number_input("Desconto (R$)", min_value=0.0, step=1.0,
                               value=float(pedido.get("desconto") or 0), key=f"ped_desc_{k}")
    frete = c5.number_input("Frete cobrado (R$)", min_value=0.0, step=1.0,
                            value=float(pedido.get("frete") or 0), key=f"ped_frete_{k}")
    recebido = c6.number_input("Valor já recebido (R$)", min_value=0.0, step=1.0,
                               value=float(pedido.get("valor_recebido") or 0), key=f"ped_receb_{k}",
                               help="Entra automaticamente no Financeiro como venda.")
    with c7:
        st.write("")
        pago_tudo = st.checkbox("💰 Recebi o valor total", key=f"ped_pago_{k}")
    st.markdown(f"**Total do pedido: {brl(soma_itens - desconto + frete)}**")
    st.caption(f"itens {brl(soma_itens)} − desconto {brl(desconto)} + frete {brl(frete)}")
    obs = st.text_area("Observações", value=pedido.get("obs") or "", height=70, key=f"ped_obs_{k}")

    if st.button("💾 Salvar pedido", type="primary", use_container_width=True, key=f"ped_salvar_{k}"):
        novos_itens = []
        for _, r in st.session_state[chave_df].iterrows():
            prod_label = _txt(r.get("Produto"))
            desc = _txt(r.get("Descrição"))
            prod = prod_opts.get(prod_label) if prod_label and prod_label != PERSONALIZADO else None
            if not prod and not desc and not _num(r.get("Preço un.")):
                continue
            qtd = int(_num(r.get("Qtd"), 1) or 1)
            preco = _num(r.get("Preço un."))
            custo = _num(r.get("Custo un."))
            if prod:
                novos_itens.append({
                    "produto_id": prod["id"], "descricao": desc or prod["nome"], "qtd": qtd,
                    "preco_unit": preco or prod["preco_venda"] or 0,
                    "custo_unit": custo or db.custo_produto(prod, cfg)["total"],
                    "filamento_id": prod["filamento_id"], "gramas_unit": prod["gramas"] or 0,
                })
            else:
                fil = fil_opts.get(_txt(r.get("Filamento")))
                gramas = _num(r.get("Gramas/un"))
                horas = _num(r.get("Horas/un"))
                custo_calc = db.calcular_custo(gramas, horas, 0, 0, fil, imp_padrao, cfg)["total"]
                novos_itens.append({
                    "produto_id": None, "descricao": desc or "Peça personalizada", "qtd": qtd,
                    "preco_unit": preco, "custo_unit": custo or custo_calc,
                    "filamento_id": fil["id"] if fil else None, "gramas_unit": gramas,
                })

        cliente_id = cli_opts[cli_escolha]
        erro = None
        if not novos_itens:
            erro = "Adicione pelo menos um item ao pedido."
        elif cliente_id == "novo" and not novo_cli_nome.strip():
            erro = "Escreva o nome do cliente novo (ou escolha um cliente da lista)."

        if erro:
            st.error(erro)
        else:
            if cliente_id == "novo":
                contato = novo_cli_contato.strip()
                cliente_id = db.inserir("clientes", {
                    "nome": novo_cli_nome.strip(),
                    "instagram": contato if contato.startswith("@") else "",
                    "telefone": "" if contato.startswith("@") else contato,
                })
            subtotal = sum(i["qtd"] * i["preco_unit"] for i in novos_itens)
            total = subtotal - desconto + frete
            custo_total = sum(i["qtd"] * i["custo_unit"] for i in novos_itens)
            novo_id = db.salvar_pedido({
                "cliente_id": cliente_id, "data": data_ped.isoformat(),
                "prazo": prazo.isoformat() if prazo else None, "status": status, "canal": canal,
                "forma_pagamento": forma, "desconto": desconto, "frete": frete,
                "valor_recebido": total if pago_tudo else recebido, "obs": obs.strip(),
            }, novos_itens, pid, USUARIO)
            st.session_state["ped_msg"] = (
                f"Pedido #{novo_id} salvo! Total {brl(total)} · custo das peças {brl(custo_total)} · "
                f"lucro estimado {brl(subtotal - desconto - custo_total)}")
            st.session_state["ped_sel_next_id"] = novo_id
            st.session_state["ped_v"] = st.session_state.get("ped_v", 0) + 1
            salvo("Pedido salvo!")
            st.rerun()

    if pid:
        with st.expander("🗑️ Excluir este pedido"):
            st.caption("Apaga o pedido, devolve ao estoque o que foi baixado e remove o recebimento do Financeiro.")
            conf = st.checkbox(f"Sim, quero excluir o pedido #{pid}", key=f"ped_del_conf_{k}")
            if st.button("Excluir pedido", disabled=not conf, key=f"ped_del_{k}"):
                db.excluir_pedido(pid)
                st.session_state["ped_sel_next_id"] = None
                st.session_state["ped_msg"] = f"Pedido #{pid} excluído."
                salvo("Pedido excluído")
                st.rerun()


# =====================================================================
# 👥 Clientes
# =====================================================================

def pagina_clientes():
    titulo("👥 Clientes")

    with st.expander("➕ Cadastrar cliente", expanded=False):
        with st.form("form_novo_cliente", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            nome = c1.text_input("Nome *")
            telefone = c2.text_input("WhatsApp / telefone")
            instagram = c3.text_input("Instagram")
            email = st.text_input("E-mail")
            st.markdown("**📍 Endereço** (para entregas e envios)")
            e1, e2, e3 = st.columns([1, 3, 1])
            cep = e1.text_input("CEP", placeholder="00000-000")
            endereco = e2.text_input("Rua / avenida")
            numero = e3.text_input("Número")
            e4, e5 = st.columns(2)
            complemento = e4.text_input("Complemento", placeholder="apto, bloco, casa...")
            bairro = e5.text_input("Bairro")
            e6, e7 = st.columns([3, 1])
            cidade = e6.text_input("Cidade")
            uf = e7.selectbox("Estado", db.UFS)
            referencia = st.text_input("Ponto de referência", placeholder="perto de..., em frente a..., portão azul...")
            obs = st.text_input("Observações (preferências, aniversário...)")
            if st.form_submit_button("Cadastrar", type="primary"):
                if not nome.strip():
                    st.error("O nome é obrigatório.")
                else:
                    db.inserir("clientes", {"nome": nome.strip(), "telefone": telefone.strip(),
                                            "instagram": instagram.strip(), "email": email.strip(),
                                            "cep": cep.strip(), "endereco": endereco.strip(),
                                            "numero": numero.strip(), "complemento": complemento.strip(),
                                            "bairro": bairro.strip(), "cidade": cidade.strip(), "uf": uf,
                                            "referencia": referencia.strip(),
                                            "obs": obs.strip()})
                    salvo(f"{nome.strip()} cadastrado(a)!")
                    st.rerun()

    clientes = db.listar("clientes")
    if not clientes:
        st.info("Nenhum cliente cadastrado ainda. Dá pra cadastrar aqui ou direto ao criar um pedido.")
        return

    pedidos = [p for p in db.listar_pedidos() if p["status"] not in ("Orçamento", "Cancelado")]
    stats = {}
    for p in pedidos:
        s = stats.setdefault(p["cliente_id"], {"n": 0, "total": 0.0, "ultimo": ""})
        s["n"] += 1
        s["total"] += p["total"]
        s["ultimo"] = max(s["ultimo"], p["data"])

    busca = st.text_input("🔎 Buscar cliente", placeholder="nome, telefone, Instagram, bairro ou cidade")
    termo = busca.strip().lower()
    if termo:
        clientes = [c for c in clientes if termo in " ".join(
            [c["nome"], c["telefone"] or "", c["instagram"] or "", c.get("bairro") or "",
             c["cidade"] or ""]).lower()]

    colunas = ["id", "Nome", "WhatsApp", "Instagram", "E-mail", "CEP", "Rua", "Número", "Complemento", "Bairro",
               "Cidade", "UF", "Ponto de referência", "Obs", "Pedidos", "Total comprado", "Último pedido",
               "Excluir?"]
    df = pd.DataFrame([{
        "id": c["id"], "Nome": c["nome"], "WhatsApp": c["telefone"] or "", "Instagram": c["instagram"] or "",
        "E-mail": c["email"] or "", "CEP": c.get("cep") or "", "Rua": c.get("endereco") or "",
        "Número": c.get("numero") or "", "Complemento": c.get("complemento") or "",
        "Bairro": c.get("bairro") or "", "Cidade": c["cidade"] or "", "UF": c.get("uf") or "",
        "Ponto de referência": c.get("referencia") or "",
        "Obs": c["obs"] or "",
        "Pedidos": stats.get(c["id"], {}).get("n", 0),
        "Total comprado": stats.get(c["id"], {}).get("total", 0.0),
        "Último pedido": fmt_data(stats.get(c["id"], {}).get("ultimo")),
        "Excluir?": False,
    } for c in clientes], columns=colunas)
    st.caption("✏️ Edite direto na tabela (arraste para o lado para ver o endereço). **Cada alteração é salva "
               "na hora** e já aparece nos pedidos, no histórico e em todo o app.")
    chave_cli = f"cli_editor_{termo}_{ev()}"
    edit = st.data_editor(df, hide_index=True, use_container_width=True, key=chave_cli,
                          disabled=["Pedidos", "Total comprado", "Último pedido"],
                          on_change=_salvar_clientes_editados, args=(chave_cli, list(df["id"])),
                          column_config={"id": None,
                                         # Nome e WhatsApp ficam fixos ao rolar a tabela para o lado
                                         "Nome": st.column_config.TextColumn(pinned=True),
                                         "WhatsApp": st.column_config.TextColumn(pinned=True),
                                         "UF": st.column_config.SelectboxColumn(options=db.UFS),
                                         "Total comprado": st.column_config.NumberColumn(format=DINHEIRO),
                                         "Excluir?": st.column_config.CheckboxColumn(
                                             help="Marque e clique em 'Excluir clientes marcados'")})
    marcados = [int(r["id"]) for _, r in edit.iterrows() if _bool(r.get("Excluir?"))]
    if marcados:
        nomes = ", ".join(c["nome"] for c in clientes if c["id"] in marcados)
        st.warning(f"Marcado(s) para excluir: **{nomes}**. Os pedidos dele(s) continuam, mas ficam sem cliente.")
        if st.button(f"🗑️ Excluir {len(marcados)} cliente(s) marcado(s)", key="cli_excluir"):
            for cid in marcados:
                db.excluir("clientes", cid)
            salvo(f"{len(marcados)} cliente(s) excluído(s)")
            st.rerun()

    st.divider()
    st.markdown("#### 📜 Histórico de um cliente")
    opts = {f"{c['nome']} (#{c['id']})": c["id"] for c in clientes}
    if opts:
        sel = st.selectbox("Cliente", list(opts), key="cli_hist")
        end = db.endereco_formatado(db.obter("clientes", opts[sel]))
        if end:
            st.markdown("📍 **Endereço** (dá para copiar no ícone à direita):")
            st.code(end, language=None)
        else:
            st.caption("📍 Sem endereço cadastrado.")
        hist = [p for p in db.listar_pedidos() if p["cliente_id"] == opts[sel]]
        if not hist:
            st.caption("Esse cliente ainda não tem pedidos.")
        else:
            st.dataframe(pd.DataFrame([{
                "Nº": p["id"], "Data": fmt_data(p["data"]),
                "Status": f"{EMOJI_STATUS.get(p['status'], '')} {p['status']}",
                "Total": p["total"], "A receber": p["a_receber"], "Canal": p["canal"],
            } for p in hist]), hide_index=True, use_container_width=True,
                column_config={"Total": st.column_config.NumberColumn(format=DINHEIRO),
                               "A receber": st.column_config.NumberColumn(format=DINHEIRO)})


# =====================================================================
# 🏷️ Produtos & Precos
# =====================================================================

def arredondar_preco(v):
    """Arredonda para cima terminando em ,90 (ex.: 23,40 -> 23,90)."""
    if v <= 0:
        return 0.0
    return math.ceil(v - 0.9) + 0.9


SEM_FILAMENTO = "— nenhum —"
SEM_IMPRESSORA = "— nenhuma —"


def _limpar_dialogo(K):
    for k in [k for k in st.session_state if str(k).startswith(K)]:
        del st.session_state[k]


def _dlg_preco_mudou(K, taxa):
    """Preco digitado: a margem acompanha."""
    mg = margem_do_preco(st.session_state[K + "preco"], st.session_state.get(K + "custo", 0), taxa)
    if mg is not None:
        st.session_state[K + "margem"] = mg


def _dlg_margem_mudou(K, taxa):
    """Margem digitada: o preco acompanha (arredondado em ,90)."""
    custo = st.session_state.get(K + "custo", 0)
    if custo > 0:
        st.session_state[K + "preco"] = arredondar_preco(
            db.preco_sugerido(custo, st.session_state[K + "margem"], taxa))


@st.dialog("✏️ Editar produto", width="large")
def dialogo_produto(pid, cfg, medias, fils_todos, imps_todas):
    """Janela com tudo do produto: foto, dados, extras, preco e margem (ligados entre si)."""
    p = db.obter("produtos", pid)
    if not p:
        st.error("Produto não encontrado.")
        return
    ss, K, taxa = st.session_state, f"dlg_{pid}_", cfg["taxa_venda"]
    imp_padrao_rot = list(imps_todas)[0] if imps_todas else SEM_IMPRESSORA
    # Valores iniciais vindos do cadastro. Campo a campo (e a cada execucao): se o Streamlit tiver
    # descartado o valor de algum campo, ele volta do cadastro em vez de dar erro.
    iniciais = {
        "nome": p["nome"], "cat": p["categoria"] or "",
        "tipo": p["tipo_filamento"] if p["tipo_filamento"] in db.TIPOS_FILAMENTO else "Simples",
        "fil": rotulo_por_id(fils_todos, p["filamento_id"]) or SEM_FILAMENTO,
        "imp": rotulo_por_id(imps_todas, p["impressora_id"]) or imp_padrao_rot,
        "g": float(p["gramas"] or 0), "h": float(p["horas_impressao"] or 0),
        "min": float(p["minutos_trabalho"] or 0), "extra": float(p["custo_extra"] or 0),
        "preco": float(p["preco_venda"] or 0),
        "margem": float(p["margem_pct"] if p["margem_pct"] is not None else cfg["margem_padrao"]),
        "ativo": bool(p["ativo"]), "foto_v": 0}
    for campo, valor in iniciais.items():
        if K + campo not in ss:
            ss[K + campo] = valor

    c_foto, c_dados = st.columns([1, 2])
    with c_foto:
        atual = db.obter_foto(pid)
        if atual:
            st.image(atual, use_container_width=True)
        else:
            st.markdown(f'<div style="aspect-ratio:1;background:{LAVANDA};border-radius:12px;display:flex;'
                        f'align-items:center;justify-content:center;color:{ROXO};">📷 sem foto</div>',
                        unsafe_allow_html=True)
        with st.expander("📷 Trocar foto" if atual else "📷 Colocar foto", expanded=not atual):
            nova = editor_foto(key=f"{K}foto_{ss[K + 'foto_v']}")
            if nova:
                try:
                    kb = db.salvar_foto_produto(pid, nova)
                except Exception as e:
                    print(f"[FOTO] erro: {e}", flush=True)
                    st.error("Não consegui abrir essa imagem. Tente uma foto em JPG ou PNG.")
                else:
                    ss[K + "foto_v"] += 1  # o editor volta ao inicio (a mesma foto nao e salva de novo)
                    salvo(f"Foto de {p['nome']} salva ({kb} KB)")
                    ss[K + "recarregar"] = True  # recarrega so no fim, depois de desenhar todos os campos
            if atual and st.button("🗑️ Remover foto", key=K + "foto_rm"):
                db.remover_foto_produto(pid)
                salvo("Foto removida")
                ss[K + "recarregar"] = True
    with c_dados:
        st.text_input("Nome do produto *", key=K + "nome")
        a, b = st.columns(2)
        a.text_input("Categoria", key=K + "cat")
        b.selectbox("Tipo de filamento", db.TIPOS_FILAMENTO, key=K + "tipo",
                    help="Define o preço médio do filamento no custo")
        a.selectbox("Filamento (baixa no estoque)", [SEM_FILAMENTO] + list(fils_todos), key=K + "fil",
                    help="Opcional: rolo que sai do estoque ao produzir. Não muda o custo.")
        b.selectbox("Impressora", list(imps_todas) or [SEM_IMPRESSORA], key=K + "imp")
        a, b, c = st.columns(3)
        a.number_input("Gramas por peça", min_value=0.0, step=1.0, format="%.0f", key=K + "g")
        b.number_input("Horas de impressão por peça", min_value=0.0, step=0.05, format="%.2f", key=K + "h")
        c.number_input("Minutos de trabalho manual", min_value=0.0, step=1.0, format="%.0f", key=K + "min")

    st.markdown("**🧰 Itens extras por peça** (embalagem, argola, cartão…)")
    ins_opts = opcoes_insumos(apenas_ativos=False, so_extras=True,
                              incluir_ids={i["insumo_id"] for i in db.insumos_do_produto(pid)})
    if K + "ins_df" not in ss:
        rot = {i["id"]: k for k, i in ins_opts.items()}
        atuais = db.insumos_do_produto(pid)
        ss[K + "ins_df"] = pd.DataFrame({
            "Insumo": pd.Series([rot.get(i["insumo_id"]) for i in atuais], dtype="object"),
            "Qtd por peça": pd.Series([float(i["qtd"]) for i in atuais], dtype="float")})
    ed_ins = st.data_editor(
        ss[K + "ins_df"], num_rows="dynamic", hide_index=True, use_container_width=True, key=K + "ins",
        column_config={"Insumo": st.column_config.SelectboxColumn(options=list(ins_opts), width="large"),
                       "Qtd por peça": st.column_config.NumberColumn(min_value=0, step=1, format="%g")})
    novos_ins = itens_insumos(ed_ins, ins_opts)
    st.number_input("Outros extras (R$ por peça, fora da lista acima)", min_value=0.0, step=0.1, format="%.2f",
                    key=K + "extra")

    # Custo com o que esta na tela agora; se ele mudar, o preco fica e a margem acompanha
    extras = ss[K + "extra"] + sum(i["custo_unit"] * q for i, q in novos_ins)
    custo = db.calcular_custo(ss[K + "g"], ss[K + "h"], ss[K + "min"], extras, fils_todos.get(ss[K + "fil"]),
                              imps_todas.get(ss[K + "imp"]), cfg, tipo_filamento=ss[K + "tipo"],
                              medias=medias)["total"]
    if ss.get(K + "custo") is None or abs(ss[K + "custo"] - custo) > 1e-9:
        mg = margem_do_preco(ss[K + "preco"], custo, taxa)
        if mg is not None:
            ss[K + "margem"] = mg
    ss[K + "custo"] = custo

    st.markdown("**💰 Preço**")
    a, b = st.columns(2)
    a.number_input("Preço de venda (R$)", min_value=0.0, step=0.5, format="%.2f", key=K + "preco",
                   on_change=_dlg_preco_mudou, args=(K, taxa), help="Mudou o preço, a margem é recalculada.")
    b.number_input("Margem %", step=5.0, format="%.1f", key=K + "margem", disabled=custo <= 0,
                   on_change=_dlg_margem_mudou, args=(K, taxa),
                   help="Mudou a margem, o preço é recalculado (terminando em ,90)."
                   if custo > 0 else "Preencha gramas e horas para calcular a margem.")
    lucro = ss[K + "preco"] * (1 - taxa / 100) - custo
    linha_cards([("Custo por peça", brl(custo), VERMELHO, "material, energia, máquina, trabalho e extras"),
                 ("Lucro por peça", brl(lucro), VERDE if lucro >= 0 else VERMELHO,
                  "já descontada a taxa de venda" if taxa else "preço − custo")])
    st.toggle("Ativo (aparece para escolher nos pedidos novos)", key=K + "ativo")

    s1, s2 = st.columns([2, 1])
    if s1.button("💾 Salvar alterações", type="primary", use_container_width=True, key=K + "salvar"):
        if not ss[K + "nome"].strip():
            st.error("Dê um nome ao produto.")
            return
        fil, imp = fils_todos.get(ss[K + "fil"]), imps_todas.get(ss[K + "imp"])
        db.atualizar("produtos", pid, {
            "nome": ss[K + "nome"].strip(), "categoria": ss[K + "cat"].strip(), "tipo_filamento": ss[K + "tipo"],
            "filamento_id": fil["id"] if fil else None, "impressora_id": imp["id"] if imp else None,
            "gramas": ss[K + "g"], "horas_impressao": ss[K + "h"], "minutos_trabalho": ss[K + "min"],
            "custo_extra": ss[K + "extra"], "preco_venda": ss[K + "preco"], "margem_pct": ss[K + "margem"],
            "ativo": 1 if ss[K + "ativo"] else 0})
        db.definir_insumos_produto(pid, [(i["id"], q) for i, q in novos_ins])
        nome = ss[K + "nome"].strip()
        _limpar_dialogo(K)
        salvo(f"{nome} atualizado!")
        st.rerun()
    if s2.button("Cancelar", use_container_width=True, key=K + "cancelar"):
        _limpar_dialogo(K)
        st.rerun()
    if st.button("📑 Duplicar este produto", use_container_width=True, key=K + "duplicar",
                 help="Cria uma cópia com os dados salvos, itens extras, preço e foto, e abre a cópia para editar"):
        novo = db.duplicar_produto(pid)
        _limpar_dialogo(K)
        if novo:
            st.session_state["abrir_produto"] = novo  # o catalogo abre a copia logo em seguida
            salvo(f"Cópia de {p['nome']} criada!")
        st.rerun()
    with st.expander("🗑️ Excluir produto"):
        st.caption("Os pedidos antigos continuam, com o nome do item. Se só parou de vender, prefira desligar "
                   "**Ativo**.")
        if st.checkbox(f"Sim, quero excluir {p['nome']}", key=K + "del_ok") and \
                st.button("Excluir produto", key=K + "del"):
            db.excluir("produtos", pid)
            _limpar_dialogo(K)
            salvo(f"{p['nome']} excluído")
            st.rerun()
    # Foto trocada/removida: recarrega a janela agora que todos os campos ja foram desenhados
    if ss.pop(K + "recarregar", False):
        st.rerun(scope="fragment")


def pagina_produtos():
    titulo("🏷️ Produtos & Preços")
    tab_calc, tab_cat = st.tabs(["🧮 Calculadora de preço", "📚 Catálogo de produtos"])
    cfg = db.get_config()
    medias = db.medias_filamento(cfg)
    fils = opcoes_filamentos()
    imps = opcoes_impressoras()

    def rotulo_tipo(t):
        m = medias[t]
        origem = "valor fixo" if m["fixo"] else f"média de {m['qtd']} filamento(s)"
        return f"{t} · {brl(m['preco_kg'])}/kg ({origem})"

    with tab_calc:
        if not medias["Simples"]["preco_kg"]:
            st.warning("Cadastre seus filamentos em **📦 Estoque** (com o preço do rolo) para o custo do material "
                       "entrar no cálculo.")
        if not imps:
            st.caption("💡 Cadastre sua impressora em **⚙️ Configurações** para incluir o desgaste da máquina "
                       "(sem ela, a energia é calculada com 150 W).")
        col_in, col_out = st.columns([1, 1], gap="large")
        with col_in:
            st.markdown("##### Dados da impressão")
            tipo_fil = st.radio("Filamento", db.TIPOS_FILAMENTO, format_func=rotulo_tipo, key="calc_tipo",
                                help="O custo usa o preço MÉDIO por kg do tipo. Marque cada filamento como "
                                     "Simples ou Especial em 📦 Estoque; dá para fixar os valores em ⚙️ Configurações.")
            imp_label = st.selectbox("Impressora", list(imps) or ["Padrão (150 W)"], key="calc_imp")
            qtd_bandeja = st.number_input("Quantas peças saem nessa impressão (na bandeja)?", min_value=1, step=1,
                                          value=1, key="calc_qtd",
                                          help="Se imprimem várias de uma vez, o peso e o tempo da impressão "
                                               "são divididos entre elas.")
            gramas = st.number_input("Peso total da impressão (g) — o fatiador mostra", min_value=0.0, step=1.0,
                                     key="calc_g", help="O peso de tudo que sai na bandeja, somado.")
            h1, h2 = st.columns(2)
            horas = h1.number_input("Tempo total da impressão: horas", min_value=0, step=1, key="calc_h")
            minutos = h2.number_input("e minutos", min_value=0, max_value=59, step=5, key="calc_m")
            min_trab = st.number_input("Seu trabalho manual por peça (minutos)", min_value=0.0, step=5.0,
                                       key="calc_trab", help="Tirar suporte, lixar, pintar, montar, embalar...")
            st.markdown("**Extras de cada peça** (embalagem, argola, ímã, tag…)")
            ins_opts = opcoes_insumos(so_extras=True)
            if ins_opts:
                ed_ins = st.data_editor(
                    pd.DataFrame({"Insumo": pd.Series([None], dtype="object"), "Qtd por peça": [1.0]}),
                    num_rows="dynamic", hide_index=True, use_container_width=True, key=f"calc_insumos_{ev()}",
                    column_config={
                        "Insumo": st.column_config.SelectboxColumn(options=list(ins_opts), width="large",
                                                                   help="Insumos cadastrados em 📦 Estoque"),
                        "Qtd por peça": st.column_config.NumberColumn(min_value=0, step=1, format="%g"),
                    })
                itens_calc = itens_insumos(ed_ins, ins_opts)
                custo_insumos = sum(i["custo_unit"] * q for i, q in itens_calc)
                if itens_calc:
                    st.caption("Insumos: " + " + ".join(f"{q:g}× {i['nome']} ({brl(i['custo_unit'] * q)})"
                                                        for i, q in itens_calc)
                               + f" = **{brl(custo_insumos)} por peça**")
                    sem_custo = [i["nome"] for i, _ in itens_calc if not i["custo_unit"]]
                    if sem_custo:
                        st.warning("Sem custo cadastrado (conta como R$ 0): " + ", ".join(sem_custo)
                                   + ". Preencha o “Custo un.” em 📦 Estoque → Insumos.")
            else:
                itens_calc, custo_insumos = [], 0.0
                st.caption("Cadastre os insumos em 📦 Estoque → Insumos para escolher aqui.")
            outros_extras = st.number_input("Outros extras por peça (R$)", min_value=0.0, step=0.5, key="calc_extra",
                                            help="Algo que não está cadastrado no estoque.")
            extra = custo_insumos + outros_extras
            m1, m2 = st.columns(2)
            margem = m1.number_input("Margem de lucro (%)", min_value=0.0, step=10.0,
                                     value=float(cfg["margem_padrao"]), key="calc_margem")
            taxa = m2.number_input("Taxa de venda (%)", min_value=0.0, max_value=90.0, step=1.0,
                                   value=float(cfg["taxa_venda"]), key="calc_taxa",
                                   help="Maquininha, Shopee, Elo7... o preço já embute essa taxa.")

        imp = imps.get(imp_label)
        qtd_bandeja = int(qtd_bandeja)
        horas_total = horas + minutos / 60
        # Peso e tempo sao da bandeja inteira: cada peca leva a sua parte
        gramas_un = gramas / qtd_bandeja
        horas_un = horas_total / qtd_bandeja
        custo = db.calcular_custo(gramas_un, horas_un, min_trab, extra, None, imp, cfg,
                                  tipo_filamento=tipo_fil, medias=medias)
        preco = db.preco_sugerido(custo["total"], margem, taxa)
        preco_r = arredondar_preco(preco)
        lucro = preco_r * (1 - taxa / 100) - custo["total"]

        with col_out:
            st.markdown("##### Resultado (por peça)")
            linha_cards([("Preço sugerido", brl(preco_r), ROXO, f"exato: {brl(preco)}"),
                         ("Custo", brl(custo["total"]), VERMELHO, ""),
                         ("Lucro", brl(lucro), VERDE, "já descontada a taxa")])
            if qtd_bandeja > 1:
                st.caption(f"Cada peça usa **{gramas_un:.1f} g** e **{horas_un * 60:.0f} min** de impressora "
                           f"({qtd_bandeja} peças na bandeja).")
                st.markdown(f"##### Resultado (bandeja inteira · {qtd_bandeja} peças)")
                linha_cards([("Preço sugerido", brl(preco_r * qtd_bandeja), ROXO,
                              f"exato: {brl(preco * qtd_bandeja)}"),
                             ("Custo", brl(custo["total"] * qtd_bandeja), VERMELHO, ""),
                             ("Lucro", brl(lucro * qtd_bandeja), VERDE, "já descontada a taxa")])
            partes = {k: v for k, v in custo.items() if k != "total"}
            partes["TOTAL"] = custo["total"]
            df_c = pd.DataFrame({"Parte do custo": list(partes), "Por peça": list(partes.values())})
            df_c["%"] = (df_c["Por peça"] / custo["total"] * 100).round(0) if custo["total"] else 0
            col_bandeja = f"Bandeja ({qtd_bandeja} peças)"
            formatos = {"Por peça": st.column_config.NumberColumn(format=DINHEIRO),
                        "%": st.column_config.NumberColumn(format="%.0f%%")}
            if qtd_bandeja > 1:
                df_c[col_bandeja] = df_c["Por peça"] * qtd_bandeja
                formatos[col_bandeja] = st.column_config.NumberColumn(format=DINHEIRO)
            st.dataframe(df_c, hide_index=True, use_container_width=True, column_config=formatos)
            st.caption(f"Material inclui {cfg['taxa_falha']:.0f}% a mais para falhas/suportes. "
                       f"Energia a {brl(cfg['custo_kwh'])}/kWh. Mão de obra a {brl(cfg['hora_trabalho'])}/h. "
                       "Ajuste em ⚙️ Configurações.")

            st.markdown("##### 💾 Salvar no catálogo")
            st.caption("📷 Foto do produto (opcional): escolha ou cole, ajuste o recorte e clique em "
                       "**✅ Usar esta foto**. Depois preencha os dados e clique em **Salvar produto**.")
            # Fora do formulario: componentes proprios nao funcionam dentro de st.form
            foto_colada = editor_foto(key=f"calc_foto_{ev()}", botao="✅ Usar esta foto",
                                      texto_ok="✅ Foto pronta! Agora clique em Salvar produto, logo abaixo.")
            with st.form("form_salvar_produto", clear_on_submit=True):
                n1, n2 = st.columns(2)
                nome = n1.text_input("Nome do produto *", placeholder="Ex.: Chaveiro borboleta")
                categoria = n2.text_input("Categoria", placeholder="Ex.: Chaveiros, Decoração, Vasos")
                n3, n4 = st.columns(2)
                preco_final = n3.number_input("Preço de venda (R$)", min_value=0.0, step=0.5, value=float(preco_r))
                est_min = n4.number_input("Estoque mínimo de peças prontas", min_value=0, step=1, value=0)
                fil_baixa = st.selectbox("Filamento usado (para dar baixa no estoque ao produzir)",
                                         ["— nenhum —"] + [k for k, f in fils.items()
                                                           if (f.get("tipo") or "Simples") == tipo_fil],
                                         help="Opcional. Não muda o custo, que usa a média do tipo.")
                if st.form_submit_button("Salvar produto", type="primary"):
                    if not nome.strip():
                        st.error("Dê um nome ao produto.")
                    else:
                        fil = fils.get(fil_baixa)
                        novo_id = db.inserir("produtos", {
                            "nome": nome.strip(), "categoria": categoria.strip(), "tipo_filamento": tipo_fil,
                            "filamento_id": fil["id"] if fil else None, "impressora_id": imp["id"] if imp else None,
                            "gramas": gramas_un, "horas_impressao": horas_un, "minutos_trabalho": min_trab,
                            "custo_extra": outros_extras, "margem_pct": margem, "preco_venda": preco_final,
                            "estoque_minimo": est_min, "ativo": 1,
                        })
                        db.definir_insumos_produto(novo_id, [(i["id"], q) for i, q in itens_calc])
                        aviso_foto = ""
                        if foto_colada:
                            try:
                                db.salvar_foto_produto(novo_id, foto_colada)
                                aviso_foto = " com foto"
                            except Exception as e:
                                print(f"[FOTO] erro: {e}", flush=True)
                                aviso_foto = " (a foto não abriu — envie de novo no Catálogo)"
                        salvo(f"{nome.strip()} salvo no catálogo{aviso_foto}!")
                        st.rerun()

    with tab_cat:
        produtos = db.listar("produtos")
        if not produtos:
            st.info("Nenhum produto ainda. Use a **🧮 Calculadora de preço** e clique em *Salvar produto*.")
            return
        fils_todos = opcoes_filamentos(apenas_ativos=False)
        imps_todas = opcoes_impressoras(apenas_ativos=False)
        t1, t2 = st.columns(2)
        so_ativos = t1.toggle("Mostrar só produtos ativos", value=True, key="cat_ativos")
        vitrine = t2.toggle("🖼️ Ver como vitrine (fotos e preços)", value=True, key="cat_vitrine")
        if so_ativos:
            produtos = [p for p in produtos if p["ativo"]]
        minis = db.miniaturas_produtos()

        # Produto recem-duplicado: abre a copia direto na janela de edicao
        abrir = st.session_state.pop("abrir_produto", None)
        if abrir:
            _limpar_dialogo(f"dlg_{abrir}_")
            dialogo_produto(abrir, cfg, medias, fils_todos, imps_todas)

        if vitrine:
            st.caption("Clique em **✏️ Editar** embaixo do produto para mudar foto, dados, itens extras e preço. "
                       "Para criar uma variação, abra o produto e use **📑 Duplicar este produto**.")
            st.markdown("<style>[data-testid='stImage'] img {border-radius:12px;}</style>", unsafe_allow_html=True)
            n_col = 5
            for i in range(0, len(produtos), n_col):
                for col, p in zip(st.columns(n_col), produtos[i:i + n_col]):
                    with col:
                        foto = db.obter_foto(p["id"])
                        if foto:
                            st.image(foto, use_container_width=True)
                        else:
                            st.markdown(f'<div style="aspect-ratio:1;background:{LAVANDA};border-radius:12px;'
                                        f'display:flex;align-items:center;justify-content:center;color:{ROXO};">'
                                        '📷 sem foto</div>', unsafe_allow_html=True)
                        st.markdown(f"**{p['nome']}**  \n:violet[**{brl(p['preco_venda'])}**]")
                        if p["categoria"]:
                            st.caption(p["categoria"])
                        if st.button("✏️ Editar", key=f"vt_ed_{p['id']}", use_container_width=True):
                            _limpar_dialogo(f"dlg_{p['id']}_")
                            dialogo_produto(p["id"], cfg, medias, fils_todos, imps_todas)

        ins_prod = {p["id"]: db.insumos_do_produto(p["id"]) for p in produtos}
        linhas = []
        for p in produtos:
            c = db.custo_produto(p, cfg, medias)["total"]
            fil_p = fils_todos.get(rotulo_por_id(fils_todos, p["filamento_id"]) or "") or {}
            mg = p["margem_pct"] if p["margem_pct"] is not None else cfg["margem_padrao"]
            linhas.append({
                "id": p["id"], "Foto": data_uri(minis.get(p["id"])),
                "Produto": p["nome"], "Categoria": p["categoria"] or "",
                "Tipo": p["tipo_filamento"] or fil_p.get("tipo") or "Simples",
                "Filamento": rotulo_por_id(fils_todos, p["filamento_id"]),
                "Impressora": rotulo_por_id(imps_todas, p["impressora_id"]),
                "Gramas": p["gramas"] or 0.0, "Horas": p["horas_impressao"] or 0.0,
                "Min. trabalho": p["minutos_trabalho"] or 0.0,
                "Insumos": sum(i["subtotal"] for i in ins_prod.get(p["id"], [])),
                "Outros extras": p["custo_extra"] or 0.0,
                "Margem %": mg, "Preço venda": p["preco_venda"] or 0.0,
                "Custo": c,
                "Lucro/peça": (p["preco_venda"] or 0) * (1 - cfg["taxa_venda"] / 100) - c,
                "Prontas": p["estoque_pronto"] or 0, "Ativo": bool(p["ativo"]), "Excluir?": False,
            })
        df = pd.DataFrame(linhas)
        if not vitrine:
            st.caption("✏️ Edite direto na tabela: **cada alteração é salva na hora** e vale para todo o app "
                       "(novos pedidos, vitrine, calculadora). Mudou o **preço**, a **margem** é recalculada; mudou a "
                       "**margem**, o **preço** é recalculado (terminando em ,90); mudou gramas, horas ou extras, o "
                       "**custo** muda e a margem acompanha. Gramas e horas são **por peça**. Desmarque **Ativo** para "
                       "tirar um produto de linha sem perder o histórico.")
            chave_cat = f"cat_editor_{ev()}"
            edit = st.data_editor(
                df, hide_index=True, use_container_width=True, key=chave_cat,
                disabled=["Foto", "Insumos", "Custo", "Lucro/peça", "Prontas"],
                on_change=_salvar_produtos_editados,
                args=(chave_cat, list(df["id"]), fils_todos, imps_todas, cfg, medias),
                column_config={
                    "id": None,
                    "Produto": st.column_config.TextColumn(pinned=True),
                    "Foto": st.column_config.ImageColumn(width="small", help="Envie a foto logo abaixo da tabela"),
                    "Tipo": st.column_config.SelectboxColumn(options=db.TIPOS_FILAMENTO, required=True,
                                                             help="Define o preço médio do filamento no custo"),
                    "Filamento": st.column_config.SelectboxColumn(options=list(fils_todos),
                                                                  help="Opcional: rolo que sai do estoque ao produzir"),
                    "Impressora": st.column_config.SelectboxColumn(options=list(imps_todas)),
                    "Gramas": st.column_config.NumberColumn(format="%.0f g", min_value=0),
                    "Horas": st.column_config.NumberColumn(format="%.2f h", min_value=0),
                    "Min. trabalho": st.column_config.NumberColumn(format="%.0f min", min_value=0),
                    "Insumos": st.column_config.NumberColumn(format=DINHEIRO,
                                                             help="Soma dos insumos do produto (edite logo abaixo)"),
                    "Outros extras": st.column_config.NumberColumn(format=DINHEIRO, min_value=0),
                    "Margem %": st.column_config.NumberColumn(format="%.0f%%", min_value=0),
                    "Preço venda": st.column_config.NumberColumn(format=DINHEIRO, min_value=0),
                    "Custo": st.column_config.NumberColumn(format=DINHEIRO),
                    "Lucro/peça": st.column_config.NumberColumn(format=DINHEIRO),
                })
            marcados = [int(r["id"]) for _, r in edit.iterrows() if _bool(r.get("Excluir?"))]
            if marcados:
                nomes_m = ", ".join(p["nome"] for p in produtos if p["id"] in marcados)
                st.warning(f"Marcado(s) para excluir: **{nomes_m}**. Os pedidos antigos continuam, com o nome do item. "
                           "Se só parou de vender, prefira desmarcar **Ativo**.")
                if st.button(f"🗑️ Excluir {len(marcados)} produto(s) marcado(s)", key="cat_excluir"):
                    for pid_x in marcados:
                        db.excluir("produtos", pid_x)
                    salvo(f"{len(marcados)} produto(s) excluído(s)")
                    st.rerun()

        prejuizo = [l["Produto"] for l in linhas if l["Lucro/peça"] < 0]
        if prejuizo:
            st.error("⚠️ Vendendo abaixo do custo: " + ", ".join(prejuizo))


# =====================================================================
# 📦 Estoque
# =====================================================================

def form_compra(tipo, opcoes, unidade_fn, key):
    """Formulario 'Registrar compra' para filamento ou insumo."""
    with st.form(f"form_compra_{key}", clear_on_submit=True):
        label = st.selectbox("Item", list(opcoes), key=f"compra_item_{key}")
        if tipo == "filamento":
            qtd = st.number_input("Quantos rolos?", min_value=0.0, step=1.0, value=1.0, key=f"compra_qtd_{key}")
        else:
            qtd = st.number_input("Quantidade comprada", min_value=0.0, step=1.0, value=1.0,
                                  key=f"compra_qtd_{key}")
        valor = st.number_input("Valor total pago (R$)", min_value=0.0, step=1.0, key=f"compra_valor_{key}",
                                help="Deixe 0 para usar o preço cadastrado × quantidade.")
        data_c = st.date_input("Data da compra", value=date.today(), format="DD/MM/YYYY", key=f"compra_data_{key}")
        lancar = st.checkbox("Lançar como despesa no Financeiro", value=True, key=f"compra_lancar_{key}")
        n_parc, venc, forma = campos_pagamento(f"compra_{key}", forma_padrao="Pix", colunas=False)
        if st.form_submit_button("Registrar compra", type="primary") and label in opcoes and qtd > 0:
            item = opcoes[label]
            if tipo == "filamento":
                gramas = qtd * (item["peso_rolo_g"] or 1000)
                total = valor or qtd * (item["preco_rolo"] or 0)
                db.registrar_compra("filamento", item["id"], gramas, total, data_c.isoformat(), lancar, USUARIO,
                                    n_parc, venc.isoformat(), forma)
            else:
                total = valor or qtd * (item["custo_unit"] or 0)
                db.registrar_compra("insumo", item["id"], qtd, total, data_c.isoformat(), lancar, USUARIO,
                                    n_parc, venc.isoformat(), forma)
            salvo(f"Compra registrada: {unidade_fn(item, qtd)} · {texto_parcelas(total, n_parc)}")
            st.rerun()


def pagina_estoque():
    titulo("📦 Estoque")
    tab_fil, tab_ins, tab_prod, tab_pat, tab_hist = st.tabs(
        ["🧵 Filamentos", "🧰 Insumos", "🎁 Peças prontas", "🏛️ Patrimônio", "📜 Histórico"])

    # ---------- Patrimonio: equipamentos do estudio (compras da categoria Equipamentos)
    with tab_pat:
        bens = db.listar_patrimonio()
        if not bens:
            st.info("Nenhum equipamento ainda. Compras lançadas no 💰 Financeiro com a categoria **Equipamentos** "
                    "aparecem aqui sozinhas.")
        else:
            linha_cards([
                ("Patrimônio do estúdio", brl(sum(b["valor"] for b in bens)), ROXO, f"{len(bens)} item(ns)"),
                ("Já pago", brl(sum(b["pago"] for b in bens)), VERDE, "parcelas vencidas e compras à vista"),
                ("Falta pagar", brl(sum(b["falta"] for b in bens)), VERMELHO, "parcelas que ainda vão vencer"),
            ])
            st.caption("Tudo o que foi comprado como **Equipamentos** (impressora, ferramentas, organizadores…). "
                       "Para incluir um item, lance a compra no 💰 Financeiro com essa categoria. A coluna "
                       "**Observação** (onde fica, garantia, número de série…) é salva na hora.")
            df_pat = pd.DataFrame([{
                "Item": b["item"], "Data da compra": para_data(b["data"]), "Valor": b["valor"],
                "Pagamento": b["pagamento"], "Já pago": b["pago"], "Falta pagar": b["falta"],
                "Observação": b["obs"],
            } for b in bens])
            chave_pat = f"pat_editor_{ev()}"
            st.data_editor(
                df_pat, hide_index=True, use_container_width=True, key=chave_pat,
                disabled=["Item", "Data da compra", "Valor", "Pagamento", "Já pago", "Falta pagar"],
                on_change=_salvar_notas_patrimonio, args=(chave_pat, [b["chave"] for b in bens]),
                column_config={
                    "Item": st.column_config.TextColumn(pinned=True, width="large"),
                    "Data da compra": st.column_config.DateColumn(format="DD/MM/YYYY"),
                    "Valor": st.column_config.NumberColumn(format=DINHEIRO),
                    "Já pago": st.column_config.NumberColumn(format=DINHEIRO),
                    "Falta pagar": st.column_config.NumberColumn(format=DINHEIRO),
                    "Observação": st.column_config.TextColumn(width="large"),
                })

    # ---------- Filamentos
    with tab_fil:
        fils = db.listar("filamentos")
        ativos = [f for f in fils if f["ativo"]]
        valor_estoque = sum((f["estoque_g"] or 0) * (f["preco_rolo"] or 0) / (f["peso_rolo_g"] or 1000)
                            for f in ativos)
        baixos = [f for f in ativos if (f["estoque_g"] or 0) <= (f["estoque_minimo_g"] or 0)]
        linha_cards([
            ("Filamento em estoque", f"{sum((f['estoque_g'] or 0) for f in ativos) / 1000:.2f} kg".replace(".", ","),
             ROXO, f"{len(ativos)} cor(es)/material(is)"),
            ("Valor parado em filamento", brl(valor_estoque), AZUL, ""),
            ("Precisa comprar", str(len(baixos)), VERMELHO if baixos else VERDE, "abaixo do mínimo"),
        ])

        c1, c2, c3 = st.columns(3)
        with c1:
            with st.expander("➕ Cadastrar filamento"):
                with st.form("form_novo_fil", clear_on_submit=True):
                    material = st.selectbox("Material", db.MATERIAIS)
                    tipo_novo = st.selectbox("Tipo", db.TIPOS_FILAMENTO,
                                             help="Simples ou Especial (silk, velvet, glitter...). Define o preço "
                                                  "médio por kg usado no custo das peças.")
                    cor = st.text_input("Cor *", placeholder="Ex.: Lilás, Branco, Rosa bebê")
                    marca = st.text_input("Marca", placeholder="Ex.: Voolt3D, 3D Lab, Bambu")
                    preco_rolo = st.number_input("Preço do rolo (R$)", min_value=0.0, step=1.0)
                    peso_rolo = st.number_input("Peso do rolo (g)", min_value=1.0, step=50.0, value=1000.0)
                    est_ini = st.number_input("Rolos que vocês já têm (pode ser 0,5)", min_value=0.0, step=0.5)
                    minimo = st.number_input("Avisar quando tiver menos de (g)", min_value=0.0, step=50.0, value=300.0)
                    if st.form_submit_button("Cadastrar", type="primary"):
                        if not cor.strip():
                            st.error("Informe a cor.")
                        else:
                            fid = db.inserir("filamentos", {
                                "material": material, "cor": cor.strip(), "marca": marca.strip(),
                                "tipo": tipo_novo,
                                "preco_rolo": preco_rolo, "peso_rolo_g": peso_rolo, "estoque_g": 0,
                                "estoque_minimo_g": minimo, "ativo": 1})
                            if est_ini > 0:
                                db.ajustar_estoque("filamento", fid, est_ini * peso_rolo, "Estoque inicial")
                            salvo("Filamento cadastrado!")
                            st.rerun()
        fil_opts = opcoes_filamentos()
        with c2:
            with st.expander("🛒 Registrar compra de filamento"):
                if fil_opts:
                    form_compra("filamento", fil_opts,
                                lambda f, q: f"{q:g} rolo(s) de {db.nome_filamento(f)}", "fil")
                else:
                    st.caption("Cadastre um filamento primeiro.")
        with c3:
            with st.expander("⚖️ Pesei o rolo (corrigir estoque)"):
                if fil_opts:
                    with st.form("form_ajuste_fil", clear_on_submit=True):
                        label = st.selectbox("Filamento", list(fil_opts))
                        real = st.number_input("Quanto tem de verdade agora? (g)", min_value=0.0, step=10.0,
                                               help="Peso do rolo na balança menos o carretel vazio (~200–250 g).")
                        if st.form_submit_button("Corrigir estoque", type="primary"):
                            f = fil_opts[label]
                            dif = real - (f["estoque_g"] or 0)
                            if dif:
                                db.ajustar_estoque("filamento", f["id"], dif, "Conferência (pesagem)")
                            salvo(f"Estoque de {db.nome_filamento(f)} ajustado para {real:.0f} g")
                            st.rerun()
                else:
                    st.caption("Cadastre um filamento primeiro.")

        if fils:
            df = pd.DataFrame([{
                "id": f["id"], "Material": f["material"], "Tipo": f.get("tipo") or "Simples",
                "Cor": f["cor"], "Marca": f["marca"] or "",
                "Preço rolo": f["preco_rolo"] or 0.0, "Peso rolo (g)": f["peso_rolo_g"] or 1000.0,
                "R$/kg": (f["preco_rolo"] or 0) / (f["peso_rolo_g"] or 1000) * 1000,
                "Em estoque (g)": f["estoque_g"] or 0.0,
                "Rolos": (f["estoque_g"] or 0) / (f["peso_rolo_g"] or 1000),
                "Mínimo (g)": f["estoque_minimo_g"] or 0.0,
                "Situação": "🔴 Comprar" if (f["estoque_g"] or 0) <= (f["estoque_minimo_g"] or 0) else "🟢 OK",
                "Obs": f["obs"] or "", "Ativo": bool(f["ativo"]), "Excluir?": False,
            } for f in fils])
            st.caption("O estoque muda sozinho com compras, produção e pedidos entregues. "
                       "Para corrigir, use **⚖️ Pesei o rolo**.")
            edit = st.data_editor(
                df, hide_index=True, use_container_width=True, key=f"fil_editor_{ev()}",
                disabled=["R$/kg", "Em estoque (g)", "Rolos", "Situação"],
                column_config={
                    "id": None,
                    "Material": st.column_config.SelectboxColumn(options=db.MATERIAIS),
                    "Tipo": st.column_config.SelectboxColumn(options=db.TIPOS_FILAMENTO, required=True),
                    "Preço rolo": st.column_config.NumberColumn(format=DINHEIRO, min_value=0),
                    "R$/kg": st.column_config.NumberColumn(format=DINHEIRO),
                    "Peso rolo (g)": st.column_config.NumberColumn(format="%.0f", min_value=1),
                    "Em estoque (g)": st.column_config.NumberColumn(format="%.0f"),
                    "Rolos": st.column_config.NumberColumn(format="%.2f"),
                    "Mínimo (g)": st.column_config.NumberColumn(format="%.0f", min_value=0),
                })
            if st.button("💾 Salvar filamentos", type="primary", key="fil_salvar"):
                aplicar_edicoes("filamentos", edit, lambda r: {
                    "material": _txt(r["Material"]) or "PLA", "tipo": _txt(r["Tipo"]) or "Simples",
                    "cor": _txt(r["Cor"]) or "?",
                    "marca": _txt(r["Marca"]), "preco_rolo": _num(r["Preço rolo"]),
                    "peso_rolo_g": _num(r["Peso rolo (g)"], 1000) or 1000,
                    "estoque_minimo_g": _num(r["Mínimo (g)"]), "obs": _txt(r["Obs"]),
                    "ativo": 1 if _bool(r["Ativo"]) else 0})
                salvo("Filamentos salvos!")
                st.rerun()

    # ---------- Insumos
    with tab_ins:
        st.caption("Tudo que não é filamento: embalagens, ímãs, argolas de chaveiro, tags, tintas, colas...")
        c1, c2, c3 = st.columns(3)
        with c1:
            with st.expander("➕ Cadastrar insumo"):
                with st.form("form_novo_ins", clear_on_submit=True):
                    nome = st.text_input("Nome *", placeholder="Ex.: Argola de chaveiro")
                    unidade = st.selectbox("Unidade", ["un", "pacote", "m", "ml", "g", "folha"])
                    custo_u = st.number_input("Custo por unidade (R$)", min_value=0.0, step=0.1)
                    est_ini = st.number_input("Quantidade que já tem", min_value=0.0, step=1.0)
                    minimo = st.number_input("Avisar quando tiver menos de", min_value=0.0, step=1.0)
                    extra = st.checkbox("Usar como item extra dos produtos", value=True,
                                        help="Desmarque para cola, tinta, ferramentas: o que não dá para contar por peça")
                    if st.form_submit_button("Cadastrar", type="primary"):
                        if not nome.strip():
                            st.error("Informe o nome.")
                        else:
                            iid = db.inserir("insumos", {"nome": nome.strip(), "unidade": unidade,
                                                         "custo_unit": custo_u, "estoque": 0,
                                                         "estoque_minimo": minimo, "ativo": 1,
                                                         "item_extra": 1 if extra else 0})
                            if est_ini > 0:
                                db.ajustar_estoque("insumo", iid, est_ini, "Estoque inicial")
                            salvo("Insumo cadastrado!")
                            st.rerun()
        ins_opts = {f"#{i['id']} {i['nome']}": i for i in db.listar("insumos", True)}
        with c2:
            with st.expander("🛒 Registrar compra de insumo"):
                if ins_opts:
                    form_compra("insumo", ins_opts, lambda i, q: f"{q:g} {i['unidade']} de {i['nome']}", "ins")
                else:
                    st.caption("Cadastre um insumo primeiro.")
        with c3:
            with st.expander("🔢 Contei (corrigir estoque)"):
                if ins_opts:
                    with st.form("form_ajuste_ins", clear_on_submit=True):
                        label = st.selectbox("Insumo", list(ins_opts))
                        real = st.number_input("Quantidade real agora", min_value=0.0, step=1.0)
                        motivo = st.text_input("Motivo", value="Conferência / uso")
                        if st.form_submit_button("Corrigir", type="primary"):
                            i = ins_opts[label]
                            dif = real - (i["estoque"] or 0)
                            if dif:
                                db.ajustar_estoque("insumo", i["id"], dif, motivo or "Conferência")
                            salvo("Estoque ajustado!")
                            st.rerun()
                else:
                    st.caption("Cadastre um insumo primeiro.")

        insumos = db.listar("insumos")
        if insumos:
            df = pd.DataFrame([{
                "id": i["id"], "Insumo": i["nome"], "Unidade": i["unidade"],
                "Custo un.": i["custo_unit"] or 0.0, "Em estoque": i["estoque"] or 0.0,
                "Mínimo": i["estoque_minimo"] or 0.0,
                "Situação": "🔴 Comprar" if (i["estoque_minimo"] or 0) > 0 and (i["estoque"] or 0) <= i["estoque_minimo"]
                else "🟢 OK",
                "Item extra?": bool(i.get("item_extra", 1) if i.get("item_extra") is not None else 1),
                "Ativo": bool(i["ativo"]), "Excluir?": False,
            } for i in insumos])
            st.caption("✏️ Cada alteração é salva na hora. **Item extra?** marcado = aparece na lista de itens "
                       "extras dos produtos e da calculadora (para embalagem, argola, cartão…). Desmarque o que não "
                       "dá para contar por peça, como cola ou ferramentas.")
            chave_ins = f"ins_editor_{ev()}"
            edit = st.data_editor(df, hide_index=True, use_container_width=True, key=chave_ins,
                                  disabled=["Em estoque", "Situação"],
                                  on_change=_salvar_insumos_editados, args=(chave_ins, list(df["id"])),
                                  column_config={"id": None,
                                                 "Insumo": st.column_config.TextColumn(pinned=True, width="large"),
                                                 "Custo un.": st.column_config.NumberColumn(format=DINHEIRO),
                                                 "Item extra?": st.column_config.CheckboxColumn(
                                                     help="Aparece na lista de itens extras dos produtos")})
            marcados = [int(r["id"]) for _, r in edit.iterrows() if _bool(r.get("Excluir?"))]
            if marcados:
                nomes_m = ", ".join(i["nome"] for i in insumos if i["id"] in marcados)
                st.warning(f"Marcado(s) para excluir: **{nomes_m}**. Se só não usa mais, prefira desmarcar **Ativo**.")
                if st.button(f"🗑️ Excluir {len(marcados)} insumo(s) marcado(s)", key="ins_excluir"):
                    for iid in marcados:
                        db.excluir("insumos", iid)
                    salvo(f"{len(marcados)} insumo(s) excluído(s)")
                    st.rerun()

    # ---------- Pecas prontas
    with tab_prod:
        st.caption("Peças do catálogo já impressas, prontas para vender. Ao registrar uma produção, o filamento e os "
                   "insumos do produto (embalagens...) são descontados. Ao entregar um pedido, as peças saem daqui "
                   "(e se faltar, a produção é registrada na hora).")
        prods = db.listar("produtos", apenas_ativos=True)
        if not prods:
            st.info("Cadastre produtos em **🏷️ Produtos & Preços** primeiro.")
        else:
            prod_opts = {f"#{p['id']} {p['nome']}": p for p in prods}
            c1, c2 = st.columns(2)
            with c1:
                with st.form("form_producao", clear_on_submit=True):
                    st.markdown("##### 🖨️ Registrar produção")
                    label = st.selectbox("Produto", list(prod_opts))
                    qtd = st.number_input("Quantas peças ficaram prontas?", min_value=1, step=1, value=1)
                    if st.form_submit_button("Registrar", type="primary"):
                        p = prod_opts[label]
                        db.registrar_producao(p["id"], int(qtd))
                        usado = (p["gramas"] or 0) * qtd
                        salvo(f"{int(qtd)}x {p['nome']} no estoque" + (f" · {usado:.0f} g de filamento usados"
                                                                        if usado else ""))
                        st.rerun()
            with c2:
                with st.form("form_ajuste_prod", clear_on_submit=True):
                    st.markdown("##### 🔢 Contei as peças (corrigir)")
                    label = st.selectbox("Produto", list(prod_opts), key="aj_prod_sel")
                    real = st.number_input("Quantidade real", min_value=0, step=1)
                    if st.form_submit_button("Corrigir", type="primary"):
                        p = prod_opts[label]
                        dif = int(real) - int(p["estoque_pronto"] or 0)
                        if dif:
                            db.ajustar_estoque("produto", p["id"], dif, "Conferência")
                        salvo("Estoque de peças ajustado!")
                        st.rerun()
            df = pd.DataFrame([{
                "Produto": p["nome"], "Categoria": p["categoria"] or "",
                "Prontas": int(p["estoque_pronto"] or 0), "Mínimo": int(p["estoque_minimo"] or 0),
                "Situação": "🟡 Produzir" if (p["estoque_minimo"] or 0) > 0 and
                (p["estoque_pronto"] or 0) < p["estoque_minimo"] else "🟢 OK",
                "Preço venda": float(p["preco_venda"] or 0),
                "Valor em estoque": (p["estoque_pronto"] or 0) * (p["preco_venda"] or 0),
            } for p in prods])
            st.caption("✏️ Edite **Prontas, Mínimo, Categoria e Preço de venda** direto na tabela: salva na hora. "
                       "Mudar *Prontas* corrige o estoque (fica no 📜 Histórico); categoria e preço também mudam no "
                       "catálogo (o preço recalcula a margem). *Valor em estoque* = prontas × preço.")
            cfg_e = db.get_config()
            chave_pecas = f"pecas_editor_{ev()}"
            st.data_editor(
                df, hide_index=True, use_container_width=True, key=chave_pecas,
                disabled=["Produto", "Situação", "Valor em estoque"],
                on_change=_salvar_pecas_editadas,
                args=(chave_pecas, [p["id"] for p in prods], opcoes_filamentos(apenas_ativos=False),
                      opcoes_impressoras(apenas_ativos=False), cfg_e, db.medias_filamento(cfg_e)),
                column_config={
                    "Produto": st.column_config.TextColumn(pinned=True, width="large"),
                    "Prontas": st.column_config.NumberColumn(min_value=0, step=1, format="%d"),
                    "Mínimo": st.column_config.NumberColumn(min_value=0, step=1, format="%d",
                                                            help="Avisa para produzir quando tiver menos que isso"),
                    "Preço venda": st.column_config.NumberColumn(min_value=0, format=DINHEIRO),
                    "Valor em estoque": st.column_config.NumberColumn(format=DINHEIRO)})

    # ---------- Historico
    with tab_hist:
        movs = db.get_movimentos(300)
        if not movs:
            st.caption("Nenhuma movimentação ainda.")
        else:
            nomes = {("filamento", f["id"]): db.nome_filamento(f) for f in db.listar("filamentos")}
            nomes.update({("insumo", i["id"]): i["nome"] for i in db.listar("insumos")})
            nomes.update({("produto", p["id"]): p["nome"] for p in db.listar("produtos")})
            unid = {"filamento": "g", "insumo": "", "produto": "peça(s)"}
            icone = {"filamento": "🧵", "insumo": "🧰", "produto": "🎁"}
            st.dataframe(pd.DataFrame([{
                "Data": fmt_data(m["data"]),
                "Item": f"{icone[m['tipo_item']]} {nomes.get((m['tipo_item'], m['item_id']), '(excluído)')}",
                "Movimento": f"{'+' if m['qtd'] > 0 else ''}{m['qtd']:g} {unid[m['tipo_item']]}",
                "Motivo": m["motivo"],
            } for m in movs]), hide_index=True, use_container_width=True)


# =====================================================================
# 💰 Financeiro
# =====================================================================

def campos_pagamento(key, forma_padrao="Cartão de crédito", colunas=True):
    """Campos 'parcelas / 1o vencimento / forma' para usar dentro de um st.form."""
    cols = st.columns(3) if colunas else [st.container(), st.container(), st.container()]
    n = cols[0].number_input("Parcelas", min_value=1, max_value=48, step=1, value=1, key=f"{key}_parc",
                             help="1 = à vista")
    venc = cols[1].date_input("Vencimento da 1ª parcela", value=date.today(), format="DD/MM/YYYY",
                              key=f"{key}_venc",
                              help="No cartão: o vencimento da fatura em que cai a 1ª parcela. "
                                   "À vista: o dia do pagamento.")
    forma = cols[2].selectbox("Forma de pagamento", db.FORMAS_PAGAMENTO,
                              index=db.FORMAS_PAGAMENTO.index(forma_padrao), key=f"{key}_forma")
    return int(n), venc, forma


def texto_parcelas(total, n):
    if n <= 1:
        return f"à vista ({brl(total)})"
    base = round(total / n, 2)
    ultima = round(total - base * (n - 1), 2)
    return f"{n}x de {brl(base)}" + (f" (última {brl(ultima)})" if abs(ultima - base) >= 0.01 else "")


def situacao_vencimento(data_iso, pago):
    if pago:
        return "✅ Pago"
    venc = para_data(data_iso)
    hoje = date.today()
    if venc is None:
        return "⏳ A pagar"
    if venc < hoje:
        return f"⚠️ Vencida há {(hoje - venc).days}d"
    if venc == hoje:
        return "🔔 Vence hoje"
    return f"⏳ Vence em {(venc - hoje).days}d"


def pagina_financeiro():
    titulo("💰 Financeiro")
    tab_mes, tab_parc, tab_pagar, tab_fixas = st.tabs(
        ["📅 Movimento do mês", "💳 Compras parceladas", "📌 Contas a pagar", "🔁 Despesas fixas"])
    with tab_mes:
        aba_movimento_mes()
    with tab_parc:
        aba_compras_parceladas()
    with tab_pagar:
        aba_contas_a_pagar()
    with tab_fixas:
        aba_despesas_fixas()


def aba_movimento_mes():
    c1, _ = st.columns([1, 3])
    with c1:
        mes = seletor_mes("fin_mes")
    ini, fim = intervalo_mes(mes)
    lancs = db.listar_lancamentos(ini, fim)
    entradas = sum(l["valor"] for l in lancs if l["tipo"] == "entrada")
    saidas = sum(l["valor"] for l in lancs if l["tipo"] == "saida")
    em_parcelas = sum(l["valor"] for l in lancs if l["tipo"] == "saida" and l["parcelamento_id"])
    falta_pagar = sum(l["valor"] for l in lancs if l["tipo"] == "saida" and not l["pago"])
    linha_cards([
        ("Entradas", brl(entradas), VERDE, mes_label(mes)),
        ("Despesas", brl(saidas), VERMELHO,
         f"{brl(em_parcelas)} em parcelas" if em_parcelas else mes_label(mes)),
        ("Resultado", brl(entradas - saidas), VERDE if entradas >= saidas else VERMELHO, "entradas − despesas"),
        ("Falta pagar no mês", brl(falta_pagar), AMBAR, "contas e parcelas em aberto"),
        card_saldo(),
    ])

    with st.expander("➕ Novo lançamento à vista", expanded=not lancs):
        tipo = st.radio("Tipo", ["Despesa (saída)", "Entrada"], horizontal=True, key="fin_tipo")
        eh_saida = tipo.startswith("Despesa")
        with st.form("form_lanc", clear_on_submit=True):
            l1, l2, l3 = st.columns(3)
            data_l = l1.date_input("Data", value=date.today(), format="DD/MM/YYYY")
            categoria = l2.selectbox("Categoria", db.CATEGORIAS_SAIDA if eh_saida else db.CATEGORIAS_ENTRADA)
            valor = l3.number_input("Valor (R$)", min_value=0.0, step=1.0)
            l4, l5, l6 = st.columns([2, 1, 1])
            descricao = l4.text_input("Descrição", placeholder="Ex.: DAS do MEI, anúncio no Instagram...")
            forma = l5.selectbox("Forma de pagamento", db.FORMAS_PAGAMENTO)
            with l6:
                st.write("")
                pago = st.checkbox("Já foi pago/recebido", value=True,
                                   help="Desmarque para uma conta que ainda vai vencer (ela aparece em Contas a pagar).")
            if st.form_submit_button("Lançar", type="primary"):
                if valor <= 0:
                    st.error("Informe um valor maior que zero.")
                else:
                    db.inserir_lancamento(data_l.isoformat(), "saida" if eh_saida else "entrada", categoria,
                                          descricao.strip(), valor, forma, USUARIO, pago)
                    salvo("Lançamento registrado!")
                    st.rerun()
        st.caption("💡 Comprou parcelado? Use a aba **💳 Compras parceladas**. Vendas entram sozinhas pelo "
                   "valor recebido no pedido, e compras de filamento/insumo pela tela de Estoque.")

    if not lancs:
        st.info(f"Nenhum lançamento em {mes_label(mes)}.")
        return

    st.markdown(f"#### Lançamentos de {mes_label(mes)}")
    todas_cat = list(dict.fromkeys(db.CATEGORIAS_SAIDA + db.CATEGORIAS_ENTRADA +
                                   [l["categoria"] for l in lancs if l["categoria"]]))

    def origem(l):
        if l["pedido_id"]:
            return f"Pedido #{l['pedido_id']}"
        if l["parcelamento_id"]:
            return f"Parcela {l['parcela_num']}/{l['parcela_total']}"
        if l.get("fixa_id"):
            return "Despesa fixa"
        return "Manual"

    df = pd.DataFrame([{
        "id": l["id"], "Data": para_data(l["data"]),
        "Tipo": "🟢 Entrada" if l["tipo"] == "entrada" else "🔴 Saída",
        "Categoria": l["categoria"], "Descrição": l["descricao"], "Valor": l["valor"],
        "Pagamento": l["forma_pagamento"] or "", "Pago": bool(l["pago"]), "Origem": origem(l),
        "Excluir?": False,
    } for l in lancs])
    edit = st.data_editor(
        df, hide_index=True, use_container_width=True, key=f"fin_editor_{mes}_{ev()}", disabled=["Origem"],
        column_config={
            "id": None,
            "Data": st.column_config.DateColumn(format="DD/MM/YYYY"),
            "Tipo": st.column_config.SelectboxColumn(options=["🟢 Entrada", "🔴 Saída"]),
            "Categoria": st.column_config.SelectboxColumn(options=todas_cat),
            "Valor": st.column_config.NumberColumn(format=DINHEIRO, min_value=0),
            "Pagamento": st.column_config.SelectboxColumn(options=db.FORMAS_PAGAMENTO),
            "Pago": st.column_config.CheckboxColumn(help="Desmarcado = ainda vai pagar/receber"),
        })
    st.caption("Parcelas: dá para mudar data, valor (ex.: juros) e marcar como paga aqui; para apagar, "
               "exclua a compra inteira na aba 💳 Compras parceladas.")
    if st.button("💾 Salvar lançamentos", type="primary", key="fin_salvar"):
        ignorados = 0
        por_id = {l["id"]: l for l in lancs}
        for _, r in edit.iterrows():
            rid = int(r["id"])
            orig = por_id[rid]
            d = r["Data"]
            nova_data = orig["data"] if d is None or pd.isna(d) else pd.to_datetime(d).date().isoformat()
            if orig["pedido_id"]:
                # Recebimento de pedido: so muda pelo proprio pedido
                if _bool(r["Excluir?"]) or _num(r["Valor"]) != orig["valor"]:
                    ignorados += 1
                continue
            if orig["parcelamento_id"]:
                if _bool(r["Excluir?"]):
                    ignorados += 1
                db.atualizar_lancamento(rid, {"data": nova_data, "valor": abs(_num(r["Valor"])),
                                              "pago": 1 if _bool(r["Pago"]) else 0,
                                              "forma_pagamento": _txt(r["Pagamento"])})
                continue
            if _bool(r["Excluir?"]):
                db.excluir_lancamento(rid)
                continue
            db.atualizar_lancamento(rid, {
                "data": nova_data,
                "tipo": "entrada" if "Entrada" in _txt(r["Tipo"]) else "saida",
                "categoria": _txt(r["Categoria"]), "descricao": _txt(r["Descrição"]),
                "valor": abs(_num(r["Valor"])), "forma_pagamento": _txt(r["Pagamento"]),
                "pago": 1 if _bool(r["Pago"]) else 0,
            })
        if ignorados:
            st.session_state["fin_aviso"] = (f"{ignorados} alteração(ões) não foram feitas: recebimentos de pedidos "
                                             "mudam pelo pedido, e parcelas são excluídas pela compra parcelada.")
        salvo("Lançamentos salvos!")
        st.rerun()
    if "fin_aviso" in st.session_state:
        st.warning(st.session_state.pop("fin_aviso"))

    desp = {}
    for l in lancs:
        if l["tipo"] == "saida":
            desp[l["categoria"] or "Outros"] = desp.get(l["categoria"] or "Outros", 0) + l["valor"]
    g1, g2 = st.columns(2)
    with g1:
        st.markdown("#### 🧾 Despesas por categoria")
        if desp:
            itens = sorted(desp.items(), key=lambda x: x[1])
            fig = go.Figure(go.Bar(x=[v for _, v in itens], y=[c for c, _ in itens], orientation="h",
                                   marker_color=ROSA, text=[brl(v) for _, v in itens], textposition="auto"))
            fig.update_layout(xaxis_tickprefix="R$ ", showlegend=False)
            st.plotly_chart(layout_grafico(fig, 300), key="graf_fin_cat")
        else:
            st.caption("Sem despesas neste mês.")
    with g2:
        st.markdown("#### 📈 Últimos 12 meses")
        res = db.resumo_mensal(12)
        if res:
            dfr = pd.DataFrame(res)
            dfr["Mês"] = dfr["mes"].map(mes_label)
            fig = go.Figure()
            fig.add_bar(x=dfr["Mês"], y=dfr["entradas"], name="Entradas", marker_color=VERDE)
            fig.add_bar(x=dfr["Mês"], y=dfr["saidas"], name="Despesas", marker_color=VERMELHO)
            fig.update_layout(barmode="group", yaxis_tickprefix="R$ ")
            st.plotly_chart(layout_grafico(fig, 300), key="graf_fin_mensal")


def aba_compras_parceladas():
    compras = db.listar_parcelamentos()
    ativas = [p for p in compras if p["proxima"]]
    mes_atual = date.today().strftime("%Y-%m")
    neste_mes = sum(l["valor"] for p in compras for l in p["parcelas"] if l["data"][:7] == mes_atual)
    linha_cards([
        ("Compras em andamento", str(len(ativas)), AZUL, f"{len(compras) - len(ativas)} já quitada(s)"),
        ("Falta pagar", brl(sum(p["valor_restante"] for p in compras)), VERMELHO, "soma das parcelas em aberto"),
        ("Parcelas deste mês", brl(neste_mes), ROSA, mes_label(mes_atual)),
        ("Já pago", brl(sum(p["valor_pago"] for p in compras)), VERDE, "parcelas quitadas"),
    ])

    with st.expander("➕ Registrar compra parcelada", expanded=not compras):
        st.caption("Ex.: a impressora em 10x no cartão. Cada parcela entra como despesa no mês em que vence, "
                   "e as futuras ficam em **📌 Contas a pagar**.")
        with st.form("form_parcelada", clear_on_submit=True):
            f1, f2 = st.columns([2, 1])
            descricao = f1.text_input("O que foi comprado *", placeholder="Ex.: Impressora Bambu A1")
            fornecedor = f2.text_input("Loja / fornecedor", placeholder="Ex.: Mercado Livre")
            f3, f4, f5 = st.columns(3)
            categoria = f3.selectbox("Categoria", db.CATEGORIAS_SAIDA,
                                     index=db.CATEGORIAS_SAIDA.index("Equipamentos"))
            valor = f4.number_input("Valor total (R$)", min_value=0.0, step=10.0,
                                    help="O total que vai pagar somando todas as parcelas (com juros, se tiver).")
            data_compra = f5.date_input("Data da compra", value=date.today(), format="DD/MM/YYYY")
            n, venc, forma = campos_pagamento("parc_fin")
            if st.form_submit_button("Registrar compra", type="primary"):
                if not descricao.strip() or valor <= 0:
                    st.error("Preencha o que foi comprado e o valor total.")
                else:
                    db.registrar_despesa(descricao.strip(), categoria, valor, n, venc.isoformat(),
                                         data_compra.isoformat(), forma, fornecedor.strip(), USUARIO)
                    salvo(f"{descricao.strip()}: {texto_parcelas(valor, n)}")
                    st.rerun()

    if not compras:
        st.info("Nenhuma compra parcelada registrada.")
        return

    so_ativas = st.toggle("Mostrar só as que ainda têm parcelas", value=True, key="parc_so_ativas")
    lista = ativas if so_ativas else compras
    if lista:
        st.dataframe(pd.DataFrame([{
            "Compra": p["descricao"], "Loja": p["fornecedor"] or "", "Categoria": p["categoria"],
            "Data": fmt_data(p["data_compra"]), "Total": p["valor_total"],
            "Parcelas": f"{p['pagas']}/{p['n_parcelas']} pagas",
            "Progresso": 100 * p["pagas"] / p["n_parcelas"] if p["n_parcelas"] else 100.0,
            "Falta pagar": p["valor_restante"],
            "Próxima": (f"{fmt_data(p['proxima']['data'])} · {brl(p['proxima']['valor'])}"
                        if p["proxima"] else "✅ Quitada"),
            "Forma": p["forma_pagamento"] or "",
        } for p in lista]), hide_index=True, use_container_width=True, column_config={
            "Total": st.column_config.NumberColumn(format=DINHEIRO),
            "Falta pagar": st.column_config.NumberColumn(format=DINHEIRO),
            "Progresso": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f%%"),
        })
    else:
        st.success("Todas as compras parceladas estão quitadas! 🎉")

    st.markdown("#### 🔎 Parcelas de uma compra")
    opts = {f"#{p['id']} {p['descricao']} — {texto_parcelas(p['valor_total'], p['n_parcelas'])}": p
            for p in compras}
    sel = st.selectbox("Compra", list(opts), key="parc_sel")
    p = opts[sel]
    df = pd.DataFrame([{
        "id": l["id"], "Parcela": f"{l['parcela_num']}/{l['parcela_total']}", "Vencimento": para_data(l["data"]),
        "Valor": l["valor"], "Pago": bool(l["pago"]), "Situação": situacao_vencimento(l["data"], l["pago"]),
    } for l in p["parcelas"]])
    edit = st.data_editor(df, hide_index=True, use_container_width=True, key=f"parc_editor_{p['id']}_{ev()}",
                          disabled=["Parcela", "Situação"],
                          column_config={"id": None,
                                         "Vencimento": st.column_config.DateColumn(format="DD/MM/YYYY"),
                                         "Valor": st.column_config.NumberColumn(format=DINHEIRO, min_value=0)})
    b1, b2 = st.columns([1, 3])
    if b1.button("💾 Salvar parcelas", type="primary", key=f"parc_salvar_{p['id']}"):
        orig = {l["id"]: l for l in p["parcelas"]}
        for _, r in edit.iterrows():
            rid = int(r["id"])
            d = r["Vencimento"]
            db.atualizar_lancamento(rid, {
                "data": orig[rid]["data"] if d is None or pd.isna(d) else pd.to_datetime(d).date().isoformat(),
                "valor": abs(_num(r["Valor"])), "pago": 1 if _bool(r["Pago"]) else 0})
        salvo("Parcelas salvas!")
        st.rerun()
    with b2.expander("🗑️ Excluir esta compra"):
        st.caption("Apaga a compra e todas as parcelas dela do Financeiro (inclusive as já pagas). "
                   "Use se lançou errado.")
        conf = st.checkbox("Sim, excluir a compra e as parcelas", key=f"parc_del_conf_{p['id']}")
        if st.button("Excluir compra", disabled=not conf, key=f"parc_del_{p['id']}"):
            db.excluir_parcelamento(p["id"])
            salvo("Compra parcelada excluída")
            st.rerun()


def aba_contas_a_pagar():
    contas = db.contas_a_pagar()
    hoje = date.today()
    vencidas = [l for l in contas if para_data(l["data"]) and para_data(l["data"]) <= hoje]
    prox30 = [l for l in contas if para_data(l["data"]) and hoje < para_data(l["data"]) <= hoje + timedelta(days=30)]
    linha_cards([
        ("Vencidas / vencem hoje", brl(sum(l["valor"] for l in vencidas)), VERMELHO, f"{len(vencidas)} conta(s)"),
        ("Próximos 30 dias", brl(sum(l["valor"] for l in prox30)), AMBAR, f"{len(prox30)} conta(s)"),
        ("Total a pagar", brl(sum(l["valor"] for l in contas)), AZUL, "inclui parcelas futuras"),
    ])
    if not contas:
        st.success("Nenhuma conta em aberto. 🎉")
        return

    if vencidas:
        st.caption("Pagou no cartão ou débito automático? Marque de uma vez as que já venceram:")
        if st.button(f"✅ Marcar as {len(vencidas)} vencida(s) como pagas", key="pagar_vencidas"):
            n = db.marcar_vencidas_pagas()
            salvo(f"{n} conta(s) marcada(s) como paga(s)")
            st.rerun()

    st.markdown("#### 📋 Em aberto")
    df = pd.DataFrame([{
        "id": l["id"], "Vencimento": fmt_data(l["data"]), "Situação": situacao_vencimento(l["data"], False),
        "Descrição": l["descricao"], "Categoria": l["categoria"], "Valor": l["valor"],
        "Forma": l["forma_pagamento"] or "", "Pago": False,
    } for l in contas])
    edit = st.data_editor(df, hide_index=True, use_container_width=True, key=f"pagar_editor_{ev()}",
                          disabled=["Vencimento", "Situação", "Descrição", "Categoria", "Valor", "Forma"],
                          column_config={"id": None, "Valor": st.column_config.NumberColumn(format=DINHEIRO),
                                         "Pago": st.column_config.CheckboxColumn(help="Marque o que já pagou")})
    if st.button("💾 Salvar pagamentos", type="primary", key="pagar_salvar"):
        ids = [int(r["id"]) for _, r in edit.iterrows() if _bool(r["Pago"])]
        if ids:
            db.marcar_pago(ids)
            salvo(f"{len(ids)} conta(s) paga(s)!")
        st.rerun()

    st.markdown("#### 📆 Compromissos por mês")
    proj = db.projecao_a_pagar()
    dfp = pd.DataFrame(proj)
    dfp["Mês"] = dfp["mes"].map(mes_label)
    fig = go.Figure(go.Bar(x=dfp["Mês"], y=dfp["valor"], marker_color=LARANJA,
                           text=[brl(v) for v in dfp["valor"]], textposition="auto"))
    fig.update_layout(yaxis_tickprefix="R$ ", showlegend=False)
    st.plotly_chart(layout_grafico(fig, 300), key="graf_a_pagar")


def aba_despesas_fixas():
    st.caption("Contas que se repetem todo mês: DAS do MEI, internet, assinaturas... O app lança cada uma sozinho, "
               "como **a pagar**, até o mês que vem. É só marcar como paga em 📌 Contas a pagar. A soma delas vira "
               "os custos fixos do ponto de equilíbrio em 📈 Investimento.")
    fixas = db.listar_despesas_fixas()
    ativas = [f for f in fixas if f["ativo"]]
    linha_cards([
        ("Despesas fixas ativas", str(len(ativas)), AZUL, f"{len(fixas) - len(ativas)} desativada(s)"),
        ("Total por mês", brl(sum(f["valor"] for f in ativas)), VERMELHO, "custos fixos"),
    ])

    atual = date.today().strftime("%Y-%m")
    meses_opc = list(reversed(lista_meses(13)))
    m = atual
    for _ in range(12):
        m = db._mes_seguinte(m)
        meses_opc.append(m)
    with st.expander("➕ Cadastrar despesa fixa", expanded=not fixas):
        with st.form("form_fixa", clear_on_submit=True):
            f1, f2, f3 = st.columns([2, 1, 1])
            desc = f1.text_input("Descrição *", placeholder="Ex.: DAS MEI, Internet, Canva Pro")
            cat = f2.selectbox("Categoria", db.CATEGORIAS_SAIDA, index=db.CATEGORIAS_SAIDA.index("Impostos (MEI)"))
            valor = f3.number_input("Valor por mês (R$)", min_value=0.0, step=1.0)
            f4, f5, f6 = st.columns(3)
            dia = f4.number_input("Dia do vencimento", min_value=1, max_value=31, step=1, value=20)
            inicio = f5.selectbox("Primeiro vencimento em", meses_opc, index=meses_opc.index(atual),
                                  format_func=mes_label,
                                  help="Meses anteriores ao atual também são lançados (como a pagar).")
            forma = f6.selectbox("Forma de pagamento", db.FORMAS_PAGAMENTO,
                                 index=db.FORMAS_PAGAMENTO.index("Boleto"))
            if st.form_submit_button("Cadastrar", type="primary"):
                if not desc.strip() or valor <= 0:
                    st.error("Preencha a descrição e o valor.")
                else:
                    n = db.inserir_despesa_fixa(desc.strip(), cat, valor, dia, inicio, forma, USUARIO)
                    salvo(f"{desc.strip()} cadastrada · {n} mês(es) lançado(s)")
                    st.rerun()

    if not fixas:
        return
    df = pd.DataFrame([{
        "id": f["id"], "Descrição": f["descricao"], "Categoria": f["categoria"], "Valor": f["valor"],
        "Dia": int(f["dia_vencimento"] or 1), "Forma": f["forma_pagamento"] or "",
        "Desde": mes_label(f["inicio"][:7]), "Ativa": bool(f["ativo"]), "Excluir?": False,
    } for f in fixas])
    edit = st.data_editor(df, hide_index=True, use_container_width=True, key=f"fixas_editor_{ev()}",
                          disabled=["Desde"],
                          column_config={
                              "id": None,
                              "Categoria": st.column_config.SelectboxColumn(options=db.CATEGORIAS_SAIDA,
                                                                            required=True),
                              "Valor": st.column_config.NumberColumn(format=DINHEIRO, min_value=0),
                              "Dia": st.column_config.NumberColumn(min_value=1, max_value=31, step=1, format="%d"),
                              "Forma": st.column_config.SelectboxColumn(options=db.FORMAS_PAGAMENTO),
                          })
    st.caption("Mudar valor ou dia atualiza as contas ainda não pagas deste mês em diante. Desativar ou excluir "
               "apaga as que ainda não foram pagas; as pagas continuam no histórico.")
    if st.button("💾 Salvar despesas fixas", type="primary", key="fixas_salvar"):
        for _, r in edit.iterrows():
            fid = int(r["id"])
            if _bool(r["Excluir?"]):
                db.excluir_despesa_fixa(fid)
                continue
            db.atualizar_despesa_fixa(fid, {
                "descricao": _txt(r["Descrição"]) or "Despesa fixa", "categoria": _txt(r["Categoria"]) or "Outros",
                "valor": abs(_num(r["Valor"])), "dia_vencimento": int(_num(r["Dia"], 1) or 1),
                "forma_pagamento": _txt(r["Forma"]), "ativo": 1 if _bool(r["Ativa"]) else 0,
            })
        db.gerar_despesas_fixas()
        salvo("Despesas fixas salvas!")
        st.rerun()


# =====================================================================
# 📈 Investimento
# =====================================================================

def pagina_investimento():
    titulo("📈 Investimento & retorno")
    cfg = db.get_config()
    a = db.analise_investimento(cfg)

    if a["inicio"] is None:
        st.info("🌱 **Fase de montagem:** ainda não houve vendas, então tudo o que foi gasto até agora conta como "
                "investimento inicial. Quando o primeiro pedido for registrado, o app começa a medir faturamento, "
                "lucro e o caminho até o payback.")
    else:
        st.caption(f"Operação contada a partir de {fmt_data(a['inicio'].isoformat())}. Antes disso, todo gasto é "
                   "investimento inicial; depois, só a categoria Equipamentos.")
    if a["pago_de_volta"]:
        st.success("🎉 O investimento já se pagou: o lucro acumulado passou o total investido!")

    linha_cards([
        ("Total investido", brl(a["investido"]), AZUL,
         f"{brl(a['investido_pago'])} pago · {brl(a['investido_a_pagar'])} a pagar"),
        ("Faturamento acumulado", brl(a["faturamento_total"]), VERDE, f"{a['n_pedidos']} pedido(s)"),
        ("Lucro acumulado", brl(a["lucro_acumulado"]), VERDE if a["lucro_acumulado"] >= 0 else VERMELHO,
         "recebido − despesas do dia a dia"),
        ("Retorno do investimento", f"{a['retorno_pct']:.0f}%", ROXO, f"falta recuperar {brl(a['falta_recuperar'])}"),
    ])

    pe = a["ponto_equilibrio"] if a["custos_fixos"] > 0 else None
    if pe:
        pe_sub = (f"≈ {math.ceil(pe / a['ticket_medio'])} pedido(s) de {brl(a['ticket_medio'])}"
                  if a["ticket_medio"] else f"custos fixos de {brl(a['custos_fixos'])}/mês")
    else:
        pe_sub = "informe os custos fixos em ⚙️ Premissas"
    if a["pago_de_volta"]:
        pb_txt, pb_sub = "Concluído ✅", ""
    elif a["payback_meses"] is not None:
        meses_pb = math.ceil(a["payback_meses"])
        quando = db.somar_meses(date.today(), meses_pb)
        pb_txt, pb_sub = f"{meses_pb} meses", f"previsão: {MESES[quando.month - 1]}/{quando.year}"
    else:
        pb_txt, pb_sub = "—", "precisa de lucro mensal positivo"
    linha_cards([
        ("Ponto de equilíbrio", f"{brl(pe)}/mês" if pe else "—", ROSA, pe_sub),
        ("Margem de contribuição", f"{a['margem_contribuicao'] * 100:.0f}%", LARANJA, f"pela {a['mc_origem']}"),
        ("Lucro médio mensal", brl(a["lucro_medio"]), VERDE if a["lucro_medio"] >= 0 else VERMELHO,
         "últimos 3 meses de operação" if a["meses_operando"] else "sem vendas ainda"),
        ("Payback", pb_txt, AZUL, pb_sub),
    ])

    with st.expander("ℹ️ Como cada número é calculado"):
        st.markdown(f"""
- **Total investido:** tudo que foi gasto antes da primeira venda (montagem do estúdio: impressora, ferramentas,
  estoque inicial) + compras de **Equipamentos** depois disso. Conta o valor cheio da compra, inclusive parcelas
  que ainda vão vencer.
- **Faturamento:** soma dos pedidos vendidos (sem orçamentos e cancelados).
- **Lucro:** o que entrou de vendas − as despesas do dia a dia (filamento, energia, embalagem, MEI...), no mês em
  que cada uma vence. Investimentos não entram aqui.
- **Margem de contribuição:** quanto sobra de cada R$ 1 vendido depois do custo das peças e da taxa de venda
  ({a['mc_origem']}).
- **Ponto de equilíbrio:** custos fixos do mês ÷ margem de contribuição = quanto precisam vender por mês para não
  ter prejuízo. Custos fixos usados: **{brl(a['custos_fixos'])}/mês**
  ({a['custos_fixos_origem']}).
- **Payback:** (total investido − lucro acumulado) ÷ lucro médio dos últimos 3 meses = meses para o negócio
  devolver o que foi investido.
""")

    # ---------- Onde foi investido
    st.markdown("#### 💸 Onde foi investido")
    if not a["itens_investimento"]:
        st.caption("Nenhum investimento registrado ainda.")
    else:
        g1, g2 = st.columns([2, 3])
        with g1:
            cats = sorted(a["por_categoria"].items(), key=lambda x: x[1])
            fig = go.Figure(go.Bar(x=[v for _, v in cats], y=[c for c, _ in cats], orientation="h",
                                   marker_color=AZUL, text=[brl(v) for _, v in cats], textposition="auto"))
            fig.update_layout(xaxis_tickprefix="R$ ", showlegend=False)
            st.plotly_chart(layout_grafico(fig, 260), key="graf_inv_cat")
        with g2:
            st.dataframe(pd.DataFrame([{
                "Data": fmt_data(i["data"]), "Compra": i["descricao"], "Categoria": i["categoria"],
                "Valor": i["valor"], "Já pago": i["pago"],
                "Situação": "✅ Quitado" if i["pago"] >= i["valor"] - 0.005 else "⏳ Pagando",
            } for i in a["itens_investimento"]]), hide_index=True, use_container_width=True, height=260,
                column_config={"Valor": st.column_config.NumberColumn(format=DINHEIRO),
                               "Já pago": st.column_config.NumberColumn(format=DINHEIRO)})

    # ---------- Caminho ate o payback
    st.markdown("#### 🛣️ Caminho até o payback")
    meses = a["meses"]
    if not meses:
        st.caption("O gráfico aparece quando houver lançamentos.")
    else:
        rot = [mes_label(m["mes"]) for m in meses]
        fig = go.Figure()
        fig.add_bar(x=rot, y=[m["lucro"] for m in meses], name="Lucro do mês",
                    marker_color=[VERDE if m["lucro"] >= 0 else LARANJA for m in meses])
        fig.add_scatter(x=rot, y=[m["saldo"] for m in meses], name="Lucro acumulado − investimento",
                        mode="lines+markers", line=dict(color=AZUL, width=3))
        saldo = meses[-1]["saldo"]
        if a["lucro_medio"] > 0 and saldo < 0:
            proj_x, proj_y, ym = [rot[-1]], [saldo], meses[-1]["mes"]
            for _ in range(60):
                ym = db._mes_seguinte(ym)
                saldo += a["lucro_medio"]
                proj_x.append(mes_label(ym))
                proj_y.append(saldo)
                if saldo >= 0:
                    break
            fig.add_scatter(x=proj_x, y=proj_y, name="Projeção (lucro médio)", mode="lines",
                            line=dict(color=ROSA, width=2, dash="dash"))
        fig.add_hline(y=0, line_color=VERDE, line_dash="dot", annotation_text="payback",
                      annotation_position="top left")
        fig.update_layout(yaxis_tickprefix="R$ ")
        st.plotly_chart(layout_grafico(fig, 360), key="graf_payback")
        st.caption("A linha azul começa negativa (o que foi investido) e sobe a cada mês de lucro. "
                   "Quando cruzar o zero, o investimento se pagou.")

        with st.expander("📋 Mês a mês"):
            st.dataframe(pd.DataFrame([{
                "Mês": mes_label(m["mes"]), "Faturamento": m["faturamento"], "Recebido": m["recebido"],
                "Despesas do dia a dia": m["despesas"], "Lucro": m["lucro"], "Investimento": m["investimento"],
                "Saldo do investimento": m["saldo"],
            } for m in meses]), hide_index=True, use_container_width=True,
                column_config={c: st.column_config.NumberColumn(format=DINHEIRO)
                               for c in ["Faturamento", "Recebido", "Despesas do dia a dia", "Lucro",
                                         "Investimento", "Saldo do investimento"]})

    # ---------- Simulador
    st.markdown("#### 🔮 Simulador: e se vendermos…")
    s1, s2, s3 = st.columns(3)
    fat_sim = s1.number_input("Faturamento por mês (R$)", min_value=0.0, step=100.0,
                              value=float(round(max(a["faturamento_medio"], pe or 0, 1000.0), -2)), key="sim_fat")
    mc_sim = s2.number_input("Margem de contribuição (%)", min_value=0.0, max_value=100.0, step=5.0,
                             value=float(round(a["margem_contribuicao"] * 100)), key="sim_mc")
    fixos_sim = s3.number_input("Custos fixos por mês (R$)", min_value=0.0, step=10.0,
                                value=float(round(a["custos_fixos"], 2)), key="sim_fixos")
    lucro_sim = fat_sim * mc_sim / 100 - fixos_sim
    falta = a["falta_recuperar"]
    if lucro_sim > 0 and falta > 0:
        m_sim = math.ceil(falta / lucro_sim)
        quando = db.somar_meses(date.today(), m_sim)
        pb_sim, pb_sim_sub = f"{m_sim} meses", f"por volta de {MESES[quando.month - 1]}/{quando.year}"
    elif falta <= 0:
        pb_sim, pb_sim_sub = "já pago ✅", ""
    else:
        pb_sim, pb_sim_sub = "não se paga", "o lucro do mês fica zero ou negativo"
    pe_sim = fixos_sim / (mc_sim / 100) if mc_sim > 0 else None
    linha_cards([
        ("Lucro por mês", brl(lucro_sim), VERDE if lucro_sim >= 0 else VERMELHO, "faturamento × margem − fixos"),
        ("Ponto de equilíbrio", brl(pe_sim) + "/mês" if pe_sim else "—", ROSA, "vender pelo menos isso"),
        ("Payback", pb_sim, AZUL, pb_sim_sub),
    ])

    # ---------- Premissas
    with st.expander("⚙️ Premissas da análise"):
        with st.form("form_premissas"):
            p1, p2 = st.columns(2)
            fixos_cfg = p1.number_input(
                "Custos fixos mensais (R$)", min_value=0.0, step=10.0, value=float(cfg["custos_fixos_mensais"]),
                help=f"O que vocês pagam todo mês mesmo sem vender: DAS do MEI, internet, assinaturas, parte da luz... "
                     f"Deixe 0 para usar a média dos lançamentos (hoje {brl(a['custos_fixos_auto'])}/mês).")
            with p2:
                manual = st.checkbox("Definir manualmente a data de início das vendas",
                                     value=(cfg["inicio_vendas"] or 0) > 0)
                inicio_cfg = st.date_input("Início das vendas", format="DD/MM/YYYY",
                                           value=a["inicio"] or date.today(),
                                           help="Gastos antes desta data contam como investimento inicial. "
                                                "Sem marcar acima, o app usa a data da primeira venda.")
            if st.form_submit_button("💾 Salvar premissas", type="primary"):
                db.set_config({"custos_fixos_mensais": fixos_cfg,
                               "inicio_vendas": inicio_cfg.toordinal() if manual else 0})
                salvo("Premissas salvas!")
                st.rerun()


# =====================================================================
# ⚙️ Configuracoes
# =====================================================================

def exportar_excel():
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for nome, linhas in db.exportar_tabelas().items():
            pd.DataFrame(linhas).to_excel(w, sheet_name=nome[:31], index=False)
    return buf.getvalue()


def pagina_config():
    titulo("⚙️ Configurações")
    cfg = db.get_config()

    st.markdown("#### 💡 Custos usados na precificação")
    with st.form("form_cfg"):
        c1, c2, c3 = st.columns(3)
        kwh = c1.number_input("Preço do kWh (R$)", min_value=0.0, step=0.05, value=float(cfg["custo_kwh"]),
                              help="Na conta de luz: valor total ÷ kWh consumidos.")
        hora = c2.number_input("Valor da hora de trabalho (R$)", min_value=0.0, step=1.0,
                               value=float(cfg["hora_trabalho"]))
        margem = c3.number_input("Margem de lucro padrão (%)", min_value=0.0, step=10.0,
                                 value=float(cfg["margem_padrao"]))
        c4, c5 = st.columns(2)
        falha = c4.number_input("Material extra para falhas/suportes (%)", min_value=0.0, step=1.0,
                                value=float(cfg["taxa_falha"]))
        taxa = c5.number_input("Taxa de venda padrão (%)", min_value=0.0, max_value=90.0, step=1.0,
                               value=float(cfg["taxa_venda"]),
                               help="Maquininha ou marketplace. Use 0 se vendem mais por Pix.")
        st.markdown("**🧵 Preço médio do filamento** (usado no custo de todas as peças)")
        c6, c7 = st.columns(2)
        kg_s = c6.number_input("Simples (R$ por kg)", min_value=0.0, step=5.0,
                               value=float(cfg["preco_kg_simples"]),
                               help="PLA e PETG comuns. Use 0 para o app calcular a média dos filamentos cadastrados.")
        kg_e = c7.number_input("Especial (R$ por kg)", min_value=0.0, step=5.0,
                               value=float(cfg["preco_kg_especial"]),
                               help="Silk, velvet, glitter, TPU... Use 0 para a média automática dos especiais.")
        _med = {t: [f["preco_rolo"] / f["peso_rolo_g"] * 1000 for f in db.listar("filamentos", True)
                    if (f.get("tipo") or "Simples") == t and (f["preco_rolo"] or 0) > 0
                    and (f["peso_rolo_g"] or 0) > 0]
                for t in db.TIPOS_FILAMENTO}
        st.caption("Para comparar, a média real dos rolos cadastrados hoje: "
                   + " · ".join(f"{t} {brl(sum(v) / len(v))}/kg ({len(v)} filamento(s))" if v else f"{t}: nenhum"
                                for t, v in _med.items()))
        if st.form_submit_button("💾 Salvar custos", type="primary"):
            db.set_config({"custo_kwh": kwh, "hora_trabalho": hora, "margem_padrao": margem,
                           "taxa_falha": falha, "taxa_venda": taxa,
                           "preco_kg_simples": kg_s, "preco_kg_especial": kg_e})
            salvo("Custos atualizados!")
            st.rerun()

    st.markdown("#### 🖨️ Impressoras")
    with st.expander("➕ Cadastrar impressora", expanded=not db.listar("impressoras")):
        with st.form("form_imp", clear_on_submit=True):
            i1, i2 = st.columns(2)
            nome = i1.text_input("Nome *", placeholder="Ex.: Bambu A1, Ender 3 V3")
            pot = i2.number_input("Consumo médio (W)", min_value=0.0, step=10.0, value=150.0,
                                  help="Uma impressora FDM comum gasta ~100–200 W em média imprimindo PLA.")
            i3, i4 = st.columns(2)
            valor = i3.number_input("Quanto pagaram (R$)", min_value=0.0, step=100.0)
            vida = i4.number_input("Vida útil estimada (horas)", min_value=1.0, step=500.0, value=5000.0,
                                   help="Usado para dividir o valor da máquina entre as peças (desgaste).")
            st.markdown("**Pagamento da impressora**")
            i5, i6 = st.columns(2)
            data_compra = i5.date_input("Data da compra", value=date.today(), format="DD/MM/YYYY", key="imp_data")
            with i6:
                st.write("")
                lancar = st.checkbox("Lançar a compra no Financeiro", value=True, key="imp_lancar",
                                     help="Desmarque se já registrou em Financeiro → Compras parceladas.")
            n_parc, venc, forma = campos_pagamento("imp")
            if st.form_submit_button("Cadastrar", type="primary"):
                if not nome.strip():
                    st.error("Informe o nome.")
                else:
                    db.inserir("impressoras", {"nome": nome.strip(), "potencia_w": pot, "valor_compra": valor,
                                               "vida_util_horas": vida, "ativa": 1})
                    msg = "Impressora cadastrada!"
                    if lancar and valor > 0:
                        db.registrar_despesa(f"Impressora {nome.strip()}", "Equipamentos", valor, n_parc,
                                             venc.isoformat(), data_compra.isoformat(), forma, usuario=USUARIO)
                        msg = f"Impressora cadastrada · compra lançada: {texto_parcelas(valor, n_parc)}"
                    salvo(msg)
                    st.rerun()
    imps = db.listar("impressoras")
    if imps:
        df = pd.DataFrame([{
            "id": i["id"], "Impressora": i["nome"], "Consumo (W)": i["potencia_w"] or 0.0,
            "Valor pago": i["valor_compra"] or 0.0, "Vida útil (h)": i["vida_util_horas"] or 5000.0,
            "Desgaste por hora": (i["valor_compra"] or 0) / (i["vida_util_horas"] or 5000),
            "Ativa": bool(i["ativa"]), "Excluir?": False,
        } for i in imps])
        edit = st.data_editor(df, hide_index=True, use_container_width=True, key=f"imp_editor_{ev()}",
                              disabled=["Desgaste por hora"],
                              column_config={"id": None,
                                             "Valor pago": st.column_config.NumberColumn(format=DINHEIRO),
                                             "Desgaste por hora": st.column_config.NumberColumn(format=DINHEIRO)})
        if st.button("💾 Salvar impressoras", type="primary", key="imp_salvar"):
            aplicar_edicoes("impressoras", edit, lambda r: {
                "nome": _txt(r["Impressora"]) or "Impressora", "potencia_w": _num(r["Consumo (W)"]),
                "valor_compra": _num(r["Valor pago"]), "vida_util_horas": _num(r["Vida útil (h)"], 5000) or 5000,
                "ativa": 1 if _bool(r["Ativa"]) else 0})
            salvo("Impressoras salvas!")
            st.rerun()

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### 📥 Exportar tudo para Excel")
        st.caption("Uma planilha com todas as tabelas — bom como backup ou para o contador.")
        st.download_button("Baixar planilha", data=exportar_excel(),
                           file_name=f"borboleta_{date.today().isoformat()}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    with c2:
        st.markdown("#### ☁️ Nuvem")
        if not is_cloud():
            st.caption("Rodando no computador — os dados ficam em `data/borboleta.db`.")
        else:
            status = get_last_sync_status()
            if status.get("ok"):
                st.success(f"Última sincronização: {status.get('msg')}")
            elif status.get("ok") is False:
                st.error(f"Sync falhou: {status.get('msg')}")
            if st.button("🔍 Diagnosticar conexão", key="diag"):
                for ok, texto in diagnostico():
                    st.markdown(f"{'✅' if ok else '❌'} {texto}")
            if st.button("🔄 Recarregar da nuvem e importar cargas", key="reimportar",
                         help="Puxa os dados da nuvem de novo e aplica as cargas que estiverem esperando."):
                pull_database()
                db.init_db()
                msgs = importar_pendentes(db.aplicar_importacao)
                st.session_state["importacao_msgs"] = msgs or ["Nenhuma carga nova foi importada."]
                st.rerun()
            if st.button("Forçar salvar na nuvem agora"):
                salvo("Dados enviados para a nuvem!")

    st.markdown("#### 🔒 Últimos acessos")
    acessos = db.get_acessos(10)
    if acessos:
        st.dataframe(pd.DataFrame([{"Quem": a["usuario"], "Quando": a["quando"]} for a in acessos]),
                     hide_index=True)


# =====================================================================
# Roteamento
# =====================================================================

if "falha_nuvem" in st.session_state:
    if is_cloud() and (tem_pendencia() or get_last_sync_status().get("ok") is False):
        st.error(st.session_state["falha_nuvem"])
    else:
        st.session_state.pop("falha_nuvem")  # ja foi resolvido

for _msg in st.session_state.pop("importacao_msgs", None) or []:
    (st.error if _msg.startswith("Erro") else st.success)(f"📥 {_msg}")

{
    PG_INICIO: pagina_inicio,
    PG_PLANEJAMENTO: pagina_planejamento,
    PG_PEDIDOS: pagina_pedidos,
    PG_CLIENTES: pagina_clientes,
    PG_PRODUTOS: pagina_produtos,
    PG_ESTOQUE: pagina_estoque,
    PG_FINANCEIRO: pagina_financeiro,
    PG_INVEST: pagina_investimento,
    PG_CONFIG: pagina_config,
}[st.session_state.pagina]()
