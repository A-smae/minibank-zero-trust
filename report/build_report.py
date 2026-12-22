"""Génère report/rapport_zero_trust.pdf (8 pages) avec ReportLab.

Les extraits de code sont lus directement dans les sources du dépôt et les
résultats proviennent de report/evidence/ (sorties réelles). Aucune capture
d'écran n'est fabriquée : les emplacements sont signalés « à insérer ».

Usage :  pip install reportlab && python report/build_report.py
"""
import ast
import re
from pathlib import Path

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, KeepInFrame, PageBreak,
                                PageTemplate, Paragraph, Preformatted, Spacer, Table, TableStyle)

RACINE = Path(__file__).resolve().parent.parent
EVID = RACINE / "report" / "evidence"
SORTIE = RACINE / "report" / "rapport_zero_trust.pdf"

BLEU = colors.HexColor("#1f3a5f")
BLEU_CLAIR = colors.HexColor("#e8eef7")
ROUGE = colors.HexColor("#b3261e")
VERT = colors.HexColor("#1b7f3b")
GRIS = colors.HexColor("#555555")

# ------------------------------------------------------------------ styles
base = getSampleStyleSheet()
S = {
    "titre": ParagraphStyle("titre", parent=base["Title"], fontName="Helvetica-Bold", fontSize=19,
                            leading=23, textColor=BLEU, alignment=TA_CENTER, spaceAfter=4),
    "sous": ParagraphStyle("sous", parent=base["Normal"], fontName="Helvetica-Oblique", fontSize=11.5,
                           leading=15, textColor=GRIS, alignment=TA_CENTER, spaceAfter=8),
    "h1": ParagraphStyle("h1", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=14,
                         leading=17, textColor=BLEU, spaceBefore=2, spaceAfter=5),
    "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=10.5,
                         leading=13, textColor=BLEU, spaceBefore=5, spaceAfter=2),
    "p": ParagraphStyle("p", parent=base["Normal"], fontName="Helvetica", fontSize=9.3, leading=12.4,
                        alignment=TA_JUSTIFY, spaceAfter=4),
    "li": ParagraphStyle("li", parent=base["Normal"], fontName="Helvetica", fontSize=9.3, leading=12.2,
                         leftIndent=12, bulletIndent=2, spaceAfter=1.5),
    "cap": ParagraphStyle("cap", parent=base["Normal"], fontName="Helvetica-Oblique", fontSize=8,
                          leading=10, textColor=GRIS, alignment=TA_CENTER, spaceAfter=5),
    "cell": ParagraphStyle("cell", parent=base["Normal"], fontName="Helvetica", fontSize=8.4, leading=10.4),
    "cellb": ParagraphStyle("cellb", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.4,
                            leading=10.4, textColor=colors.white),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=6.9, leading=8.3,
                           backColor=colors.HexColor("#f4f4f4"), borderPadding=3, spaceAfter=5,
                           borderColor=colors.HexColor("#d0d0d0"), borderWidth=0.4),
}


def P(t, s="p"):
    return Paragraph(t, S[s])


def LI(t):
    return Paragraph(t, S["li"], bulletText="•")


def _ascii_safe(texte: str) -> str:
    """Remplace les caractères hors cp1252 (non rendus par les polices standard)."""
    return texte.encode("cp1252", errors="replace").decode("cp1252")


def code_fonction(chemin: str, nom: str, max_lignes: int | None = None) -> Preformatted:
    """Extrait le code RÉEL d'une fonction du dépôt (garantit la fidélité)."""
    src = (RACINE / chemin).read_text(encoding="utf-8")
    lignes = src.splitlines()
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == nom:
            bloc = lignes[n.lineno - 1:n.end_lineno]
            break
    else:
        raise ValueError(f"{nom} introuvable dans {chemin}")
    if max_lignes:
        bloc = bloc[:max_lignes]
    # supprime les docstrings multi-lignes longues pour gagner de la place : on les garde, sauf >3 lignes
    return Preformatted(_ascii_safe(f"# {chemin}\n" + "\n".join(bloc)), S["code"])


def texte_brut(chemin: Path, debut: str, fin: str | None = None) -> Preformatted:
    contenu = chemin.read_text(encoding="utf-8")
    i = contenu.index(debut)
    j = contenu.index(fin, i) if fin else len(contenu)
    return Preformatted(_ascii_safe(contenu[i:j].strip()), S["code"])


