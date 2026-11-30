import hashlib, html, json, os, random, time
import requests

API = "https://open-api.affiliate.shopee.com.br/graphql"
APP_ID = os.environ["SHOPEE_APP_ID"]
SECRET = os.environ["SHOPEE_SECRET"]
TG_TOKEN = os.environ["TG_TOKEN"]
TG_CHAT = os.environ["TG_CHAT_ID"]

PALAVRAS = ["lençol casal", "achadinhos", "organizador casa", "kit maquiagem"]

# Filtros de qualidade (pode mudar os números)
COMISSAO_MIN = 0.08
DESCONTO_MIN = 15
NOTA_MIN = 4.5
VENDAS_MIN = 50

TITULOS = [
    "🚨 ACHADINHO IMPERDÍVEL!",
    "🔥 OFERTA RELÂMPAGO!",
    "😍 CORRE QUE TÁ BARATO!",
    "💥 PROMOÇÃO DO DIA!",
    "🛍️ ACHADO DA SHOPEE!",
]
CHAMADAS = [
    "👉 Garanta o seu antes que acabe:",
    "👉 Toque aqui e aproveite:",
    "👉 Corre pra pegar o seu:",
    "👉 Veja a oferta completa:",
]


def shopee(query, variables):
    payload = json.dumps({"query": query, "variables": variables},
                         separators=(",", ":"))
    ts = str(int(time.time()))
    sig = hashlib.sha256(
        f"{APP_ID}{ts}{payload}{SECRET}".encode()).hexdigest()
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"SHA256 Credential={APP_ID}, Timestamp={ts}, Signature={sig}",
    }
    r = requests.post(API, data=payload, headers=headers, timeout=30)
    r.raise_for_status()
    data = r.json()
    if data.get("errors"):
        raise RuntimeError(data["errors"])
    return data["data"]


def buscar(palavra):
    q = """query($kw:String,$n:Int){
      productOfferV2(keyword:$kw, sortType:5, page:1, limit:$n){
        nodes{ productName priceMin priceDiscountRate ratingStar
               sales imageUrl offerLink commissionRate }
      }}"""
    return shopee(q, {"kw": palavra, "n": 20})["productOfferV2"]["nodes"]


def num(o, campo, padrao=0.0):
    try:
        return float(o.get(campo) or padrao)
    except (TypeError, ValueError):
        return padrao


def melhores():
    todos = []
    for kw in PALAVRAS:
        try:
            todos += buscar(kw)
        except Exception as e:
            print("erro na busca", kw, e)
    if not todos:
        raise RuntimeError("Nenhuma oferta encontrada")
    boas = [o for o in todos
            if num(o, "commissionRate") >= COMISSAO_MIN
            and num(o, "priceDiscountRate") >= DESCONTO_MIN
            and num(o, "ratingStar", 5.0) >= NOTA_MIN
            and num(o, "sales") >= VENDAS_MIN]
    base = boas or todos
    base.sort(key=lambda o: num(o, "commissionRate"), reverse=True)
    return base[:8]


def montar(o):
    nome = html.escape(o["productName"][:80])
    preco = f"R$ {num(o, 'priceMin'):.2f}".replace(".", ",")
    desc = num(o, "priceDiscountRate")
    nota = num(o, "ratingStar")
    vendas = int(num(o, "sales"))

    linhas = [f"<b>{random.choice(TITULOS)}</b>", "", f"🛒 {nome}", ""]
    if desc:
        linhas.append(f"💥 <b>{desc:.0f}% OFF</b>")
    linhas.append(f"💰 Por apenas <b>{preco}</b>")
    if nota:
        linhas.append(f"⭐ Nota {nota:.1f} de 5")
    if vendas >= 100:
        linhas.append(f"🔥 +{vendas} pessoas já compraram")
    linhas += [
        "",
        random.choice(CHAMADAS),
        o["offerLink"],
        "",
        "⏰ Preço e estoque podem mudar a qualquer momento!",
    ]
    return "\n".join(linhas)


def enviar(texto, foto):
    base = f"https://api.telegram.org/bot{TG_TOKEN}"
    if foto:
        r = requests.post(f"{base}/sendPhoto", data={
            "chat_id": TG_CHAT, "photo": foto, "caption": texto,
            "parse_mode": "HTML"})
    else:
        r = requests.post(f"{base}/sendMessage", data={
            "chat_id": TG_CHAT, "text": texto, "parse_mode": "HTML"})
    r.raise_for_status()


oferta = random.choice(melhores())
enviar(montar(oferta), oferta.get("imageUrl"))
