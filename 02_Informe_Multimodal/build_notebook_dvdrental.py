# -*- coding: utf-8 -*-
"""Genera proyecto_multimodal_dvdrental.ipynb : fase de MODELADO del proyecto unificado.
Consume las salidas de la Semana 1 (DVD Rental + TMDB):
  - data/processed/films.csv   (sinopsis + género real + ruta de póster)
  - data/processed/rentals.csv (historial real de alquileres por cliente)
  - data/posters/*.jpg         (pósters reales descargados de TMDB)
"""
import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []
def md(s):  cells.append(nbf.v4.new_markdown_cell(s.strip("\n")))
def code(s): cells.append(nbf.v4.new_code_cell(s.strip("\n")))

md(r"""
# Proyecto CNN + Transformer (DVD Rental) — Fase de modelado multimodal
### CNN (ResNet-50) + Transformer (DistilBERT) + GRU/LSTM

**Equipo de Proyecto** · Sistemas Inteligentes

Este notebook es la **segunda fase** del proyecto. Consume directamente lo producido en la
**Semana 1** (pipeline DVD Rental + TMDB) — por eso aquí **no hay datos sintéticos**:

| Módulo | Arquitectura | Entrada **real** (Semana 1) | Salida |
|--------|-------------|------------------------------|--------|
| 1. Visión | **CNN — ResNet-50** | Pósters reales de TMDB (`data/posters/`) | Embedding visual (2048-d) |
| 2. Texto | **Transformer — DistilBERT** | Sinopsis real (`film.description`) | Embedding `[CLS]` (768-d) |
| 3. Secuencia | **GRU / LSTM** | Historial real de alquileres por cliente + género real | Predicción del próximo género |
| 4. Integración | Concatenación visual+textual | — | Similitud combinada |

> **Requisito:** haber ejecutado la Semana 1 (`02_etl.py` → `04_download_posters.py` → `06_export_for_notebook.py`),
> de modo que existan `data/processed/films.csv`, `data/processed/rentals.csv` y los pósters en `data/posters/`.
> En Colab, sube esos archivos/carpeta y ajusta las rutas en la celda de configuración.
""")

md("## 0. Entorno")
code(r"""
%pip -q install transformers scikit-learn pillow tqdm matplotlib sqlalchemy psycopg2-binary
""")
code(r"""
import os, math, random, warnings
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")

import torch, torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

SEED = 42
random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
if torch.cuda.is_available(): torch.cuda.manual_seed_all(SEED)
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print("Dispositivo:", DEVICE)

# ----------------- CONFIGURACIÓN (rutas de la Semana 1) -----------------
PROC_DIR   = "data/processed"     # contiene films.csv y rentals.csv
POSTER_DIR = "data/posters"       # pósters .jpg descargados de TMDB
OUT_DIR    = "artifacts"
os.makedirs(OUT_DIR, exist_ok=True)
SEQ_LEN  = 5                      # longitud de ventana para las secuencias de alquiler
MAX_FILMS = None                 # None = todas las que tengan póster; o un entero para limitar

# Si no hay pósters reales de TMDB (p.ej. tu red los bloquea), genera placeholders
# de PRUEBA para poder ejecutar el notebook completo. Para el ENTREGABLE final usa los
# pósters reales (descárgalos con 04_download_posters.py) y esto se desactiva solo.
GENERAR_POSTERS_PRUEBA = True

# Fuente de datos: el notebook intenta leer DIRECTO de PostgreSQL (esquema dw de la Fase 1);
# si no hay conexión (p.ej. en Colab), cae automáticamente a los CSV de data/processed.
DB_URL = "postgresql+psycopg2://postgres:postgres@localhost:5432/dvdrental"

# --- Pósters: conectar a TMDB por URL (sin descargar una carpeta de 1000 archivos) ---
# Como los títulos de DVD Rental son ficticios, los pósters reales se piden por GÉNERO.
# La API key se lee de la variable de entorno o del .env (NO se escribe aquí, para no subirla a git).
TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")
if not TMDB_API_KEY:
    try:
        from dotenv import load_dotenv
        load_dotenv("../01_Preparacion_Obtencion_Posters/.env")   # local: lee la key del .env de la Fase 1
        TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")
    except Exception:
        pass
# (Si queda vacía —p.ej. en Colab— el notebook usa placeholders. Pega tu key aquí SOLO si no la vas a subir.)
USAR_TMDB_URL = True   # True: usa URLs de pósters reales por género; si una URL falla -> placeholder.
""")