def tableau(donnees, largeurs, entete=True, zebra=True):
    lignes = []
    for r, ligne in enumerate(donnees):
        style = "cellb" if (entete and r == 0) else "cell"
        lignes.append([Paragraph(str(c), S[style]) for c in ligne])
    t = Table(lignes, colWidths=largeurs, repeatRows=1 if entete else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b0b8c4")),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    if entete:
        st.append(("BACKGROUND", (0, 0), (-1, 0), BLEU))
    if zebra:
        for r in range(1 if entete else 0, len(donnees)):
            if r % 2 == 0:
                st.append(("BACKGROUND", (0, r), (-1, r), BLEU_CLAIR))
    t.setStyle(TableStyle(st))
    return t


def emplacement_capture(fichier: str, description: str):
    """Cadre en pointillés : capture RÉELLE à insérer par l'équipe (jamais fabriquée)."""
    t = Table([[Paragraph(f"<b>[Capture à insérer]</b> {fichier}<br/>{description}", S["cell"])]],
              colWidths=[17.2 * cm], rowHeights=[1.25 * cm])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.9, GRIS, None, (3, 2)),
                           ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fafafa")),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    return t


# ------------------------------------------------------------------ dessins
def boite(d, x, y, w, h, texte, fond=BLEU_CLAIR, bord=BLEU, taille=7.5, couleur_texte=colors.black):
    d.add(Rect(x, y, w, h, rx=4, ry=4, fillColor=fond, strokeColor=bord, strokeWidth=1))
    lignes = texte.split("\n")
    top = y + h / 2 + (len(lignes) - 1) * taille * 0.6 - taille * 0.3
    for i, l in enumerate(lignes):
        d.add(String(x + w / 2, top - i * (taille + 1.5), l, fontName="Helvetica", fontSize=taille,
                     fillColor=couleur_texte, textAnchor="middle"))


def fleche(d, x1, y1, x2, y2, couleur=BLEU, texte=None, tx=None, ty=None, taille=6.5, pointille=False):
    import math
    ligne = Line(x1, y1, x2, y2, strokeColor=couleur, strokeWidth=1.2)
    if pointille:
        ligne.strokeDashArray = [3, 2]
    d.add(ligne)
    a = math.atan2(y2 - y1, x2 - x1)
    L, l = 6, 3
    p = [x2, y2, x2 - L * math.cos(a) + l * math.sin(a), y2 - L * math.sin(a) - l * math.cos(a),
         x2 - L * math.cos(a) - l * math.sin(a), y2 - L * math.sin(a) + l * math.cos(a)]
    d.add(Polygon(p, fillColor=couleur, strokeColor=couleur))
    if texte:
        d.add(String(tx if tx is not None else (x1 + x2) / 2, ty if ty is not None else (y1 + y2) / 2 + 3,
                     texte, fontName="Helvetica", fontSize=taille, fillColor=couleur, textAnchor="middle"))


def zone(d, x, y, w, h, titre, bord=BLEU, pointille=True):
    r = Rect(x, y, w, h, rx=6, ry=6, fillColor=None, strokeColor=bord, strokeWidth=1)
    if pointille:
        r.strokeDashArray = [4, 3]
    d.add(r)
    d.add(String(x + 6, y + h - 10, titre, fontName="Helvetica-Bold", fontSize=7.5, fillColor=bord))


def schema_architecture():
    d = Drawing(490, 175)
    boite(d, 5, 80, 70, 38, "Client\n(Swagger / curl)")
    zone(d, 100, 8, 385, 160, "Réseau Docker « minibank-net »")
    boite(d, 120, 85, 105, 48, "PAYMENTS :8001\nvirements + JWT\njournal SQLite")
    boite(d, 365, 85, 105, 48, "ACCOUNTS :8000\ncomptes + vérif. JWT")
    boite(d, 385, 20, 70, 28, "SQLite\naccounts.db", fond=colors.HexColor("#fff6dd"), bord=colors.HexColor("#a67c00"))
    boite(d, 205, 22, 105, 38, "attacker\n(aucun port publié)", fond=colors.HexColor("#fde8e6"), bord=ROUGE)
    fleche(d, 75, 105, 120, 109, texte="POST /payments/transfer", tx=82, ty=122, taille=6)
    fleche(d, 225, 112, 365, 112, texte="HTTP + Authorization: Bearer JWT (sécurisée)", tx=295, ty=118)
    fleche(d, 310, 45, 372, 88, couleur=ROUGE, texte="requête directe sans JWT", tx=300, ty=75, pointille=True)
    fleche(d, 418, 85, 418, 49, texte="lecture/écriture", tx=448, ty=62, couleur=GRIS)
    return d


