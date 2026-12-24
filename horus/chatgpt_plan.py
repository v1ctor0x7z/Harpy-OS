#!/usr/bin/python3
"""Sign in with ChatGPT plan bridge for the local HORÚS runtime.

Implements the documented open-source OAuth/PKCE flow. Tokens are stored only
in the OS keyring; no API key or OAuth token is written to HARPY configuration.
"""
from __future__ import annotations

import base64
import fcntl
import hashlib
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

AUTH_BASE = "https://auth.openai.com"
API_BASE = "https://api.openai.com/v1"
RESOURCE = API_BASE
SERVICE = "harpy-horus-chatgpt"
CONFIG_DIR = Path.home() / ".config" / "harpy"
HOST_FILE = CONFIG_DIR / "chatgpt-host-id.json"
CALLBACK_PATH = "/auth/callback"
REQUIRED_SCOPE = "chatgpt.tokens.use.direct"


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


# Only first-party OS credential stores are accepted. A positive backend
# priority is a selection hint, not proof that a backend encrypts secrets.
SECURE_KEYRING_BACKENDS = frozenset({
    "keyring.backends.SecretService.Keyring",
    "keyring.backends.kwallet.DBusKeyring",
})


def _keyring():
    try:
        import keyring
        backend = keyring.get_keyring()
        backend_type = type(backend)
        backend_id = f"{backend_type.__module__}.{backend_type.__qualname__}"
        if backend_id not in SECURE_KEYRING_BACKENDS or getattr(backend, "priority", 0) <= 0:
            raise RuntimeError(
                "O backend selecionado não é um cofre do sistema aprovado "
                "(Secret Service ou KWallet)."
            )
        return keyring
    except (ImportError, RuntimeError) as exc:
        raise RuntimeError(
            "Cofre seguro indisponível. Inicie e desbloqueie um Secret Service "
            "(ex.: GNOME Keyring) ou KWallet; instale python3-keyring e "
            "python3-secretstorage. HORÚS não aceitará backends de arquivo, "
            "fallback ou armazenamento em texto puro."
        ) from exc


def _host_id() -> str:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_DIR.chmod(0o700)
    if HOST_FILE.exists():
        data = json.loads(HOST_FILE.read_text(encoding="utf-8"))
        value = data.get("ext_agent_host_id", "")
        if isinstance(value, str) and value.startswith("urn:uuid:"):
            return value
    value = "urn:uuid:" + str(__import__("uuid").uuid4())
    tmp = HOST_FILE.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump({"ext_agent_host_id": value}, handle)
        handle.write("\n")
    os.replace(tmp, HOST_FILE)
    HOST_FILE.chmod(0o600)
    return value


def _http_json(url: str, data=None, headers=None, timeout=30):
    body = None
    request_headers = {"Accept": "application/json", **(headers or {})}
    if data is not None:
        body = urllib.parse.urlencode(data).encode("utf-8")
        request_headers["Content-Type"] = "application/x-www-form-urlencoded"
    request = urllib.request.Request(url, data=body, headers=request_headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise RuntimeError("Resposta de autenticação excedeu o limite permitido.")
        return json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(2048).decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenAI respondeu HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Falha na comunicação com OpenAI: {exc}") from exc


def _oidc_metadata():
    return _http_json(AUTH_BASE + "/.well-known/openid-configuration")


def _validate_id_token(token: str, client_id: str, nonce: str):
    try:
        import jwt
    except ImportError as exc:
        raise RuntimeError("Dependência PyJWT ausente. Instale python3-jwt.") from exc
    metadata = _oidc_metadata()
    issuer = metadata.get("issuer")
    jwks_uri = metadata.get("jwks_uri")
    if not issuer or not jwks_uri:
        raise RuntimeError("Metadados OIDC da OpenAI incompletos.")
    try:
        jwks = jwt.PyJWKClient(jwks_uri)
        signing_key = jwks.get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token, signing_key.key, algorithms=["RS256", "ES256"],
            audience=client_id, issuer=issuer,
            options={"require": ["exp", "iat", "sub", "iss", "aud"]},
        )
    except Exception as exc:
        raise RuntimeError(f"Não foi possível validar a identidade OpenAI: {exc}") from exc
    if not secrets.compare_digest(str(claims.get("nonce", "")), nonce):
        raise RuntimeError("Nonce OIDC inválido; autenticação rejeitada.")
    return {"issuer": issuer, "subject": claims["sub"], "email": claims.get("email", "")}