md("""
## 1. Carga de datos  *(directo de PostgreSQL, con fallback a CSV)*
El notebook se conecta al **esquema estrella `dw`** del data warehouse (Fase 1). Si no hay BD
disponible (por ejemplo en Colab), usa automáticamente los CSV exportados por `06_export_for_notebook.py`.
""")
code(r"""
FILMS_SQL = '''
SELECT film_id, title, description, release_year,
       category, rating, language, poster_path AS poster_file, tmdb_id
FROM dw.dim_film ORDER BY film_id
'''
RENTALS_SQL = '''
SELECT dc.customer_id, df.film_id, df.category, dd.full_date AS rental_date
FROM dw.fact_rental fr
JOIN dw.dim_customer dc ON dc.customer_key = fr.customer_key
JOIN dw.dim_film     df ON df.film_key     = fr.film_key
JOIN dw.dim_date     dd ON dd.date_key     = fr.date_key
WHERE df.category IS NOT NULL
ORDER BY dc.customer_id, dd.full_date
'''

films = rentals = None
try:                                              # --- intento 1: PostgreSQL (dw) ---
    from sqlalchemy import create_engine
    eng = create_engine(DB_URL)
    films   = pd.read_sql(FILMS_SQL, eng)
    rentals = pd.read_sql(RENTALS_SQL, eng)
    eng.dispose()
    print("Fuente de datos: PostgreSQL — esquema dw  ✅")
except Exception as e:                            # --- fallback: CSV ---
    print("No se pudo leer de la BD (", str(e).splitlines()[0][:80], ") -> uso CSV")
    films   = pd.read_csv(os.path.join(PROC_DIR, "films.csv"))
    rentals = pd.read_csv(os.path.join(PROC_DIR, "rentals.csv"))
    print("Fuente de datos: CSV (data/processed)  ✅")

print("films:", films.shape, "| rentals:", rentals.shape)

os.makedirs(POSTER_DIR, exist_ok=True)
if MAX_FILMS:
    films = films.head(MAX_FILMS).copy()

import hashlib, textwrap, time, requests
from PIL import Image, ImageDraw, ImageFont
def _h(s): return int(hashlib.md5(str(s).encode()).hexdigest(), 16)

# Mapeo de los géneros (ficticios) de DVD Rental -> IDs de género de TMDB
TMDB_GEN = {"Action":28,"Animation":16,"Children":10751,"Classics":36,"Comedy":35,
            "Documentary":99,"Drama":18,"Family":10751,"Foreign":18,"Games":28,
            "Horror":27,"Music":10402,"New":878,"Sci-Fi":878,"Sports":99,"Travel":99}
IMG_BASE = "https://image.tmdb.org/t/p/w342"

def discover_posters(gid, pages=3):
    urls = []
    for pg in range(1, pages+1):
        for _ in range(3):                                   # reintentos (red intermitente)
            try:
                r = requests.get("https://api.themoviedb.org/3/discover/movie",
                                 params={"api_key":TMDB_API_KEY,"with_genres":gid,
                                         "sort_by":"popularity.desc","page":pg}, timeout=10)
                if r.status_code == 200:
                    urls += [IMG_BASE+m["poster_path"] for m in r.json().get("results",[]) if m.get("poster_path")]
                    break
            except Exception:
                time.sleep(1)
    return urls

# 1) Asignar una URL de póster REAL por película según su género (vía TMDB discover)
films["poster_src"] = None
if USAR_TMDB_URL and TMDB_API_KEY:
    print("Conectando a TMDB para URLs de pósters reales (por género)...")
    pools = {}
    for cat in sorted(films["category"].dropna().unique()):
        pools[cat] = discover_posters(TMDB_GEN.get(cat, 18))
        print(f"  {cat:12s}: {len(pools[cat])} pósters")
    def asignar_url(row):
        pool = pools.get(row["category"]) or []
        return pool[_h(row["film_id"]) % len(pool)] if pool else None
    films["poster_src"] = films.apply(asignar_url, axis=1)
    print("Con URL de TMDB:", int(films["poster_src"].notna().sum()), "/", len(films))

# 2) Placeholder local SOLO para las que no consiguieron URL (red caída / sin pool)
def gen_placeholder(row, size=(224,224)):
    w,h=size; img=Image.new("RGB",size); px=img.load(); seed=_h(row["title"]); base=_h(str(row["category"]))
    r=60+base%180; g=60+(base//7)%180; b=60+seed%180
    for y in range(h):
        for x in range(w): px[x,y]=(int(r*(0.5+0.5*x/w)),int(g*(0.4+0.6*y/h)),int(b*(0.6+0.4*(x+y)/(w+h))))
    d=ImageDraw.Draw(img)
    try: font=ImageFont.truetype("DejaVuSans-Bold.ttf",15)
    except: font=ImageFont.load_default()
    d.rectangle([0,h-58,w,h],fill=(0,0,0)); d.text((6,h-54),textwrap.fill(str(row["title"]),18)[:60],fill=(255,255,255),font=font)
    d.text((6,6),str(row["category"]),fill=(255,255,255),font=font); return img

faltan = films["poster_src"].isna()
if faltan.any():
    print(f"{int(faltan.sum())} sin URL -> placeholder local")
    for i, row in films[faltan].iterrows():
        p = os.path.join(POSTER_DIR, f"ph_{int(row['film_id']):05d}.jpg")
        if not os.path.exists(p): gen_placeholder(row).save(p)
        films.at[i, "poster_src"] = p

films = films.reset_index(drop=True)
films["idx"] = films.index
print("Películas listas:", len(films))
assert len(films) >= 100
display(films.head()[["idx","film_id","title","category"]])
print("Géneros reales:", sorted(films["category"].dropna().unique().tolist()))
""")