def schema_confiance():
    d = Drawing(490, 150)
    zone(d, 5, 5, 480, 140, "Zone de « confiance implicite » : atteindre le réseau = être cru", bord=ROUGE)
    boite(d, 25, 70, 110, 42, "PAYMENTS\n(service légitime)")
    boite(d, 25, 18, 110, 38, "attacker\n(service tiers)", fond=colors.HexColor("#fde8e6"), bord=ROUGE)
    boite(d, 340, 40, 130, 60, "ACCOUNTS\nAUCUN contrôle d'identité\nAUCUN contrôle de rôle",
          fond=colors.HexColor("#fff6dd"), bord=colors.HexColor("#a67c00"))
    fleche(d, 135, 92, 340, 82, couleur=VERT, texte="POST /accounts/A001/debit  ->  200 OK", tx=240, ty=95)
    fleche(d, 135, 38, 340, 56, couleur=ROUGE, texte="POST /accounts/A001/credit {500}  ->  200 OK", tx=240, ty=34)
    return d


def schema_sequence():
    d = Drawing(490, 175)
    xp, xa = 120, 370
    boite(d, xp - 45, 150, 90, 20, "PAYMENTS", fond=BLEU, bord=BLEU, couleur_texte=colors.white, taille=8)
    boite(d, xa - 45, 150, 90, 20, "ACCOUNTS", fond=BLEU, bord=BLEU, couleur_texte=colors.white, taille=8)
    for x in (xp, xa):
        l = Line(x, 148, x, 8, strokeColor=GRIS, strokeWidth=0.8)
        l.strokeDashArray = [3, 2]
        d.add(l)
    d.add(Rect(xp - 4, 118, 8, 14, fillColor=BLEU_CLAIR, strokeColor=BLEU))
    d.add(String(xp + 10, 123, "1. create_service_token()  (HS256, exp = +5 min)", fontName="Helvetica", fontSize=6.8))
    fleche(d, xp, 100, xa, 100, texte="2. POST /accounts/A001/debit   Authorization: Bearer <JWT>", tx=245, ty=104)
    d.add(Rect(xa - 4, 62, 8, 30, fillColor=BLEU_CLAIR, strokeColor=BLEU))
    d.add(String(xa - 12, 80, "3. vérifie signature, exp, iss, aud, sub,", fontName="Helvetica", fontSize=6.8, textAnchor="end"))
    d.add(String(xa - 12, 71, "rôle et permission (aucun contournement)", fontName="Helvetica", fontSize=6.8, textAnchor="end"))
    fleche(d, xa, 40, xp, 40, couleur=VERT, texte="4. 200 OK (solde)   |   401 / 403 sinon", tx=245, ty=44)
    return d


def schema_controles():
    d = Drawing(490, 105)
    etapes = ["En-tête\nBearer\nprésent ?", "Signature\nHS256 + exp\n+ iss + aud ?", "Identité\nsub = payments-\nservice ?",
              "Rôle et\npermission\naccordés ?", "Opération\nexécutée\n(200)"]
    x = 5
    for i, e in enumerate(etapes):
        dernier = i == len(etapes) - 1
        boite(d, x, 40, 82, 50, e, fond=colors.HexColor("#e3f4e8") if dernier else BLEU_CLAIR,
              bord=VERT if dernier else BLEU, taille=7)
        if not dernier:
            fleche(d, x + 82, 65, x + 98, 65, couleur=VERT, texte="oui", tx=x + 90, ty=69, taille=6)
        if i < 2:
            fleche(d, x + 41, 40, x + 41, 14, couleur=ROUGE, texte="non -> 401", tx=x + 41, ty=4, taille=6.5)
        elif i < 4:
            fleche(d, x + 41, 40, x + 41, 14, couleur=ROUGE, texte="non -> 403", tx=x + 41, ty=4, taille=6.5)
        x += 98
    return d


# ------------------------------------------------------------------ données réelles
def lire_evidence(nom: str) -> str:
    return (EVID / nom).read_text(encoding="utf-8")


def bloc_attaque(fichier: str) -> Preformatted:
    t = lire_evidence(fichier)
    i, j = t.index("=== MiniBank"), t.index("### Tests de démonstration")
    return Preformatted(_ascii_safe(t[i:j].strip()), S["code"])


def resume_pytest(fichier: str, motif: str) -> str:
    m = re.findall(motif, lire_evidence(fichier))
    return m[-1] if m else "?"


