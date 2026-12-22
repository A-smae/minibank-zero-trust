"""Tests de PAYMENTS : virements, erreurs, compensation et JWT transmis."""
import jwt
import httpx
import pytest

from app.accounts_client import AccountsClient, AccountsError
from app.config import get_settings
from app.routes import get_accounts_client

VIREMENT = {"from_account": "A001", "to_account": "A002", "amount": 25}


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["service"] == "payments"


# ------------------------------------------------------------ fonctionnel
def test_virement_valide(client, accounts):
    a1, a2 = accounts("A001"), accounts("A002")
    r = client.post("/payments/transfer", json=VIREMENT)
    assert r.status_code == 200, r.text
    corps = r.json()
    assert corps["status"] == "COMPLETED"
    assert corps["from_balance_after"] == a1 - 25
    assert corps["to_balance_after"] == a2 + 25
    assert accounts("A001") == a1 - 25
    assert accounts("A002") == a2 + 25


def test_virement_est_journalise(client):
    transfer_id = client.post("/payments/transfer", json=VIREMENT).json()["transfer_id"]
    r = client.get(f"/payments/transfers/{transfer_id}")
    assert r.status_code == 200
    assert r.json()["status"] == "COMPLETED"


def test_solde_insuffisant(client, accounts):
    a1, a2 = accounts("A001"), accounts("A002")
    r = client.post("/payments/transfer", json={**VIREMENT, "amount": 999_999})
    assert r.status_code == 409
    assert r.json()["detail"]["status"] == "FAILED"
    assert (accounts("A001"), accounts("A002")) == (a1, a2)  # aucun mouvement


@pytest.mark.parametrize("champ", ["from_account", "to_account"])
def test_compte_inexistant(client, accounts, champ):
    a1, a2 = accounts("A001"), accounts("A002")
    r = client.post("/payments/transfer", json={**VIREMENT, champ: "Z999"})
    assert r.status_code == 404
    assert (accounts("A001"), accounts("A002")) == (a1, a2)


@pytest.mark.parametrize(
    "corps",
    [
        {**VIREMENT, "amount": 0},
        {**VIREMENT, "amount": -10},
        {**VIREMENT, "amount": "abc"},
        {**VIREMENT, "amount": 1.005},
        {**VIREMENT, "to_account": "A001"},          # comptes identiques
        {"from_account": "A001", "amount": 10},       # champ manquant
        {**VIREMENT, "from_account": "A001; DROP"},   # identifiant invalide
    ],
)
def test_requetes_invalides(client, corps):
    assert client.post("/payments/transfer", json=corps).status_code == 422


def test_journal_virement_inconnu(client):
    assert client.get("/payments/transfers/" + "0" * 32).status_code == 404


# ------------------------------------------------------------ JWT transmis
def test_payments_envoie_un_jwt_valide_a_accounts():
    """Le jeton transmis a bien les claims attendus et une durée de vie de 5 minutes."""
    captures = []

    def handler(request: httpx.Request) -> httpx.Response:
        captures.append(request.headers.get("authorization"))
        return httpx.Response(200, json={"id": "A001", "balance": 1.0})

    AccountsClient(base_url="http://accounts", transport=httpx.MockTransport(handler)).get_account("A001")

    assert captures[0].startswith("Bearer ")
    s = get_settings()
    claims = jwt.decode(
        captures[0].split(" ", 1)[1], s.jwt_secret, algorithms=["HS256"],
        audience="accounts-service", issuer="minibank",
    )
    assert claims["sub"] == "payments-service"
    assert claims["role"] == "payments"
    assert claims["exp"] - claims["iat"] == 300
    assert claims["jti"]


def test_chaque_appel_utilise_un_jeton_distinct():
    jetons = []

    def handler(request: httpx.Request) -> httpx.Response:
        jetons.append(request.headers["authorization"])
        return httpx.Response(200, json={})

    c = AccountsClient(base_url="http://accounts", transport=httpx.MockTransport(handler))
    c.get_account("A001")
    c.get_account("A001")
    assert jetons[0] != jetons[1]


def test_accounts_refuse_payments_si_le_secret_differe(accounts_url, monkeypatch):
    """Mauvaise configuration : PAYMENTS signe avec un autre secret -> 401 côté ACCOUNTS."""
    monkeypatch.setenv("JWT_SECRET", "un-secret-different-de-celui-d-accounts-0000000000")
    get_settings.cache_clear()
    try:
        with pytest.raises(AccountsError) as exc:
            AccountsClient(base_url=accounts_url).get_account("A001")
        assert exc.value.status_code == 401
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()


def test_virement_502_si_accounts_refuse_l_authentification(accounts_url, tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app

    monkeypatch.setenv("ACCOUNTS_URL", accounts_url)
    monkeypatch.setenv("PAYMENTS_DB_PATH", str(tmp_path / "p.db"))
    monkeypatch.setenv("JWT_SECRET", "un-secret-different-de-celui-d-accounts-0000000000")
    get_settings.cache_clear()
    try:
        with TestClient(app) as c:
            r = c.post("/payments/transfer", json=VIREMENT)
        assert r.status_code == 502
        assert r.json()["detail"]["status"] == "FAILED"
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()


# ------------------------------------------------------------ compensation
class FauxAccounts:
    """Double de test d'ACCOUNTS (en mémoire) avec pannes programmables."""

    def __init__(self, panne_credit_dest=False, panne_compensation=False):
        self.soldes = {"A001": 1000.0, "A002": 500.0}
        self.panne_credit_dest = panne_credit_dest
        self.panne_compensation = panne_compensation

    def get_account(self, account_id):
        return {"id": account_id, "balance": self.soldes[account_id]}

    def debit(self, account_id, amount):
        self.soldes[account_id] -= amount
        return {"balance": self.soldes[account_id]}

    def credit(self, account_id, amount):
        if account_id == "A002" and self.panne_credit_dest:
            raise AccountsError(503, "panne simulée")
        if account_id == "A001" and self.panne_compensation:
            raise AccountsError(503, "panne simulée")
        self.soldes[account_id] += amount
        return {"balance": self.soldes[account_id]}


@pytest.fixture()
def faux(client):
    from app.main import app

    def installer(**pannes):
        f = FauxAccounts(**pannes)
        app.dependency_overrides[get_accounts_client] = lambda: f
        return f

    yield installer
    app.dependency_overrides.clear()


def test_compensation_si_le_credit_echoue(client, faux):
    f = faux(panne_credit_dest=True)
    r = client.post("/payments/transfer", json={**VIREMENT, "amount": 200})
    assert r.status_code != 200
    detail = r.json()["detail"]
    assert detail["status"] == "COMPENSATED"
    assert f.soldes == {"A001": 1000.0, "A002": 500.0}  # débit annulé
    assert client.get(f"/payments/transfers/{detail['transfer_id']}").json()["status"] == "COMPENSATED"


def test_echec_de_la_compensation_est_signale(client, faux):
    f = faux(panne_credit_dest=True, panne_compensation=True)
    r = client.post("/payments/transfer", json={**VIREMENT, "amount": 200})
    assert r.status_code == 500
    detail = r.json()["detail"]
    assert detail["status"] == "COMPENSATION_FAILED"
    assert f.soldes["A001"] == 800.0  # état incohérent détecté et journalisé
    assert client.get(f"/payments/transfers/{detail['transfer_id']}").json()["status"] == "COMPENSATION_FAILED"