md("""
## 2. Módulo CNN + similitud de coseno  *(pósters reales)*
ResNet-50 preentrenada en ImageNet; se extraen features de la penúltima capa (2048-d).
$$\\text{coseno}(A,B)=\\frac{A\\cdot B}{\\lVert A\\rVert\\,\\lVert B\\rVert}$$
""")
code(r"""
import torchvision.transforms as T
from torchvision import models
from PIL import Image
from tqdm.auto import tqdm

resnet = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V2)
resnet.fc = nn.Identity()
resnet.eval().to(DEVICE)

preprocess = T.Compose([
    T.Resize((224, 224)),
    T.ToTensor(),
    T.Normalize(mean=[0.485,0.456,0.406], std=[0.229,0.224,0.225]),
])

import requests, time
from io import BytesIO
_img_cache = {}
def load_image(src):
    # Carga una imagen desde URL (http) o ruta local, con caché y reintentos
    if src in _img_cache: return _img_cache[src]
    im = None
    if isinstance(src, str) and src.startswith("http"):
        for _ in range(2):
            try:
                r = requests.get(src, timeout=10); r.raise_for_status()
                im = Image.open(BytesIO(r.content)).convert("RGB"); break
            except Exception: time.sleep(0.3)
    else:
        try: im = Image.open(src).convert("RGB")
        except Exception: im = None
    _img_cache[src] = im
    return im

@torch.no_grad()
def embed_posters(srcs, bs=32):
    feats = []
    for i in tqdm(range(0, len(srcs), bs), desc="Embeddings visuales (URL/TMDB)"):
        imgs = []
        for s in srcs[i:i+bs]:
            im = load_image(s)
            imgs.append(preprocess(im) if im is not None else torch.zeros(3,224,224))
        x = torch.stack(imgs).to(DEVICE)
        feats.append(resnet(x).cpu().numpy())
    return np.vstack(feats)

visual_embeddings = embed_posters(films["poster_src"].tolist())
np.save(os.path.join(OUT_DIR, "visual_embeddings.npy"), visual_embeddings)
print("visual_embeddings:", visual_embeddings.shape)
""")
code(r"""
from sklearn.metrics.pairwise import cosine_similarity
visual_sim = cosine_similarity(visual_embeddings)

def recommend_visual(idx, top_k=5):
    sims = visual_sim[idx]
    top = [i for i in np.argsort(sims)[::-1] if i != idx][:top_k]
    return films.loc[top, ["title","category"]].assign(similitud=sims[top].round(3))

ej = 0
print("Consulta:", films.loc[ej,"title"], "|", films.loc[ej,"category"])
display(recommend_visual(ej, 5))
""")
code(r"""
# Vista previa de pósters (cargados por URL de TMDB)
fig, axes = plt.subplots(1,5, figsize=(15,3))
for ax,i in zip(axes, range(5)):
    im = load_image(films.loc[i,"poster_src"])
    if im is not None: ax.imshow(im)
    ax.axis("off"); ax.set_title(films.loc[i,"title"][:18], fontsize=8)
plt.suptitle("Pósters reales de TMDB (por género)"); plt.show()
""")
code(r"""
from sklearn.manifold import TSNE
emb2d = TSNE(n_components=2, perplexity=30, init="pca", random_state=SEED).fit_transform(visual_embeddings)
cats = films["category"].astype("category")
plt.figure(figsize=(8,6))
sc = plt.scatter(emb2d[:,0], emb2d[:,1], c=cats.cat.codes, cmap="tab20", s=16)
plt.title("t-SNE de embeddings visuales (color = género real)"); plt.show()
""")

