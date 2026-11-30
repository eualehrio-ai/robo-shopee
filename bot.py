import hashlib, json, os, random, time
import requests

API = "https://open-api.affiliate.shopee.com.br/graphql"
APP_ID = os.environ["SHOPEE_APP_ID"]
SECRET = os.environ["SHOPEE_SECRET"]
TG_TOKEN = os.environ["TG_TOKEN"]
TG_CHAT = os.environ["TG_CHAT_ID"]
PALAVRAS = ["lençol casal", "achadinhos", "organizador casa", "kit maquiagem"]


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
      productOfferV2(keyword:$kw, sortType:2, page:1, limit:$n){
        nodes{ productName priceMin priceDiscountRate ratingStar
               sales imageUrl offerLink }
      }}"""
    return shopee(q, {"kw": palavra, "n": 10})["productOfferV2"]["nodes"]


def montar(o):
    preco = f"R$ {float(o['priceMin']):.2f}".replace(".", ",")
    linhas = [f"🔥 {o['productName'][:90]}", ""]
    if o.get("priceDiscountRate"):
        linhas.append(f"💥 {o['priceDiscountRate']}% OFF")
    linhas.append(f"💰 A partir de {preco}")
    if o.get("ratingStar"):
        linhas.append(f"⭐ {float(o['ratingStar']):.1f}")
    linhas += ["", f"🛒 Compre aqui: {o['offerLink']}"]
    return "\n".join(linhas)


def enviar(texto, foto):
    base = f"https://api.telegram.org/bot{TG_TOKEN}"
    if foto:
        r = requests.post(f"{base}/sendPhoto", data={
            "chat_id": TG_CHAT, "photo": foto, "caption": texto})
    else:
        r = requests.post(f"{base}/sendMessage", data={
            "chat_id": TG_CHAT, "text": texto})
    r.raise_for_status()


ofertas = buscar(random.choice(PALAVRAS))
oferta = random.choice(ofertas)
enviar(montar(oferta), oferta.get("imageUrl"))