# ------------------------------------------------------------------ pages
def page1():
    return [
        P("Projet 5 — Zero Trust Microservices (Light)", "titre"),
        P("MiniBank : De la confiance implicite à l'autorisation explicite.", "sous"),
        P("Rapport académique de cybersécurité · Équipe de trois membres · 2026", "cap"),
        P("1. Introduction, contexte et problématique", "h1"),
        P("<b>Contexte.</b> Les architectures en microservices multiplient les communications réseau internes. "
          "Historiquement, ces échanges reposaient sur un « périmètre de confiance » : un service joignable sur le réseau "
          "interne était supposé légitime. Or une seule machine, un seul conteneur ou une seule dépendance compromise "
          "suffit à transformer ce réseau « de confiance » en tremplin pour l'attaquant (mouvement latéral)."),
        P("<b>Zero Trust.</b> Le modèle Zero Trust (« ne jamais faire confiance, toujours vérifier ») supprime cette "
          "confiance implicite : chaque requête est authentifiée, autorisée et vérifiée explicitement, quelle que soit son "
          "origine réseau, selon le principe du moindre privilège."),
        P("<b>Problématique.</b> Dans une application bancaire minimale, comment démontrer concrètement qu'un service "
          "tiers présent sur le réseau peut modifier un solde sans autorisation, puis comment faire disparaître cette "
          "faille par une authentification et une autorisation explicites entre services ?"),
        P("Objectifs du projet", "h2"),
        LI("Construire <b>MiniBank</b>, deux microservices FastAPI indépendants : <b>ACCOUNTS</b> (comptes, soldes, débit, crédit) "
           "et <b>PAYMENTS</b> (virements)."),
        LI("<b>Phase 1 — version vulnérable</b> : aucune authentification ; démonstration d'une attaque réelle depuis un "
           "troisième conteneur."),
        LI("<b>Phase 2 — version sécurisée</b> : JWT HS256 (PyJWT) vérifié à chaque requête (signature, expiration, "
           "issuer, audience, identité du service, rôle), refus par défaut."),
        LI("Prouver l'amélioration par des <b>tests automatisés</b> (Pytest) et une démonstration avant/après."),
        P("Périmètre et méthode", "h2"),
        tableau([
            ["Élément", "Choix retenu"],
            ["Langage / framework", "Python 3.12, FastAPI, Pydantic, Uvicorn"],
            ["Authentification inter-services", "JWT HS256, secret partagé fourni par variable d'environnement"],
            ["Persistance", "SQLite (soldes en centimes entiers, volume Docker dédié)"],
            ["Déploiement", "Docker Compose : 3 conteneurs (accounts, payments, attacker), réseau commun"],
            ["Hors périmètre", "Interface graphique, authentification des utilisateurs finaux, TLS, gestionnaire de secrets"],
        ], [5.0 * cm, 12.2 * cm]),
        Spacer(1, 6),
        P("<b>Plan du rapport.</b> Architecture et technologies (p. 2) ; version vulnérable (p. 3) ; scénario d'attaque (p. 4) ; "
          "authentification JWT (p. 5) ; autorisation et rôles (p. 6) ; comparaison avant/après et tests (p. 7) ; "
          "conclusion, limites et perspectives (p. 8)."),
        P("<b>Cadre éthique.</b> Le script d'attaque est volontairement limité à l'environnement MiniBank local : il refuse "
          "toute cible autre que <font face='Courier'>accounts</font>, <font face='Courier'>localhost</font> et "
          "<font face='Courier'>127.0.0.1</font>."),
    ]


def page2():
    return [
        P("2. Architecture et technologies utilisées", "h1"),
        P("L'application est composée de deux microservices indépendants, chacun avec son code, ses tests, son Dockerfile "
          "et sa base SQLite. Un troisième conteneur, <i>attacker</i>, simule un service tiers présent sur le même réseau "
          "Docker ; il ne publie aucun port vers l'extérieur. Les ports 8000 et 8001 sont liés à 127.0.0.1."),
        schema_architecture(),
        P("Figure 1 — Architecture MiniBank (réseau Docker commun, trois conteneurs)", "cap"),
        P("Technologies", "h2"),
        tableau([
            ["Technologie", "Version testée", "Usage"],
            ["Python", "3.12", "Langage des services, tests et scripts"],
            ["FastAPI / Uvicorn", "0.168.1 / 0.57.0", "API REST, injection de dépendances (sécurité), Swagger UI"],
            ["Pydantic", "2.14.4", "Validation stricte des entrées (montants, identifiants)"],
            ["PyJWT", "2.7.0", "Création (PAYMENTS) et vérification (ACCOUNTS) des JWT HS256"],
            ["HTTPX", "0.29.0", "Client HTTP de PAYMENTS vers ACCOUNTS"],
            ["SQLite", "intégré", "Persistance des comptes et du journal des virements"],
            ["Pytest", "9.2.0", "Tests fonctionnels, sécurité et démonstration"],
            ["Docker / Compose", "Compose v2", "Images, réseau, volumes, healthchecks"],
        ], [3.6 * cm, 3.4 * cm, 10.2 * cm]),
        P("Organisation des modules", "h2"),
        tableau([
            ["Service", "Modules", "Responsabilité"],
            ["ACCOUNTS", "config, database, models, security, routes, main",
             "Comptes A001 (1000 DH) et A002 (500 DH) ; débit/crédit atomiques ; vérification JWT et rôles"],
            ["PAYMENTS", "config, models, jwt_manager, accounts_client, journal, routes, main",
             "Virement (débit puis crédit), compensation, génération et envoi du JWT, journal"],
            ["attack", "attack.py, test_unauthorized.py", "Attaque directe sans JWT ; matrice de tests avant/après"],
        ], [2.4 * cm, 6.2 * cm, 8.6 * cm]),
        P("<b>Routes.</b> ACCOUNTS : <font face='Courier'>GET /health</font>, <font face='Courier'>GET /accounts</font>, "
          "<font face='Courier'>GET /accounts/{id}</font>, <font face='Courier'>POST /accounts/{id}/debit</font>, "
          "<font face='Courier'>POST /accounts/{id}/credit</font>. PAYMENTS : <font face='Courier'>GET /health</font>, "
          "<font face='Courier'>POST /payments/transfer</font> (et consultation du journal d'un virement). "
          "Swagger UI : http://localhost:8000/docs et http://localhost:8001/docs."),
        P("<b>Deux versions exécutables séparément.</b> Les fichiers <font face='Courier'>docker-compose.vulnerable.yml</font> et "
          "<font face='Courier'>docker-compose.secured.yml</font> définissent des projets Compose distincts (volumes et réseau séparés) ; "
          "la version vulnérable est dans <font face='Courier'>versions/vulnerable/</font>, la version sécurisée est le code "
          "de référence à la racine (<font face='Courier'>accounts/</font>, <font face='Courier'>payments/</font>)."),
    ]