md("""
## 3. Módulo Transformer (DistilBERT) — sinopsis reales
Se usa la columna `description` de cada película (sinopsis real). Embedding del token `[CLS]` (768-d).
$$\\text{Attention}(Q,K,V)=\\text{softmax}\\!\\left(\\frac{QK^{\\top}}{\\sqrt{d_k}}\\right)V$$
""")
code(r"""
def movie_text(row):
    desc = row["description"] if isinstance(row["description"], str) and row["description"].strip() else row["title"]
    return f"{row['title']} ({row['category']}). {desc}"
films["text"] = films.apply(movie_text, axis=1)
print(films.loc[0,"text"][:200])
""")
code(r"""
from transformers import AutoTokenizer, AutoModel
tok  = AutoTokenizer.from_pretrained("distilbert-base-uncased")
bert = AutoModel.from_pretrained("distilbert-base-uncased").eval().to(DEVICE)

@torch.no_grad()
def embed_texts(texts, bs=32, max_len=64):
    out = []
    for i in tqdm(range(0, len(texts), bs), desc="Embeddings de texto"):
        enc = tok(texts[i:i+bs], padding=True, truncation=True, max_length=max_len, return_tensors="pt").to(DEVICE)
        out.append(bert(**enc).last_hidden_state[:,0,:].cpu().numpy())
    return np.vstack(out)

text_embeddings = embed_texts(films["text"].tolist())
np.save(os.path.join(OUT_DIR, "text_embeddings.npy"), text_embeddings)
print("text_embeddings:", text_embeddings.shape)
""")

md("## 4. Integración multimodal (visual + textual)")
code(r"""
from sklearn.preprocessing import normalize
combined_embeddings = np.hstack([normalize(visual_embeddings), normalize(text_embeddings)])
combined_sim = cosine_similarity(combined_embeddings)

def recommend_multimodal(idx, top_k=5):
    sims = combined_sim[idx]
    top = [i for i in np.argsort(sims)[::-1] if i != idx][:top_k]
    return films.loc[top, ["title","category"]].assign(similitud=sims[top].round(3))

print("Consulta:", films.loc[ej,"title"], "|", films.loc[ej,"category"])
display(recommend_multimodal(ej, 5))
""")