def _load_profile():
    keyring = _keyring()
    # One active profile for this first HORÚS integration; account switching is
    # deliberately deferred until the multi-profile UI exists.
    subject = (CONFIG_DIR / "chatgpt-active-profile").read_text(encoding="utf-8").strip()
    if not subject:
        raise RuntimeError("Nenhuma conta ChatGPT conectada.")
    raw = keyring.get_password(SERVICE, subject)
    if not raw:
        raise RuntimeError("Credenciais ChatGPT ausentes no cofre. Conecte novamente.")
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Registro da conta ChatGPT inválido no cofre.") from exc


def _save_profile(profile):
    keyring = _keyring()
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_DIR.chmod(0o700)
    subject = profile["subject"]
    keyring.set_password(SERVICE, subject, json.dumps(profile, separators=(",", ":")))
    marker = CONFIG_DIR / "chatgpt-active-profile"
    tmp = marker.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(subject + "\n")
    os.replace(tmp, marker)
    marker.chmod(0o600)


class _CallbackHandler(BaseHTTPRequestHandler):
    result = None
    expected_state = None

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != CALLBACK_PATH:
            self.send_error(404)
            return
        query = urllib.parse.parse_qs(parsed.query)
        state = query.get("state", [""])[0]
        if not secrets.compare_digest(state, self.expected_state or ""):
            self.send_error(400, "Invalid state")
            type(self).result = {"error": "state_mismatch"}
        else:
            type(self).result = {key: values[0] for key, values in query.items() if values}
            message = "Autorização recebida. Você pode fechar esta janela e voltar ao HARPY."
            body = message.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, *_args):
        return