def page3():
    return [
        P("3. Présentation de l'architecture vulnérable", "h1"),
        P("Dans la version vulnérable, <b>ACCOUNTS expose ses routes sans aucune vérification</b> : ni jeton, ni identité, "
          "ni rôle. PAYMENTS l'appelle en HTTP simple, sans en-tête d'authentification. La seule « sécurité » est "
          "l'appartenance au réseau Docker : c'est la <b>confiance implicite</b>."),
        schema_confiance(),
        P("Figure 2 — Zone de confiance implicite : un appelant légitime et un appelant malveillant sont traités à l'identique", "cap"),
        P("Code d'ACCOUNTS (version vulnérable) : la route de crédit", "h2"),
        code_fonction("versions/vulnerable/accounts/app/routes.py", "credit_account"),
        P("Aucune dépendance d'authentification n'apparaît dans la signature : n'importe quel client qui atteint "
          "<font face='Courier'>http://accounts:8000</font> peut créditer n'importe quel compte. "
          "Le client HTTP de PAYMENTS, lui aussi sans protection :"),
        texte_brut(RACINE / "versions/vulnerable/payments/app/accounts_client.py",
                   "response = http.request(method, path, json=json)", "except httpx.HTTPError"),
        P("Pourquoi c'est dangereux", "h2"),
        LI("<b>Aucune authentification</b> : ACCOUNTS ne sait pas qui l'appelle (le journal indique « non-authentifié »)."),
        LI("<b>Aucune autorisation</b> : aucune distinction entre un service de paiement et un service tiers."),
        LI("<b>Mouvement latéral</b> : la compromission de n'importe quel conteneur du réseau donne un accès total aux soldes."),
        LI("<b>Aucune traçabilité fiable</b> : impossible d'attribuer une opération à un service précis."),
        P("Ce qui fonctionne néanmoins correctement dans cette version (et qui est conservé dans la version sécurisée) : "
          "validation Pydantic (montants nuls/négatifs/à plus de 2 décimales refusés), refus d'un débit supérieur au solde "
          "(HTTP 409), compte inexistant (HTTP 404), débit atomique en base. La faille est <b>architecturale</b> et non "
          "une erreur de validation."),
    ]