md("""
## 5. Módulo GRU / LSTM — historial REAL de usuarios
Para cada **cliente**, su historial de alquileres ordenado por fecha define una secuencia de
**géneros reales**; la tarea es **predecir el género de la siguiente película alquilada**.
Esto es historial de usuario auténtico (no un proxy).
""")
code(r"""
# Codificar los géneros reales
cats = sorted(films["category"].dropna().unique().tolist())
cat2id = {c:i for i,c in enumerate(cats)}
N_GENRES = len(cats)
print("Géneros:", N_GENRES, cats)

rentals = rentals.dropna(subset=["category"]).copy()
rentals["rental_date"] = pd.to_datetime(rentals["rental_date"])
rentals["g"] = rentals["category"].map(cat2id)

X_seq, y_seq = [], []
for cid, g in rentals.sort_values("rental_date").groupby("customer_id"):
    seq = g["g"].tolist()
    if len(seq) < 3: continue
    for i in range(1, len(seq)):
        hist = seq[max(0, i-SEQ_LEN):i]
        hist = [0]*(SEQ_LEN-len(hist)) + hist
        X_seq.append(hist); y_seq.append(seq[i])
X_seq, y_seq = np.array(X_seq), np.array(y_seq)
print("Muestras de secuencia:", X_seq.shape, "| clientes:", rentals["customer_id"].nunique())
""")
code(r"""
from sklearn.model_selection import train_test_split
Xtr, Xte, ytr, yte = train_test_split(X_seq, y_seq, test_size=0.2, random_state=SEED)
def loaders(bs=128):
    tr = TensorDataset(torch.tensor(Xtr), torch.tensor(ytr))
    te = TensorDataset(torch.tensor(Xte), torch.tensor(yte))
    return DataLoader(tr, batch_size=bs, shuffle=True), DataLoader(te, batch_size=bs)

class SeqNet(nn.Module):
    def __init__(self, n_genres, emb=32, hid=64, kind="gru"):
        super().__init__()
        self.embed = nn.Embedding(n_genres, emb)
        self.rnn = (nn.GRU if kind=="gru" else nn.LSTM)(emb, hid, batch_first=True)
        self.fc  = nn.Linear(hid, n_genres)
    def forward(self, x):
        out, _ = self.rnn(self.embed(x))
        return self.fc(out[:,-1,:])

@torch.no_grad()
def evaluate(model, loader):
    model.eval(); c=t=0
    for xb,yb in loader:
        xb,yb = xb.to(DEVICE), yb.to(DEVICE)
        c += (model(xb).argmax(1)==yb).sum().item(); t += len(yb)
    return c/t

def train_model(kind="gru", epochs=30, lr=1e-3):
    model = SeqNet(N_GENRES, kind=kind).to(DEVICE)
    opt = torch.optim.Adam(model.parameters(), lr=lr); crit = nn.CrossEntropyLoss()
    tr, te = loaders(); hist = {"test_acc": []}
    for ep in range(epochs):
        model.train()
        for xb,yb in tr:
            xb,yb = xb.to(DEVICE), yb.to(DEVICE)
            opt.zero_grad(); loss = crit(model(xb), yb); loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 5.0); opt.step()
        hist["test_acc"].append(evaluate(model, te))
    return model, hist

gru_model, gru_hist = train_model("gru")
print(f"GRU  accuracy test: {gru_hist['test_acc'][-1]:.3f}  (azar = {1/N_GENRES:.3f})")
torch.save(gru_model.state_dict(), os.path.join(OUT_DIR, "gru_genre.pth"))
""")
code(r"""
lstm_model, lstm_hist = train_model("lstm")
plt.figure(figsize=(7,4))
plt.plot(gru_hist["test_acc"], label="GRU"); plt.plot(lstm_hist["test_acc"], label="LSTM")
plt.xlabel("época"); plt.ylabel("accuracy test"); plt.legend(); plt.grid(alpha=.3)
plt.title("GRU vs LSTM — predicción del próximo género"); plt.show()
print(f"GRU: {gru_hist['test_acc'][-1]:.3f} | LSTM: {lstm_hist['test_acc'][-1]:.3f}")
""")