def connect() -> int:
    _keyring()  # Fail before opening a browser if secure storage is unavailable.
    host_id = _host_id()
    state = _b64url(secrets.token_bytes(32))
    nonce = _b64url(secrets.token_bytes(32))
    verifier = _b64url(secrets.token_bytes(48))
    challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())

    try:
        existing = _load_profile()
        client_id = existing["client_id"]
        id_token_hint = existing.get("id_token", "")
        login_hint = existing.get("email", "")
        new_registration = False
    except (RuntimeError, OSError, KeyError, ValueError):
        existing = None
        client_id = "dynamic_agent_client"
        id_token_hint = ""
        login_hint = ""
        new_registration = True

    server = HTTPServer(("127.0.0.1", 0), _CallbackHandler)
    server.timeout = 300
    redirect_uri = f"http://127.0.0.1:{server.server_port}{CALLBACK_PATH}"
    _CallbackHandler.result = None
    _CallbackHandler.expected_state = state

    params = {
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "scope": "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct",
        "resource": RESOURCE,
        "state": state,
        "nonce": nonce,
        "code_challenge_method": "S256",
        "code_challenge": challenge,
        "ext_agent_host_id": host_id,
    }
    if new_registration:
        params["agent_name_hint"] = "HARPY HORÚS AI"
    else:
        if id_token_hint:
            params["id_token_hint"] = id_token_hint
        if login_hint:
            params["login_hint"] = login_hint
    authorize_url = AUTH_BASE + "/api/accounts/authorize?" + urllib.parse.urlencode(params)
    print("Abrindo o navegador para autorizar o HARPY HORÚS AI...")
    print("O token ficará no cofre seguro do sistema; não o copie nem o compartilhe.")
    print("URL de autorização (abra manualmente se o navegador não iniciar):")
    print(authorize_url)
    if not webbrowser.open(authorize_url):
        print("Não foi possível abrir o navegador automaticamente; use a URL acima.")
    deadline = time.monotonic() + 300
    while _CallbackHandler.result is None and time.monotonic() < deadline:
        server.handle_request()
    server.server_close()
    callback = _CallbackHandler.result
    if not callback:
        raise RuntimeError("Tempo esgotado aguardando retorno OAuth.")
    if callback.get("error"):
        raise RuntimeError("Autorização recusada ou inválida: " + callback["error"])
    code = callback.get("code", "")
    returned_client = callback.get("client_id", "")
    if not code:
        raise RuntimeError("Callback OAuth não trouxe código de autorização.")
    if new_registration and not returned_client:
        raise RuntimeError("Registro dinâmico não retornou o client_id emitido pela OpenAI.")
    if not new_registration and returned_client and returned_client != client_id:
        raise RuntimeError("OpenAI retornou um client_id diferente do perfil selecionado.")
    client_id = returned_client or client_id

    token_data = _http_json(AUTH_BASE + "/api/accounts/oauth/token", {
        "grant_type": "authorization_code",
        "client_id": client_id,
        "code": code,
        "code_verifier": verifier,
        "redirect_uri": redirect_uri,
        "resource": RESOURCE,
    }, timeout=30)
    id_token = token_data.get("id_token", "")
    if not id_token:
        raise RuntimeError("Resposta OAuth não trouxe ID token.")
    identity = _validate_id_token(id_token, client_id, nonce)
    scopes = str(token_data.get("scope", "")).split()
    if REQUIRED_SCOPE not in scopes:
        raise RuntimeError(
            "Login concluído, mas o acesso ao plano ChatGPT não foi autorizado. "
            "Conecte novamente e aceite a permissão de uso do plano."
        )
    profile = {
        **identity,
        "client_id": client_id,
        "ext_agent_host_id": host_id,
        "id_token": id_token,
        "access_token": token_data.get("access_token", ""),
        "refresh_token": token_data.get("refresh_token", ""),
        "token_type": token_data.get("token_type", "Bearer"),
        "expires_at": int(time.time()) + int(token_data.get("expires_in", 3600)),
        "scopes": scopes,
    }
    if not profile["access_token"] or not profile["refresh_token"]:
        raise RuntimeError("OpenAI não retornou os tokens necessários para a sessão renovável.")
    _save_profile(profile)
    print(f"Conta conectada: {profile.get('email') or 'conta ChatGPT'}")
    print("Permissão de uso do plano ChatGPT: habilitada.")
    return 0


def _refresh(profile):
    if profile.get("expires_at", 0) > int(time.time()) + 90:
        return profile
    if not profile.get("refresh_token"):
        raise RuntimeError("Sessão ChatGPT expirada. Execute 'horus chatgpt connect'.")
    data = _http_json(AUTH_BASE + "/api/accounts/oauth/token", {
        "grant_type": "refresh_token",
        "client_id": profile["client_id"],
        "refresh_token": profile["refresh_token"],
        "resource": RESOURCE,
    })
    scopes = str(data.get("scope", " ".join(profile.get("scopes", [])))).split()
    if REQUIRED_SCOPE not in scopes:
        raise RuntimeError("A renovação não manteve a permissão de uso do plano ChatGPT.")
    profile["access_token"] = data.get("access_token", "")
    profile["refresh_token"] = data.get("refresh_token", profile["refresh_token"])
    profile["id_token"] = data.get("id_token", profile.get("id_token", ""))
    profile["expires_at"] = int(time.time()) + int(data.get("expires_in", 3600))
    profile["scopes"] = scopes
    _save_profile(profile)
    return profile


def get_access_token():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    lock_path = CONFIG_DIR / "chatgpt-refresh.lock"
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        # Reload after acquiring the lock: another HORÚS process may have
        # already rotated and persisted the refresh token.
        profile = _refresh(_load_profile())
        if REQUIRED_SCOPE not in profile.get("scopes", []):
            raise RuntimeError("A conta não autorizou o uso do plano ChatGPT.")
        return profile["access_token"]
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def list_models():
    token = get_access_token()
    request = urllib.request.Request(API_BASE + "/models", headers={
        "Authorization": "Bearer " + token, "Accept": "application/json"
    })
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read(2_000_001).decode("utf-8"))
    except Exception as exc:
        raise RuntimeError(f"Não foi possível consultar modelos ChatGPT: {exc}") from exc
    models = [item for item in data.get("models", []) if item.get("visibility") == "list"]
    return [{"slug": item.get("slug"), "display_name": item.get("display_name", item.get("slug"))}
            for item in models if item.get("slug")]