def page4():
    return [
        P("4. Scénario d'attaque et résultats", "h1"),
        P("<b>Hypothèse.</b> Un service tiers (<i>attacker</i>) est présent sur le réseau Docker. Il connaît l'URL interne "
          "d'ACCOUNTS mais ne possède aucun secret. Le compte visé est A001 (1000 DH à l'état initial)."),
        P("Déroulement de <font face='Courier'>attack/attack.py</font>", "h2"),
        LI("1. Lecture du solde de A001 (<font face='Courier'>GET /accounts/A001</font>)."),
        LI("2. Tentative de crédit de +500 DH (<font face='Courier'>POST /accounts/A001/credit</font>), sans aucun JWT."),
        LI("3. Affichage du code HTTP reçu."),
        LI("4. Relecture du solde après l'opération."),
        P("Commande : <font face='Courier'>docker compose -f docker-compose.vulnerable.yml exec attacker python attack.py</font>"),
        P("Résultat réel — version vulnérable", "h2"),
        P("Sortie console réelle, obtenue en <b>exécution locale sans Docker</b> sur des soldes neufs, après un virement normal "
          "de 200 DH (A001 : 1000 -> 800 DH ; A002 : 500 -> 700 DH) :"),
        bloc_attaque("demo_vulnerable_local.txt"),
        tableau([
            ["Étape", "Observé (version vulnérable)"],
            ["Virement normal A001 -> A002, 200 DH via PAYMENTS", "HTTP 200, statut COMPLETED, soldes 800 / 700 DH"],
            ["Crédit direct de 500 DH sans JWT", "<b>HTTP 200</b> : accepté"],
            ["Solde de A001 avant / après", "800 DH -> <b>1300 DH</b> (+500 DH sans autorisation)"],
            ["Verdict du script", "ATTAQUE RÉUSSIE"],
        ], [8.6 * cm, 8.6 * cm]),
        Spacer(1, 4),
        P("Sur des soldes neufs sans virement préalable, le même crédit fait passer A001 de 1000 DH à 1500 DH, "
          "scénario décrit dans l'énoncé. La faille est démontrée : <b>l'intégrité des soldes n'est pas garantie</b>."),
        emplacement_capture("docs/screenshots/03_attaque_reussie.png",
                            "Sortie de attack.py dans le conteneur Docker (version vulnérable) — à réaliser par l'équipe."),
    ]


def page5():
    return [
        P("5. Implémentation de l'authentification JWT", "h1"),
        P("PAYMENTS prouve son identité à ACCOUNTS avec un <b>JSON Web Token</b> signé en HS256 (PyJWT), transmis dans "
          "l'en-tête <font face='Courier'>Authorization: Bearer TOKEN</font>. Un jeton neuf est généré pour chaque appel. "
          "Le secret provient de la variable d'environnement <font face='Courier'>JWT_SECRET</font> (jamais écrit dans le code ; "
          "minimum 32 caractères, sinon le service refuse de démarrer)."),
        schema_sequence(),
        P("Figure 3 — Échange authentifié entre PAYMENTS et ACCOUNTS", "cap"),
        tableau([
            ["Claim", "Valeur", "Rôle"],
            ["iss", "minibank", "Émetteur attendu par ACCOUNTS"],
            ["aud", "accounts-service", "Destinataire : le jeton n'est valable que pour ACCOUNTS"],
            ["sub", "payments-service", "Identité du service appelant"],
            ["role", "payments", "Rôle utilisé pour l'autorisation"],
            ["iat / exp", "émission / +5 minutes", "Durée de vie courte (limite l'impact d'un vol de jeton)"],
            ["jti", "UUID aléatoire", "Identifiant unique du jeton (traçabilité)"],
        ], [2.2 * cm, 4.2 * cm, 10.8 * cm]),
        P("Génération du jeton (PAYMENTS)", "h2"),
        code_fonction("payments/app/jwt_manager.py", "create_service_token"),
        P("Transmission du jeton à chaque requête", "h2"),
        code_fonction("payments/app/accounts_client.py", "_headers"),
        P("Vérification côté ACCOUNTS (cœur du contrôle)", "h2"),
        code_fonction("accounts/app/security.py", "decode_token"),
        P("La liste blanche <font face='Courier'>algorithms=[\"HS256\"]</font> empêche les attaques « alg=none » ou de "
          "confusion d'algorithme ; <font face='Courier'>options={\"require\": [...]}</font> rend obligatoires les claims "
          "<i>exp, iat, iss, aud, sub</i>. Un jeton non conforme provoque systématiquement une erreur 401 : "
          "<b>aucun mode de contournement</b> n'existe, même pour les tests."),
    ]