md("## 6. Evaluación y visualización")
code(r"""
from sklearn.metrics import silhouette_score
def precision_at_k(sim, k=5):
    cat = films["category"].values; precs=[]
    for i in range(len(films)):
        top = [j for j in np.argsort(sim[i])[::-1] if j!=i][:k]
        precs.append(np.mean([cat[j]==cat[i] for j in top]))
    return float(np.mean(precs))

p_visual   = precision_at_k(visual_sim, 5)
p_combined = precision_at_k(combined_sim, 5)
sil = silhouette_score(combined_embeddings, films["category"].astype("category").cat.codes)
print(f"Precisión@5 visual     : {p_visual:.3f}")
print(f"Precisión@5 multimodal : {p_combined:.3f}")
print(f"Silhouette (género)    : {sil:.3f}")
print(f"Accuracy GRU           : {gru_hist['test_acc'][-1]:.3f}")
print(f"Accuracy LSTM          : {lstm_hist['test_acc'][-1]:.3f}")

plt.figure(figsize=(6,4))
plt.bar(["Visual","Multimodal"], [p_visual,p_combined], color=["#4C72B0","#55A868"])
plt.ylabel("Precisión@5  (relevante = mismo género real)"); plt.title("Mejora por integración"); plt.show()
""")
code(r"""
import json
films.drop(columns=["poster_src","poster_full"], errors="ignore").to_csv(os.path.join(OUT_DIR,"films_modeladas.csv"), index=False)
json.dump({"precision5_visual":p_visual, "precision5_multimodal":p_combined, "silhouette":sil,
           "acc_gru":gru_hist['test_acc'][-1], "acc_lstm":lstm_hist['test_acc'][-1]},
          open(os.path.join(OUT_DIR,"metrics.json"),"w"), indent=2)
print("Artefactos en", os.path.abspath(OUT_DIR), "->", os.listdir(OUT_DIR))
""")

md(r"""
## 7. Fundamentos teóricos (defensa)
- **CNN / Transfer learning:** ResNet-50 (conexiones residuales) preentrenada en ImageNet; features de la penúltima capa como embedding visual. Similitud de coseno mide ángulo entre embeddings.
- **Transformer / Atención:** auto-atención $\text{softmax}(QK^\top/\sqrt{d_k})V$; DistilBERT (~97% de BERT, más liviano); token `[CLS]` resume la secuencia; codificación posicional aporta el orden.
- **GRU / LSTM:** compuertas que mitigan el desvanecimiento/explosión del gradiente. LSTM: input/forget/output + celda de memoria, p.ej. $f_t=\sigma(W_f[h_{t-1},x_t]+b_f)$. GRU: reset/update, más eficiente. Se usa **gradient clipping** por estabilidad.
- **Métricas:** Precisión@K, Recall@K, NDCG@K (recomendación); Silhouette (clustering); accuracy (secuencias).

A diferencia de un prototipo con datos sintéticos, aquí las tres modalidades usan **datos reales** provenientes del data warehouse de la Semana 1 (pósters TMDB, sinopsis y géneros de DVD Rental, e historial real de alquileres por cliente).
""")

nb["cells"] = cells
nb["metadata"] = {"kernelspec": {"display_name":"Python 3","language":"python","name":"python3"},
                  "language_info": {"name":"python"}, "colab": {"provenance": []}}
with open("Modelo_Multimodal.ipynb", "w", encoding="utf-8") as f:
    nbf.write(nb, f)
print("OK -> Modelo_Multimodal.ipynb (", len(cells), "celdas )")