def query(model: str, instructions: str, user_text: str, timeout: int = 90) -> str:
    token = get_access_token()
    payload = json.dumps({
        "model": model,
        "instructions": instructions,
        "input": user_text,
        "store": False,
        "stream": True,
    }).encode("utf-8")
    request = urllib.request.Request(API_BASE + "/responses", data=payload, headers={
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
    }, method="POST")
    chunks = []
    completed = False
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            for raw_line in response:
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                raw = line[5:].strip()
                if not raw or raw == "[DONE]":
                    continue
                try:
                    event = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                event_type = event.get("type")
                if event_type == "response.output_text.delta":
                    chunks.append(event.get("delta", ""))
                elif event_type == "response.completed":
                    completed = True
                elif event_type in {"response.failed", "response.incomplete", "error"}:
                    error = event.get("response", {}).get("error") or event.get("error") or {}
                    code = error.get("code", "unknown_error")
                    if code == "subscription_sharing_usage_limit_exceeded":
                        raise RuntimeError("Limite de uso do plano atingido. Consulte https://chatgpt.com/settings/usage")
                    if code == "subscription_sharing_user_not_eligible":
                        raise RuntimeError("Esta conta ou workspace não está elegível para uso do plano nesta integração.")
                    raise RuntimeError(f"Resposta ChatGPT não concluída: {code}")
    except urllib.error.HTTPError as exc:
        detail = exc.read(4096).decode("utf-8", errors="replace")
        raise RuntimeError(f"ChatGPT plan request falhou (HTTP {exc.code}): {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Falha de rede ao usar o plano ChatGPT: {exc.reason}") from exc
    if not completed:
        raise RuntimeError("Stream terminou sem response.completed; resultado não será aceito.")
    return "".join(chunks)


def status() -> int:
    try:
        profile = _load_profile()
        print("ChatGPT: conectado")
        print("Conta: " + (profile.get("email") or "conta conectada"))
        print("Uso do plano autorizado: " + ("sim" if REQUIRED_SCOPE in profile.get("scopes", []) else "não"))
        print("Token: " + ("renovável" if profile.get("refresh_token") else "sem refresh token"))
        return 0
    except (RuntimeError, OSError, ValueError) as exc:
        print("ChatGPT: desconectado (" + str(exc) + ")")
        return 1


def disconnect() -> int:
    try:
        profile = _load_profile()
        metadata = _oidc_metadata()
        endpoint = metadata.get("revocation_endpoint")
        if endpoint and profile.get("refresh_token"):
            body = urllib.parse.urlencode({
                "token": profile["refresh_token"],
                "token_type_hint": "refresh_token",
                "client_id": profile["client_id"],
            }).encode("utf-8")
            request = urllib.request.Request(endpoint, data=body, headers={
                "Content-Type": "application/x-www-form-urlencoded",
            }, method="POST")
            with urllib.request.urlopen(request, timeout=20) as response:
                if response.status != 200:
                    raise RuntimeError("Revogação remota não foi confirmada.")
        _keyring().delete_password(SERVICE, profile["subject"])
        marker = CONFIG_DIR / "chatgpt-active-profile"
        marker.unlink(missing_ok=True)
        print("Conta desconectada. Revogação remota solicitada quando disponível.")
        return 0
    except Exception as exc:
        print(f"Não foi possível confirmar a desconexão remota: {exc}")
        return 1


def main(action: str) -> int:
    if action == "connect":
        return connect()
    if action == "status":
        return status()
    if action == "disconnect":
        return disconnect()
    if action == "models":
        for item in list_models():
            print(f'{item["slug"]}\t{item["display_name"]}')
        return 0
    raise RuntimeError("Ação ChatGPT desconhecida.")