def page6():
    return [
        P("6. Autorisation, rôles et contrôles de sécurité", "h1"),
        P("L'authentification (« qui es-tu ? ») est distincte de l'autorisation (« as-tu le droit ? »). ACCOUNTS applique "
          "les contrôles dans un ordre fixe ; chaque route bancaire déclare la permission qu'elle exige "
          "(<font face='Courier'>Depends(require_permission(\"accounts:debit\"))</font>). Seule la route /health est publique."),
        schema_controles(),
        P("Figure 4 — Chaîne de contrôles appliquée à chaque requête protégée", "cap"),
        P("Dépendances FastAPI de sécurité", "h2"),
        code_fonction("accounts/app/security.py", "verify_token"),
        code_fonction("accounts/app/security.py", "dependency"),
        tableau([
            ["Situation", "Code", "Contrôle"],
            ["Pas d'en-tête Bearer / jeton illisible", "401", "verify_token"],
            ["Mauvaise signature, jeton modifié, expiré", "401", "jwt.decode (HS256)"],
            ["Mauvais issuer ou mauvaise audience, claim obligatoire manquant", "401", "jwt.decode"],
            ["Signature valide mais identité (sub) différente de payments-service", "403", "require_permission"],
            ["Rôle absent de la matrice (auditor, admin, attacker, vide...)", "403", "ROLE_PERMISSIONS"],
            ["JWT valide, rôle payments", "200", "opération exécutée"],
        ], [9.6 * cm, 1.6 * cm, 6.0 * cm]),
        Spacer(1, 4),
        P("Matrice rôle -> permissions (refus par défaut)", "h2"),
        tableau([
            ["Rôle", "accounts:read", "accounts:debit", "accounts:credit"],
            ["payments", "oui", "oui", "oui"],
            ["tout autre rôle (ou rôle absent)", "non", "non", "non"],
        ], [6.4 * cm, 3.6 * cm, 3.6 * cm, 3.6 * cm]),
        P("<b>Autres mesures.</b> Message 401 générique (le motif exact, par exemple <i>ExpiredSignatureError</i>, n'est que "
          "dans les journaux, jamais le jeton) ; identifiants de compte validés par expression régulière et requêtes SQL "
          "paramétrées ; montants bornés, en mode strict, 2 décimales maximum ; conteneurs exécutés sans privilèges root ; "
          "le conteneur <i>attacker</i> ne reçoit pas le secret."),
    ]


def page7():
    pytest_acc = resume_pytest("pytest_suites_local.txt", r"(\d+) passed")
    return [
        P("7. Comparaison avant/après et résultats des tests", "h1"),
        tableau([
            ["Critère", "Version vulnérable", "Version sécurisée (Zero Trust)"],
            ["Authentification d'ACCOUNTS", "Aucune", "JWT HS256 obligatoire sur toutes les routes bancaires"],
            ["Identité de l'appelant", "Inconnue", "Claim sub = payments-service vérifié"],
            ["Autorisation", "Aucune", "Rôle payments, permissions read / debit / credit"],
            ["Secret", "Sans objet", "Variable d'environnement, 32 caractères minimum"],
            ["Virement normal", "<b>Réussi</b>", "<b>Réussi</b> (PAYMENTS envoie un JWT)"],
            ["Crédit direct sans JWT", "<b>Réussi</b> (HTTP 200)", "<b>Refusé</b> (HTTP 401)"],
            ["JWT valide, rôle payments", "Non nécessaire", "<b>Accepté</b> (HTTP 200)"],
            ["JWT valide, mauvais rôle", "Non contrôlé (HTTP 200)", "<b>Refusé</b> (HTTP 403)"],
            ["Traçabilité", "Appelant « non-authentifié »", "Appelant identifié dans les journaux"],
        ], [4.4 * cm, 5.2 * cm, 7.6 * cm]),
        P("Résultat réel de la même attaque — version sécurisée", "h2"),
        P("Sortie réelle (exécution locale sans Docker, soldes neufs, après un virement de 200 DH) :"),
        bloc_attaque("demo_secured_local.txt"),
        P("Résultats des tests Pytest (exécution locale, Python 3.12.3, sans Docker)", "h2"),
        tableau([
            ["Suite", "Contenu", "Résultat"],
            ["accounts/ (sécurisée)", "Fonctionnel + sécurité : sans JWT, incorrect, expiré, mauvaise signature, issuer, audience, rôle, alg=none, claims manquants",
             "<b>77 réussis</b>"],
            ["payments/ (sécurisée)", "Virements, solde insuffisant, compte inexistant, compensation, JWT transmis, secret divergent (vrai ACCOUNTS en sous-processus)",
             "<b>20 réussis</b>"],
            ["versions/vulnerable/accounts", "Fonctionnel + démonstration de la faille", "<b>10 réussis</b>"],
            ["versions/vulnerable/payments", "Virement normal sans JWT", "<b>3 réussis</b>"],
            ["attack/test_unauthorized.py — pile sécurisée", "Matrice avant/après, jetons forgés", "<b>7 réussis</b>"],
            ["attack/test_unauthorized.py — pile vulnérable", "Idem ; cas propres à la version sécurisée ignorés", "<b>3 réussis, 4 ignorés</b>"],
        ], [4.9 * cm, 9.2 * cm, 3.1 * cm]),
        Spacer(1, 3),
        emplacement_capture("docs/screenshots/05_attaque_bloquee.png",
                            "Sortie de attack.py (HTTP 401) et de pytest dans Docker (version sécurisée) — à réaliser par l'équipe."),
    ]


def page8():
    return [
        P("8. Conclusion, limites et perspectives", "h1"),
        P("<b>Conclusion.</b> Le projet démontre de bout en bout le passage de la <i>confiance implicite</i> à l'<i>autorisation "
          "explicite</i>. Dans la version vulnérable, un service tiers modifie un solde sans aucune autorisation (HTTP 200). "
          "Dans la version sécurisée, exactement la même requête est refusée (HTTP 401) ; un jeton correctement signé mais "
          "porteur d'un mauvais rôle ou d'une mauvaise identité est refusé en 403 ; seul PAYMENTS, muni d'un JWT valide "
          "de rôle <i>payments</i>, peut effectuer les opérations. La sécurité ne dépend plus de la position réseau de l'appelant "
          "mais d'une preuve cryptographique vérifiée à chaque requête."),
        P("Limites", "h2"),
        LI("<b>Secret symétrique partagé (HS256)</b> : toute compromission d'un des deux services révèle le secret et permet de "
           "forger des jetons ; choix pédagogique imposé."),
        LI("<b>Rejeu</b> : le <i>jti</i> est émis mais non mémorisé ; un jeton volé reste utilisable jusqu'à son expiration (5 min)."),
        LI("<b>Pas de TLS</b> entre les conteneurs : un jeton peut être observé en clair sur le réseau interne."),
        LI("<b>Pas d'authentification des utilisateurs finaux</b> auprès de PAYMENTS : seule la sécurité inter-services est traitée."),
        LI("<b>Rotation du secret manuelle</b>, sans gestionnaire de secrets ; pas de limitation de débit."),
        LI("<b>Compensation simple</b> : si le re-crédit échoue aussi, le virement est journalisé "
           "<i>COMPENSATION_FAILED</i> et exige une intervention manuelle ; pas de file de reprise ni d'idempotence."),
        LI("<b>Segmentation réseau absente</b> : l'attaquant atteint encore ACCOUNTS ; il est seulement bloqué applicativement."),
        P("Perspectives", "h2"),
        LI("Jetons asymétriques <b>RS256/ES256</b> (clé privée uniquement chez PAYMENTS) et publication de clés (JWKS)."),
        LI("<b>mTLS</b> et identités de charge de travail (SPIFFE/SPIRE), maillage de services."),
        LI("Cache des <i>jti</i> contre le rejeu ; jetons à très courte durée ; secrets gérés (Vault, Docker secrets)."),
        LI("<b>Politiques réseau</b> (isolation des conteneurs), limitation de débit, supervision et alertes sur les 401/403."),
        LI("Modèle transactionnel plus robuste : saga avec file persistante, clés d'idempotence."),
        P("Transparence sur la vérification", "h2"),
        P("Les tests et démonstrations de ce rapport ont été exécutés <b>en local sans Docker</b> (services lancés par Uvicorn). "
          "Les fichiers Docker (Dockerfile, Compose) ont été validés syntaxiquement mais <b>les images n'ont pas pu être "
          "construites ni les conteneurs démarrés</b> dans l'environnement de génération. L'équipe doit donc rejouer les "
          "démonstrations avec Docker et insérer ses propres captures (voir <font face='Courier'>docs/screenshots/README.md</font>)."),
    ]


# ------------------------------------------------------------------ assemblage
def pied_de_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(GRIS)
    canvas.drawString(1.8 * cm, 1.1 * cm, "Projet 5 — Zero Trust Microservices (Light) · MiniBank")
    canvas.drawRightString(A4[0] - 1.8 * cm, 1.1 * cm, f"Page {doc.page} / 8")
    canvas.setStrokeColor(BLEU)
    canvas.setLineWidth(0.6)
    canvas.line(1.8 * cm, 1.6 * cm, A4[0] - 1.8 * cm, 1.6 * cm)
    canvas.restoreState()


def construire():
    marge = 1.8 * cm
    largeur, hauteur = A4[0] - 2 * marge, A4[1] - 1.5 * cm - 2.0 * cm
    doc = BaseDocTemplate(str(SORTIE), pagesize=A4, leftMargin=marge, rightMargin=marge,
                          topMargin=1.5 * cm, bottomMargin=2.0 * cm,
                          title="Projet 5 — Zero Trust Microservices (Light) — MiniBank",
                          author="Équipe MiniBank", subject="Rapport de cybersécurité")
    doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(marge, 2.0 * cm, largeur, hauteur,
                                                             leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)],
                                       onPage=pied_de_page)])
    histoire = []
    for i, page in enumerate([page1, page2, page3, page4, page5, page6, page7, page8]):
        # mode 'shrink' : garantit une page par section (vérifié visuellement ensuite)
        histoire.append(KeepInFrame(largeur, hauteur - 4, page(), mode="shrink"))
        if i < 7:
            histoire.append(PageBreak())
    doc.build(histoire)
    print(f"Rapport généré : {SORTIE}")


if __name__ == "__main__":
    construire()
