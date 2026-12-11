from __future__ import annotations

import gzip
import hashlib
import json
import logging
import os
import re
import sqlite3
import sys
import traceback
from datetime import date, timedelta
from email.utils import formatdate, parsedate_to_datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.parse import parse_qs
import ipaddress

from financeiro.accounts import (
    archive_checking_account,
    create_checking_account,
    list_archived_checking_accounts,
    list_checking_accounts,
    restore_checking_account,
    update_checking_account,
)
from financeiro.app_metadata import APP_NAME, APP_VERSION, app_info
from financeiro.cockpit import cockpit_payload
from financeiro.cockpit import build_cockpit_summary
from financeiro.cockpit_notifications import build_cockpit_notifications, mark_informational_seen
from financeiro.open_debts import get_open_debts
from financeiro.loans import LoanError, archive_loan, create_loan, delete_loan, link_payment, list_loans, project_full_payoff, project_indexed_payment_plan, project_payment_plan, project_payoff_strategy, project_payoff_vs_cdi, update_loan
from financeiro.revolving_loans import (RevolvingLoanError, close_revolving_loan_with_conn,
    create_revolving_loan_with_conn, list_revolving_loans, simulate_revolving_repayment,
    update_revolving_loan_with_conn)
from financeiro.operation_logs import create_operation_log_with_conn
from financeiro.global_search import GlobalSearchError, search_global
from financeiro.reports import build_statement_report, build_evolution_presentation, build_report_overview
from financeiro.auth import (
    AuthError,
    clear_user_launches,
    create_public_user,
    create_session,
    delete_user_account,
    get_current_user,
    login_user,
    logout_session,
    request_password_reset,
    reset_password,
    update_user_email,
    update_user_password,
    verify_current_password,
)
from financeiro.balance_projections import build_balance_projection, build_currency_totals_for_user
from financeiro.backup_service import run_scheduled_backup_if_due
from financeiro.backup_coordination import INSTALLATION_ACCESS_GATE
from financeiro.backup_service import (
    BackupError,
    create_backup,
    restore_validated_package,
    validate_restore_package,
)
from financeiro.backup_settings import (
    BackupSettingsError,
    get_backup_settings,
    load_remembered_password,
    require_backup_manager,
    save_backup_settings,
    user_can_manage_backups,
)
from financeiro.calendar import get_cockpit_calendar
from financeiro.categories import (
    create_category,
    create_subcategory,
    create_tag,
    delete_category,
    delete_subcategory,
    delete_tag,
    list_categories,
    list_tags,
    update_category,
    update_subcategory,
    update_tag,
    get_category_evolution,
)
from financeiro.classification_suggestions import get_classification_suggestion
from financeiro.consultor import (
    ConsultorError,
    delete_complementary_profile,
    delete_consultor_history,
    execute_consultor_analysis,
    prepare_local_analysis,
    complete_local_analysis,
    get_complementary_profile,
    get_consultor_settings,
    list_analysis_cards,
    list_consultor_history,
    save_complementary_profile,
    save_consultor_settings,
)
from financeiro.credit_cards import (
    archive_credit_card,
    create_credit_card,
    create_credit_card_transaction,
    delete_credit_card_transaction,
    fetch_card_transaction,
    format_card_transaction,
    list_archived_credit_cards,
    list_credit_card_invoice,
    list_credit_card_payments,
    list_credit_card_transactions,
    list_credit_cards,
    move_credit_card_transaction_invoice,
    pay_credit_card_invoice,
    restore_credit_card,
    set_credit_card_transaction_reconciled,
    update_credit_card_transaction,
    update_credit_card,
)
from financeiro.database import DB_PATH, begin_immediate, get_connection, initialize_database
from financeiro.market_calendar import refresh_anbima_calendar_if_due
from financeiro.ai_summary import ai_summary_enabled, generate_ai_summary, prepare_local_summary
from financeiro.ai_execution import AIExecutionError, get_ai_execution_settings, save_ai_execution_settings
from financeiro.financial_health import (
    FinancialHealthError,
    calculate_financial_health_score,
    calculate_financial_health_score_history,
)
from financeiro.financial_goals import (
    FinancialGoalError,
    archive_financial_goal,
    available_funding_sources,
    create_financial_goal,
    create_goal_movement,
    emergency_reserve_summary,
    financial_goals_overview,
    link_goal_funding_source,
    list_financial_goals,
    list_goal_funding_sources,
    list_goal_movements,
    reset_annual_provision,
    unlink_goal_funding_source,
    update_financial_goal,
)
from financeiro.imports import (
    check_import_duplicates,
    import_legacy_transactions,
    import_system_template,
    preview_legacy_transactions,
    preview_system_template,
    system_import_template,
)
from financeiro.http_routes import dispatch_route
from financeiro.operation_logs import create_operation_log, get_operation_log, list_operation_logs
from financeiro.portfolio import close_position, create_opening_position, current_portfolio_positions, delete_opening_position, delete_position_value_override, fetch_fund_quote_for_user, get_portfolio, get_portfolio_events, get_portfolio_returns, redeem_position, save_allocation_goals, update_opening_position, update_position_value_override
from financeiro.portfolio import PortfolioError
from financeiro.reports import build_tag_report
from financeiro.secure_config import (
    SecureConfigError,
    ai_settings_status,
    email_config_status,
    mais_retorno_config_status,
    save_ai_settings,
    save_email_config,
    save_mais_retorno_settings,
)
from financeiro.exchange_rates import calculate_exchange_preview
from financeiro.simulations import simulate_butterfly_effect
from financeiro.trends import TrendsError, calculate_trends
from financeiro.spending_limits import (
    create_spending_limit,
    delete_spending_limit,
    list_spending_limits,
    list_spending_limits_with_consumption,
    update_spending_limit,
)
from financeiro.transactions import (
    create_transaction,
    delete_transaction,
    fetch_transaction,
    format_transaction,
    get_exchange_rate_to_brl,
    list_transactions,
    set_transaction_reconciled,
    update_transaction,
)
from financeiro.version_check import latest_version_info

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
WEB_ROOT = ROOT / "web"
HOST = os.environ.get("APP_HOST", "127.0.0.1")
PORT = int(os.environ.get("APP_PORT", "8010"))
PUBLIC_URL = os.environ.get("APP_URL", f"http://sistema-financeiro.localhost:{PORT}")
LOCAL_ALLOWED_HOSTS = frozenset({"sistema-financeiro.localhost", "localhost", "127.0.0.1"})
# spec: distribuicao/distribuição v2.11 — critérios 3, 18 e 24
# Non-local hosts/origins belong to the operator's runtime configuration. Keeping
# only the local defaults prevents a packaged copy from inheriting another LAN.
DEFAULT_ALLOWED_HOSTS = frozenset()
DEFAULT_ALLOWED_ORIGINS = frozenset()
MAX_JSON_BODY_BYTES = 1 * 1024 * 1024
GZIP_MIN_BYTES = 1024
SESSION_COOKIE_MAX_AGE_SECONDS = 30 * 24 * 60 * 60
SECURITY_HEADERS = {
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Embedder-Policy": "require-corp",
    "Content-Security-Policy": (
        "default-src 'self'; "
        # spec: seguranca/seguranca-autenticacao v1.8 — critério de WebAssembly local
        # WebLLM compila o runtime WASM no navegador; esta exceção não habilita eval JavaScript.
        "script-src 'self' 'wasm-unsafe-eval' https://cdnjs.buymeacoffee.com; worker-src 'self' blob:; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: blob: https://cdn.buymeacoffee.com; "
        "font-src 'self' data:; "
        "connect-src 'self' https://huggingface.co https://*.hf.co https://raw.githubusercontent.com; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'; "
        "object-src 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}
LOGGER = logging.getLogger("sistema_financeiro")

_STATIC_FILE_INDEXES: dict[str, dict[str, Path]] = {}
_STATIC_CONTENT_TYPES = {
    ".css": "text/css; charset=utf-8",
    ".csv": "text/csv; charset=utf-8",
    ".gif": "image/gif",
    ".html": "text/html; charset=utf-8",
    ".ico": "image/x-icon",
    ".jpeg": "image/jpeg",
    ".jpg": "image/jpeg",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".txt": "text/plain; charset=utf-8",
    ".wasm": "application/wasm",
    ".webp": "image/webp",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
}


def _static_file_index() -> dict[str, Path]:
    """Return the trusted URL-to-file map for the packaged web root."""
    web_root = WEB_ROOT.resolve()
    cache_key = str(web_root)
    cached = _STATIC_FILE_INDEXES.get(cache_key)
    if cached is not None:
        return cached

    index: dict[str, Path] = {}
    for candidate in web_root.rglob("*"):
        try:
            resolved = candidate.resolve(strict=True)
        except OSError:
            continue
        if resolved.is_file() and resolved.is_relative_to(web_root):
            index[resolved.relative_to(web_root).as_posix()] = resolved
    if "index.html" in index:
        index[""] = index["index.html"]
    _STATIC_FILE_INDEXES[cache_key] = index
    return index


def _static_request_path(request_target: str) -> tuple[str, str] | None:
    """Decode a request path without turning it into a filesystem path."""
    path = unquote(urlsplit(request_target).path)
    if any(ord(character) < 32 or ord(character) == 127 for character in path):
        return None
    relative = path.lstrip("/")
    if any(segment == ".." for segment in relative.split("/")):
        return None
    return path, relative


def normalize_netloc(value: str) -> str:
    parsed = urlsplit(f"//{value.strip().lower()}")
    host = (parsed.hostname or "").rstrip(".")
    if not host:
        return ""
    try:
        port = parsed.port
    except ValueError:
        return ""
    if port is None:
        return host
    return f"{host}:{port}"


def csv_env_values(name: str) -> list[str]:
    return [value.strip() for value in os.environ.get(name, "").split(",") if value.strip()]


def host_variants(value: str) -> set[str]:
    normalized = normalize_netloc(value)
    if not normalized:
        return set()
    if ":" in normalized:
        return {normalized}
    return {normalized, f"{normalized}:{PORT}"}


def normalize_origin(value: str) -> str:
    candidate = value.strip()
    if not candidate:
        return ""
    if "://" not in candidate:
        candidate = f"http://{candidate}"
    parsed = urlsplit(candidate)
    if not parsed.scheme or not parsed.netloc:
        return ""
    netloc = normalize_netloc(parsed.netloc)
    if not netloc:
        return ""
    if ":" not in netloc:
        netloc = f"{netloc}:{PORT}"
    return f"{parsed.scheme.lower()}://{netloc}"


def public_url_origin() -> str:
    public_url = urlsplit(PUBLIC_URL)
    if not public_url.scheme or not public_url.netloc:
        return ""
    return f"{public_url.scheme.lower()}://{normalize_netloc(public_url.netloc)}"


def allowed_host_values() -> set[str]:
    hosts = {f"{host}:{PORT}" for host in LOCAL_ALLOWED_HOSTS}
    for value in DEFAULT_ALLOWED_HOSTS:
        hosts.update(host_variants(value))
    for value in csv_env_values("APP_ALLOWED_HOSTS"):
        hosts.update(host_variants(value))
    public_host = normalize_netloc(urlsplit(PUBLIC_URL).netloc)
    if public_host:
        hosts.update(host_variants(public_host))
    return hosts


def allowed_origin_values() -> set[str]:
    origins = {f"http://{host}:{PORT}" for host in LOCAL_ALLOWED_HOSTS}
    origins.update(DEFAULT_ALLOWED_ORIGINS)
    for value in csv_env_values("APP_ALLOWED_ORIGINS"):
        origin = normalize_origin(value)
        if origin:
            origins.add(origin)
    public_origin = public_url_origin()
    if public_origin:
        origins.add(public_origin)
    return origins


class AppHandler(BaseHTTPRequestHandler):
    server_version = f"{APP_NAME.replace(' ', '')}/{APP_VERSION}"

    def do_GET(self) -> None:
        with INSTALLATION_ACCESS_GATE.shared():
            path = self.route_path()
            if path == "/api/simulations/butterfly-effect":
                self.send_json({"error": "Metodo nao permitido."}, HTTPStatus.METHOD_NOT_ALLOWED)
                return
            if dispatch_route(self, "GET", path):
                return
            self.serve_static()

    def do_POST(self) -> None:
        path = self.route_path()
        access = (
            INSTALLATION_ACCESS_GATE.exclusive()
            if path == "/api/backup/restore"
            else INSTALLATION_ACCESS_GATE.shared()
        )
        with access:
            if not self.validate_mutation_source():
                return
            if dispatch_route(self, "POST", path):
                return
            self.send_json({"error": "Rota nao encontrada."}, HTTPStatus.NOT_FOUND)

    def do_PUT(self) -> None:
        with INSTALLATION_ACCESS_GATE.shared():
            if not self.validate_mutation_source():
                return
            path = self.route_path()
            if dispatch_route(self, "PUT", path):
                return
            self.send_json({"error": "Rota nao encontrada."}, HTTPStatus.NOT_FOUND)

    def do_DELETE(self) -> None:
        with INSTALLATION_ACCESS_GATE.shared():
            if not self.validate_mutation_source():
                return
            path = self.route_path()
            if dispatch_route(self, "DELETE", path):
                return
            self.send_json({"error": "Rota nao encontrada."}, HTTPStatus.NOT_FOUND)

    def route_path(self) -> str:
        path = urlsplit(self.path).path
        if path != "/":
            path = path.rstrip("/")
        return path

    def handle_me(self) -> None:
        user = self.require_user(allow_anonymous=True)
        self.send_json({"user": user})

    def handle_register(self) -> None:
        data = self.read_json()
        user = create_public_user(
            data.get("name", ""),
            data.get("email", ""),
            data.get("password", ""),
            source_key=self.client_source_key(),
        )
        token = create_session(user["id"])
        self.send_json({"user": user}, headers=self.session_cookie(token), status=HTTPStatus.CREATED)

    def handle_login(self) -> None:
        data = self.read_json()
        user = login_user(data.get("email", ""), data.get("password", ""), source_key=self.client_source_key())
        token = create_session(user["id"])
        self.send_json({"user": user}, headers=self.session_cookie(token))

    def handle_logout(self) -> None:
        token = self.get_cookie("session")
        if token:
            logout_session(token)
        self.send_json({"ok": True}, headers={"Set-Cookie": self.expired_session_cookie()})

    def handle_password_reset_request(self) -> None:
        data = self.read_json()
        result = request_password_reset(data.get("email", ""), source_key=self.client_source_key())
        self.send_json(result)

    def handle_password_reset_confirm(self) -> None:
        data = self.read_json()
        reset_password(data.get("token", ""), data.get("new_password", ""), source_key=self.client_source_key())
        self.send_json({"ok": True})

    def handle_update_email(self) -> None:
        user = self.require_user()
        data = self.read_json()
        updated = update_user_email(user["id"], data.get("email", ""), data.get("current_password", ""))
        self.record_operation(user["id"], "user_admin", "update", "user", "Email do usuario alterado", updated["id"])
        self.send_json({"user": updated})

    def handle_update_password(self) -> None:
        user = self.require_user()
        data = self.read_json()
        update_user_password(user["id"], data.get("current_password", ""), data.get("new_password", ""))
        self.record_operation(user["id"], "user_admin", "update", "user", "Senha do usuario alterada", user["id"])
        self.send_json({"ok": True}, headers={"Set-Cookie": self.expired_session_cookie()})

    def handle_delete_user(self) -> None:
        user = self.require_user()
        data = self.read_json()
        self.record_operation(user["id"], "user_admin", "delete", "user", "Usuario excluido", user["id"])
        delete_user_account(user["id"], data.get("current_password", ""))
        self.send_json({"ok": True}, headers={"Set-Cookie": self.expired_session_cookie()})

    def handle_clear_launches(self) -> None:
        user = self.require_user()
        data = self.read_json()
        clear_user_launches(user["id"], data.get("current_password", ""))
        self.record_operation(user["id"], "user_admin", "clear", "user", "Lancamentos do usuario limpos", user["id"])
        self.send_json({"ok": True})

    def handle_email_config_status(self) -> None:
        user = self.require_user()
        self.send_json(email_config_status(user["id"]))

    def handle_save_email_config(self) -> None:
        user = self.require_user()
        data = self.read_json()
        try:
            self.send_json(save_email_config(user["id"], data))
        except SecureConfigError as exc:
            raise ApiError(str(exc) or "Configuracao de email invalida.") from exc

    def handle_app_info(self) -> None:
        self.send_json(app_info())

    def handle_latest_version(self) -> None:
        # spec: alerta-nova-versao v1.3 — critérios 1, 2, 3, 6 e 7
        query = parse_qs(urlsplit(self.path).query)
        force = query.get("force", [""])[0].strip().lower() in {"1", "true", "yes", "on"}
        self.send_json(latest_version_info(force=force))

    def handle_list_accounts(self) -> None:
        user = self.require_user()
        if "status=archived" in self.path.split("?", 1)[-1]:
            accounts = list_archived_checking_accounts(user["id"])
        else:
            accounts = list_checking_accounts(user["id"])
        self.send_json({"accounts": accounts})

    def handle_list_credit_cards(self) -> None:
        user = self.require_user()
        if "status=archived" in self.path.split("?", 1)[-1]:
            cards = list_archived_credit_cards(user["id"])
        else:
            cards = list_credit_cards(user["id"])
        self.send_json({"cards": cards})

    def handle_list_credit_card_invoice(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        card_id = (query.get("card_id") or [""])[0]
        month = (query.get("month") or [""])[0]
        self.send_json(list_credit_card_invoice(user["id"], card_id, month))

    def handle_list_credit_card_transactions(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        month = (query.get("month") or [None])[0]
        limit, offset = self.pagination_params()
        transactions = list_credit_card_transactions(
            user["id"], invoice_month=month, limit=limit + 1, offset=offset,
        )
        self.send_json(
            {
                "transactions": transactions[:limit],
                "limit": limit,
                "offset": offset,
                "has_more": len(transactions) > limit,
            }
        )

    def handle_list_credit_card_payments(self) -> None:
        user = self.require_user()
        limit, offset = self.pagination_params()
        payments = list_credit_card_payments(user["id"], limit=limit + 1, offset=offset)
        self.send_json(
            {
                "payments": payments[:limit],
                "limit": limit,
                "offset": offset,
                "has_more": len(payments) > limit,
            }
        )

    def handle_list_transactions(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        month = (query.get("month") or [None])[0]
        account_id = (query.get("account_id") or [None])[0]
        try:
            normalized_account_id = int(account_id) if account_id else None
        except ValueError as exc:
            raise ApiError("Conta invalida.") from exc
        limit, offset = self.pagination_params()
        transactions = list_transactions(
            user["id"],
            month=month,
            account_id=normalized_account_id,
            limit=limit + 1,
            offset=offset,
        )
        self.send_json(
            {
                "transactions": transactions[:limit],
                "limit": limit,
                "offset": offset,
                "has_more": len(transactions) > limit,
            }
        )

    def handle_balance_projection(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        month = (query.get("month") or [date.today().strftime("%Y-%m")])[0]
        account_id = (query.get("account_id") or [None])[0]
        try:
            normalized_account_id = int(account_id) if account_id else None
            date.fromisoformat(f"{month}-01")
        except (TypeError, ValueError) as exc:
            raise ApiError("Periodo ou conta invalidos.") from exc
        self.send_json(build_balance_projection(
            accounts=list_checking_accounts(user["id"]),
            transactions=list_transactions(user["id"]),
            cards=list_credit_cards(user["id"]),
            card_transactions=list_credit_card_transactions(user["id"]),
            card_payments=list_credit_card_payments(user["id"]),
            month=month,
            account_id=normalized_account_id,
        ))

    def handle_cockpit(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        month = (query.get("month") or [date.today().strftime("%Y-%m")])[0]
        try:
            payload = build_cockpit_summary(user["id"], month)
        except ValueError as exc:
            raise ApiError(str(exc), HTTPStatus.BAD_REQUEST) from None
        payload["currency_totals"] = build_currency_totals_for_user(user["id"], month)
        payload["open_debts"] = get_open_debts(user["id"], month)
        self.send_json(payload)

    def handle_open_debts(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        try:
            result = get_open_debts(user['id'], **{key: query[key][0] for key in ('month', 'account_ids', 'card_ids', 'currency') if key in query})
        except ValueError as exc:
            raise ApiError(str(exc), HTTPStatus.BAD_REQUEST) from None
        self.send_json(result)

    def handle_statement_report(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        try:
            result = build_statement_report(user['id'], **{
                key: query[key][0] for key in ('month', 'account_ids', 'card_ids', 'currency') if key in query
            })
        except ValueError as exc:
            raise ApiError(str(exc), HTTPStatus.BAD_REQUEST) from None
        self.send_json(result)

    def handle_cockpit_calendar(self) -> None:
        # spec: cockpit-calendario v0.9 — critérios 17 e 18
        if not self.validate_read_source():
            return
        user = self.require_user()
        payload = get_cockpit_calendar(user["id"])
        payload["ia_ativa"] = ai_summary_enabled(user["id"])
        self.send_json(payload)

    def handle_cockpit_notifications(self) -> None:
        # spec: cockpit/alertas-cockpit v1.13 — critérios 5, 6, 10 e 11
        if not self.validate_read_source():
            return
        user = self.require_user()
        try:
            today = date.today()
            week_start = today - timedelta(days=today.weekday())
            portfolio_events = get_portfolio_events(user["id"], start_date=week_start).get("events") or []
        except PortfolioError:
            portfolio_events = []
        self.send_json(build_cockpit_notifications(user["id"], portfolio_events=portfolio_events))

    def handle_mark_cockpit_notifications_seen(self) -> None:
        # spec: cockpit/alertas-cockpit v1.13 — critérios 6 e 11
        user = self.require_user()
        payload = self.read_json()
        notification_ids = payload.get("notification_ids") if isinstance(payload, dict) else None
        if not isinstance(notification_ids, list):
            raise ApiError("Lista de notificações inválida.", HTTPStatus.BAD_REQUEST)
        try:
            marked_count = mark_informational_seen(user["id"], notification_ids)
        except ValueError as exc:
            raise ApiError(str(exc), HTTPStatus.BAD_REQUEST) from None
        self.send_json({"status": "ok", "marked_count": marked_count})

    def handle_financial_health_score(self) -> None:
        # spec: score-saude-financeira v3.6 — critério 15
        if not self.validate_read_source():
            return
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        month = (query.get("month") or [date.today().strftime("%Y-%m")])[0]
        try:
            # Otimização: calcula o portfólio uma única vez por requisição.
            positions = current_portfolio_positions(user["id"], force_refresh=False)
            self.send_json(calculate_financial_health_score(user["id"], month, portfolio_positions=positions))
        except FinancialHealthError as exc:
            self.send_json({"error": exc.message}, exc.status)

    def handle_financial_health_score_history(self) -> None:
        # spec: score-saude-financeira v3.6 — critérios 16 e 17
        if not self.validate_read_source():
            return
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        months = (query.get("months") or [None])[0]
        try:
            # Otimização: calcula o portfólio uma única vez por requisição.
            positions = current_portfolio_positions(user["id"], force_refresh=False)
            self.send_json({"history": calculate_financial_health_score_history(user["id"], months, portfolio_positions=positions)})
        except FinancialHealthError as exc:
            self.send_json({"error": exc.message}, exc.status)

    def handle_financial_health_trends(self) -> None:
        # spec: tendencias-saude-financeira v2.26 — critérios 1, 3, 4, 5, 6, 7, 13, 17, 25, 26, 27 e 28
        if not self.validate_read_source():
            return
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        month = (query.get("month") or [date.today().strftime("%Y-%m")])[0]
        try:
            payload = calculate_trends(user["id"], month)
            execution = get_ai_execution_settings(user["id"])
            payload["ia_ativa"] = ai_summary_enabled(user["id"])
            payload["ia_execution"] = execution
            self.send_json(payload)
        except TrendsError as exc:
            self.send_json({"error": exc.message}, exc.status)

    def handle_ai_settings_status(self) -> None:
        # spec: tendencias-saude-financeira v2.26 — critérios 17, 18 e 19
        if not self.validate_read_source():
            return
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        provider = (query.get("provider") or [None])[0]
        self.send_json(ai_settings_status(user["id"], provider=provider))

    def handle_save_ai_settings(self) -> None:
        # spec: tendencias-saude-financeira v2.26 — critérios 17, 18, 19, 21, 23, 27 e 28
        user = self.require_user()
        data = self.read_json()
        try:
            self.send_json(save_ai_settings(user["id"], data))
        except SecureConfigError as exc:
            self.send_json({"error": str(exc) or "Configuracao de IA invalida."}, HTTPStatus.BAD_REQUEST)

    def handle_ai_execution_settings(self) -> None:
        if not self.validate_read_source():
            return
        self.send_json(get_ai_execution_settings(self.require_user()["id"]))

    def handle_save_ai_execution_settings(self) -> None:
        user = self.require_user()
        try:
            self.send_json(save_ai_execution_settings(user["id"], self.read_json()))
        except AIExecutionError as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def handle_mais_retorno_config_status(self) -> None:
        # spec: preferencias-abas v0.8 — critérios 6 e 8
        if not self.validate_read_source():
            return
        user = self.require_user()
        self.send_json(mais_retorno_config_status(user["id"]))

    def handle_save_mais_retorno_config(self) -> None:
        # spec: preferencias-abas v0.8 — critérios 6, 7, 8 e 13
        user = self.require_user()
        data = self.read_json()
        try:
            self.send_json(save_mais_retorno_settings(user["id"], data))
        except SecureConfigError as exc:
            self.send_json({"error": str(exc) or "Configuracao da Mais Retorno invalida."}, HTTPStatus.BAD_REQUEST)

    def handle_backup_settings(self) -> None:
        if not self.validate_read_source():
            return
        user = self.require_user()
        self.send_json({**get_backup_settings(), "can_manage": user_can_manage_backups(user["id"])})

    def handle_save_backup_settings(self) -> None:
        user = self.require_user()
        try:
            result = save_backup_settings(user["id"], self.read_json())
            self.record_operation(
                user["id"], "backup", "update", "backup_policy",
                "Politica de backup da instalacao atualizada.",
            )
            self.send_json({**result, "can_manage": True})
        except BackupSettingsError as exc:
            status = HTTPStatus.FORBIDDEN if not user_can_manage_backups(user["id"]) else HTTPStatus.BAD_REQUEST
            self.send_json({"error": str(exc)}, status)

    def handle_run_backup(self) -> None:
        user = self.require_user()
        try:
            require_backup_manager(user["id"])
            data = self.read_json()
            password = str(data.get("password") or "") or load_remembered_password()
            result = create_backup(password)
            self.record_operation(
                user["id"], "backup", "create", "backup_package",
                f"Backup completo gerado: {result['package_filename']}.",
            )
            self.send_json(result)
        except BackupSettingsError as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.FORBIDDEN)
        except BackupError as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def handle_validate_backup_restore(self) -> None:
        user = self.require_user()
        data = self.read_json()
        try:
            self.send_json(validate_restore_package(user["id"], data.get("package_path"), str(data.get("password") or "")))
        except BackupSettingsError as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.FORBIDDEN)
        except BackupError as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def handle_restore_backup(self) -> None:
        user = self.require_user()
        data = self.read_json()
        try:
            self.send_json(restore_validated_package(
                user["id"], data.get("confirmation_token"), str(data.get("password") or "")
            ))
        except BackupSettingsError as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.FORBIDDEN)
        except BackupError as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def handle_ai_summary(self) -> None:
        # spec: tendencias-saude-financeira v2.26 — critérios 12, 13, 14, 16 e 17
        user = self.require_user()
        data = self.read_json()
        month = data.get("month") or date.today().strftime("%Y-%m")
        try:
            trends = calculate_trends(user["id"], month)
        except TrendsError as exc:
            self.send_json({"error": exc.message}, exc.status)
            return
        summary = generate_ai_summary(user["id"], trends)
        self.send_json({
            "resumo_ia": summary,
            "resumo_local": trends["resumo_local"],
            "ia_usada": summary is not None,
            "ia_origem": "remota" if summary is not None else "deterministica",
        })

    def handle_prepare_local_ai_summary(self) -> None:
        user = self.require_user()
        data = self.read_json()
        month = data.get("month") or date.today().strftime("%Y-%m")
        try:
            self.send_json(prepare_local_summary(user["id"], calculate_trends(user["id"], month)))
        except TrendsError as exc:
            self.send_json({"error": exc.message}, exc.status)

    def handle_consultor_config(self) -> None:
        # spec: consultor/consultor v2.13 - criterios 1, 2, 3, 25, 26 e 32
        if not self.validate_read_source():
            return
        user = self.require_user()
        payload = get_consultor_settings(user["id"])
        payload["cards"] = list_analysis_cards()
        self.send_json(payload)

    def handle_save_consultor_config(self) -> None:
        # spec: consultor/consultor v2.13 - criterios 1, 2, 3, 25, 26 e 32
        user = self.require_user()
        try:
            self.send_json(save_consultor_settings(user["id"], self.read_json()))
        except ConsultorError as exc:
            self.send_consultor_error(exc)

    def handle_consultor_complementary_profile(self) -> None:
        # spec: consultor/consultor v2.13 - criterios 22, 23, 24, 25 e 33
        if not self.validate_read_source():
            return
        user = self.require_user()
        self.send_json(get_complementary_profile(user["id"]))

    def handle_save_consultor_complementary_profile(self) -> None:
        # spec: consultor/consultor v2.13 - criterios 22, 23, 24, 25 e 33
        user = self.require_user()
        try:
            self.send_json(save_complementary_profile(user["id"], self.read_json()))
        except ConsultorError as exc:
            self.send_consultor_error(exc)

    def handle_delete_consultor_complementary_profile(self) -> None:
        # spec: consultor/consultor v2.13 - criterios 22, 23, 24, 25 e 33
        user = self.require_user()
        self.send_json({"deleted": delete_complementary_profile(user["id"])})

    def handle_consultor_analyze(self) -> None:
        # spec: consultor/consultor v2.13 - criterios 7, 10, 13, 27, 29, 30, 31 e 34
        user = self.require_user()
        data = self.read_json()
        failure_stage = "portfolio_positions"
        try:
            # Otimização: calcula o portfólio uma única vez por requisição.
            positions = current_portfolio_positions(user["id"], force_refresh=False)
            failure_stage = "consultor_execution"
            result = execute_consultor_analysis(
                user["id"],
                data.get("analysis_id"),
                month=data.get("month"),
                period_window=data.get("period_window"),
                portfolio_positions=positions,
            )
            failure_stage = "response_serialization"
            self.send_json(result, status=HTTPStatus.CREATED)
        except ConsultorError as exc:
            self.send_consultor_error(exc)
        except Exception as exc:
            # spec: consultor/consultor v2.13 — falha remota não expõe detalhes internos
            # O contexto e a configuração segura podem falhar antes do adaptador do provedor.
            # Registra-se estágio e locais dos frames, nunca mensagem, prompt ou dados do usuário.
            traceback_locations = " > ".join(
                f"{Path(frame.filename).name}:{frame.lineno}:{frame.name}"
                for frame in traceback.extract_tb(exc.__traceback__)[-8:]
            )
            LOGGER.error(
                "consultor analysis failed route=%s stage=%s error_type=%s traceback=%s",
                urlsplit(self.path).path,
                failure_stage,
                type(exc).__name__,
                traceback_locations,
            )
            self.send_consultor_error(ConsultorError("O Consultor esta indisponivel no momento."))

    def handle_prepare_local_consultor_analysis(self) -> None:
        user = self.require_user()
        data = self.read_json()
        try:
            positions = current_portfolio_positions(user["id"], force_refresh=False)
            self.send_json(prepare_local_analysis(user["id"], data.get("analysis_id"),
                period_window=data.get("period_window"), portfolio_positions=positions))
        except ConsultorError as exc:
            self.send_consultor_error(exc)

    def handle_complete_local_consultor_analysis(self) -> None:
        user = self.require_user()
        data = self.read_json()
        try:
            self.send_json(complete_local_analysis(user["id"], data.get("analysis_id"), data.get("output"),
                period_window=data.get("period_window")), status=HTTPStatus.CREATED)
        except ConsultorError as exc:
            self.send_consultor_error(exc)

    def handle_consultor_history(self) -> None:
        # spec: consultor/consultor v2.13 - criterios 16, 17 e 30
        if not self.validate_read_source():
            return
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        try:
            limit = int((query.get("limit") or ["50"])[0])
        except ValueError:
            limit = 50
        self.send_json({"history": list_consultor_history(user["id"], limit=limit)})

    def handle_delete_consultor_history(self) -> None:
        # spec: consultor/consultor v2.13 - criterios 16, 17 e 30
        user = self.require_user()
        self.send_json({"deleted": delete_consultor_history(user["id"])})

    def send_consultor_error(self, exc: ConsultorError) -> None:
        message = str(exc) or "O Consultor esta indisponivel no momento."
        status = HTTPStatus.BAD_REQUEST
        if "Limite diario" in message or "Tente novamente" in message:
            status = HTTPStatus.TOO_MANY_REQUESTS
        elif "indisponivel" in message:
            status = HTTPStatus.SERVICE_UNAVAILABLE
        self.send_json({"error": message}, status)

    def handle_exchange_rate(self) -> None:
        self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        currency = (query.get("currency") or ["BRL"])[0]
        transaction_date = (query.get("date") or [None])[0]
        target_currency = (query.get("target_currency") or ["BRL"])[0]
        amount = (query.get("amount") or [None])[0]
        transfer_rate = (query.get("transfer_rate") or [None])[0]
        if target_currency.upper() == "BRL" and amount is None and transfer_rate is None:
            rate = get_exchange_rate_to_brl(currency, transaction_date)
            self.send_json({"currency": currency.upper(), "date": transaction_date, "rate": f"{rate:.6f}"})
            return
        self.send_json(calculate_exchange_preview(currency, target_currency, transaction_date, amount, transfer_rate))

    def handle_classification_suggestion(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        description = (query.get("description") or [""])[0]
        group_type = (query.get("group_type") or [""])[0]
        source = (query.get("source") or [None])[0]
        source_id = (query.get("source_id") or [None])[0]
        self.send_json(get_classification_suggestion(user["id"], description, group_type, source, source_id))

    def handle_list_categories(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        group_type = (query.get("group") or [None])[0]
        self.send_json({"categories": list_categories(user["id"], group_type)})

    def handle_tag_report(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        month = (query.get("month") or [None])[0]
        self.send_json(build_tag_report(user["id"], month))

    def handle_report_overview(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        month = (query.get("month") or [date.today().strftime("%Y-%m")])[0]
        try:
            self.send_json(build_report_overview(user["id"], month))
        except ValueError as exc:
            raise ApiError(str(exc), HTTPStatus.BAD_REQUEST) from None

    def handle_category_evolution(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        category_id_str = (query.get("category_id") or [""])[0]
        subcategory_id_str = (query.get("subcategory_id") or [""])[0]
        period = (query.get("period") or ["12m"])[0]

        if not category_id_str.isdigit():
            self.send_error(HTTPStatus.BAD_REQUEST, "ID da categoria invalido.")
            return

        category_id = int(category_id_str)
        # subcategory_id: integer for specific subcategory, "null" for no subcategory (NULL), None for no filter
        if subcategory_id_str.lower() in ("null", "none", "-1"):
            subcategory_id = "null"
        elif subcategory_id_str.isdigit():
            subcategory_id = int(subcategory_id_str)
        else:
            subcategory_id = None

        evolution = get_category_evolution(user["id"], category_id, subcategory_id, period)
        self.send_json(build_evolution_presentation(evolution))

    def handle_list_tags(self) -> None:
        user = self.require_user()
        self.send_json({"tags": list_tags(user["id"])})

    def handle_list_spending_limits(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        month = (query.get("month") or [None])[0]
        self.send_json({"limits": list_spending_limits_with_consumption(user["id"], month)})

    def handle_list_financial_goals(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        include_archived = (query.get("include_archived") or [""])[0].lower() in {"1", "true", "yes", "sim"}
        self.send_json({"goals": list_financial_goals(user["id"], include_archived=include_archived)})

    def handle_list_loans(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        include_archived = (query.get("include_archived") or [""])[0].lower() in {"1", "true", "yes", "sim"}
        self.send_json({"loans": list_loans(user["id"], include_archived=include_archived)})

    def handle_list_revolving_loans(self) -> None:
        user = self.require_user()
        self.send_json({"revolving_loans": list_revolving_loans(user["id"])})

    def handle_simulate_revolving_loan(self) -> None:
        user = self.require_user()
        try:
            from financeiro.accounts import money_to_cents
            data = self.read_json()
            loan_id = int(data.get("revolving_loan_id") or 0)
            loan = next((item for item in list_revolving_loans(user["id"])
                         if int(item["id"]) == loan_id and item["status"] == "active"), None)
            if not loan:
                raise RevolvingLoanError("Dívida rotativa ativa não encontrada.", HTTPStatus.NOT_FOUND)
            price_principal = str(data.get("price_principal") or "").strip()
            price_rate = str(data.get("price_rate_percent") or "").strip()
            price_term = str(data.get("price_installments") or "").strip()
            result = simulate_revolving_repayment(
                loan,
                money_to_cents(data.get("monthly_payment")),
                str(data.get("first_payment_date") or ""),
                money_to_cents(data.get("extraordinary_payment") or 0),
                str(data.get("extraordinary_payment_date") or "") or None,
                money_to_cents(price_principal) if price_principal else None,
                round(float(price_rate.replace(",", ".")) * 10_000) if price_rate else None,
                int(price_term) if price_term else None,
            )
        except RevolvingLoanError as exc:
            self.send_json({"error": str(exc)}, exc.status)
            return
        except (TypeError, ValueError, OverflowError):
            self.send_json({"error": "Confira pagamentos, datas e condições da proposta Price."}, HTTPStatus.BAD_REQUEST)
            return
        self.send_json({"result": result})

    def handle_create_revolving_loan(self) -> None:
        user = self.require_user()
        try:
            data = self.read_json()
            with get_connection() as conn:
                begin_immediate(conn)
                loan = create_revolving_loan_with_conn(conn, user["id"], data)
                create_operation_log_with_conn(
                    conn, user["id"], module="loans", operation_type="create",
                    entity_type="revolving_loan", description="Dívida rotativa cadastrada para monitoramento",
                    entity_id=loan["id"], metadata={"currency": loan["currency"], "debt_type": loan["debt_type"]},
                )
        except RevolvingLoanError as exc:
            self.send_json({"error": str(exc)}, exc.status)
            return
        self.send_json({"revolving_loan": loan}, status=HTTPStatus.CREATED)

    def handle_update_revolving_loan(self) -> None:
        user = self.require_user()
        try:
            loan_id = int(self.route_path().split("/")[-1])
            data = self.read_json()
            with get_connection() as conn:
                begin_immediate(conn)
                loan = update_revolving_loan_with_conn(conn, user["id"], loan_id, data)
                create_operation_log_with_conn(
                    conn, user["id"], module="loans", operation_type="update",
                    entity_type="revolving_loan", description="Premissas de dívida rotativa revisadas",
                    entity_id=loan_id, metadata={"currency": loan["currency"], "debt_type": loan["debt_type"]},
                )
        except (RevolvingLoanError, TypeError, ValueError) as exc:
            self.send_json({"error": str(exc)}, getattr(exc, "status", HTTPStatus.BAD_REQUEST))
            return
        self.send_json({"revolving_loan": loan})

    def handle_close_revolving_loan(self) -> None:
        user = self.require_user()
        try:
            loan_id = int(self.route_path().split("/")[-2])
            data = self.read_json()
            resolution = str(data.get("resolution") or "")
            with get_connection() as conn:
                begin_immediate(conn)
                close_revolving_loan_with_conn(conn, user["id"], loan_id, resolution)
                create_operation_log_with_conn(
                    conn, user["id"], module="loans", operation_type="close",
                    entity_type="revolving_loan", description="Acompanhamento de dívida rotativa encerrado",
                    entity_id=loan_id, metadata={"resolution": resolution},
                )
        except (RevolvingLoanError, TypeError, ValueError) as exc:
            self.send_json({"error": str(exc)}, getattr(exc, "status", HTTPStatus.BAD_REQUEST))
            return
        self.send_json({"ok": True})

    def handle_create_loan(self) -> None:
        user = self.require_user()
        try:
            loan = create_loan(user["id"], self.read_json())
        except LoanError as exc:
            self.send_json({"error": str(exc)}, exc.status)
            return
        self.record_operation(user["id"], "loans", "create", "loan", "Empréstimo criado", loan["id"])
        self.send_json({"loan": loan}, status=HTTPStatus.CREATED)

    def handle_simulate_loan(self) -> None:
        user = self.require_user()
        data = self.read_json()
        try:
            from financeiro.accounts import money_to_cents
            loan_id = int(data.get("loan_id") or 0)
            loan = next((item for item in list_loans(user["id"]) if int(item["id"]) == loan_id), None) if loan_id else None
            if loan_id and not loan:
                raise LoanError("Empréstimo não encontrado.", HTTPStatus.NOT_FOUND)
            if not loan_id and str(data.get("indexer") or "none").upper() not in {"NONE", ""}:
                raise LoanError("Selecione um contrato indexado cadastrado para executar a simulação.")
            study_type = str(data.get("study_type") or "amortize")
            if study_type not in {"payoff", "amortize"}:
                raise ValueError("Tipo de estudo inválido.")
            if study_type == "payoff":
                if not loan:
                    raise LoanError("Selecione um contrato salvo para estudar a quitação.")
                result = project_full_payoff(loan)
            else:
                extra_cents = money_to_cents(data.get("extra_monthly_payment") or 0)
                extraordinary_cents = money_to_cents(data.get("extraordinary_payment") or 0)
                if loan and str(loan.get("indexer") or "none") != "none":
                    result = project_indexed_payment_plan(
                        loan,
                        extra_cents,
                        extraordinary_cents,
                        str(data.get("amortization_mode") or "reduce_term"),
                    )
                else:
                    installment_cents = int(data.get("installment_cents")) if data.get("installment_cents") is not None else money_to_cents(data.get("installment_amount"))
                    count = int(data.get("remaining_installments"))
                    rate_micros = data.get("monthly_rate_micros")
                    if installment_cents <= 0 or count < 1 or extra_cents < 0 or extraordinary_cents < 0:
                        raise ValueError("Valores da simulação inválidos.")
                    result = project_payment_plan(installment_cents, count, int(rate_micros) if rate_micros not in (None, "") else None, extra_cents, extraordinary_cents, str(data.get("amortization_mode") or "reduce_term"), str(data.get("amortization_system") or "price"))
                result["study_type"] = study_type
            compare_cdi = study_type != "payoff" and data.get("compare_cdi") in (True, 1, "1", "true", "on")
            if compare_cdi:
                if not loan:
                    result["cdi_comparison"] = {"available": False, "message": "Selecione um contrato salvo para comparar com o CDI."}
                elif str(loan.get("indexer") or "none").lower() in {"none", ""} and loan.get("monthly_rate_micros") is None:
                    result["cdi_comparison"] = {"available": False, "message": "Informe e salve a taxa do contrato antes de comparar com o CDI."}
                else:
                    result["cdi_comparison"] = project_payoff_vs_cdi(result, extra_cents, extraordinary_cents)
        except LoanError as exc:
            self.send_json({"error": str(exc)}, exc.status)
            return
        except (TypeError, ValueError, OverflowError):
            self.send_json({"error": "Confira os dados da simulação."}, HTTPStatus.BAD_REQUEST)
            return
        self.send_json({"result": result})

    def handle_simulate_loan_strategy(self) -> None:
        user = self.require_user()
        try:
            from financeiro.accounts import money_to_cents
            data = self.read_json()
            currency = str(data.get("currency") or "").upper()
            group = [loan for loan in list_loans(user["id"]) if loan["currency"] == currency and loan["remaining_installments"] > 0]
            revolving_group = [loan for loan in list_revolving_loans(user["id"])
                               if loan["currency"] == currency and loan["status"] == "active"]
            result = project_payoff_strategy(group, str(data.get("strategy") or ""), money_to_cents(data.get("monthly_budget") or 0), revolving_group)
        except (LoanError, RevolvingLoanError) as exc:
            self.send_json({"error": str(exc)}, exc.status)
            return
        except (TypeError, ValueError, OverflowError):
            self.send_json({"error": "Confira a moeda e o orçamento mensal."}, HTTPStatus.BAD_REQUEST)
            return
        self.send_json({"result": result})

    def handle_update_loan(self) -> None:
        user = self.require_user()
        try:
            loan_id = int(self.route_path().split("/")[-1])
            loan = update_loan(user["id"], loan_id, self.read_json())
        except (LoanError, TypeError, ValueError) as exc:
            self.send_json({"error": str(exc)}, getattr(exc, "status", HTTPStatus.BAD_REQUEST))
            return
        self.record_operation(user["id"], "loans", "update", "loan", "Empréstimo atualizado", loan_id)
        self.send_json({"loan": loan})

    def handle_link_loan_payment(self) -> None:
        user = self.require_user()
        try:
            loan_id = int(self.route_path().split("/")[-2])
            data = self.read_json()
            transaction_id = int(data.get("transaction_id"))
            link_payment(user["id"], loan_id, transaction_id)
        except (LoanError, TypeError, ValueError) as exc:
            self.send_json({"error": str(exc)}, getattr(exc, "status", HTTPStatus.BAD_REQUEST))
            return
        self.record_operation(user["id"], "loans", "create", "loan_payment", "Pagamento associado ao empréstimo", transaction_id, metadata={"loan_id": loan_id})
        self.send_json({"ok": True}, status=HTTPStatus.CREATED)

    def handle_loan_delete_route(self) -> None:
        user = self.require_user()
        try:
            loan_id = int(self.route_path().split("/")[-1])
            data = self.read_json()
            verify_current_password(user["id"], str(data.get("current_password") or ""))
            delete_loan(user["id"], loan_id)
        except (LoanError, TypeError, ValueError) as exc:
            self.send_json({"error": str(exc)}, getattr(exc, "status", HTTPStatus.BAD_REQUEST))
            return
        except AuthError as exc:
            self.send_json({"error": str(exc)}, exc.status)
            return
        self.record_operation(user["id"], "loans", "delete", "loan", "Contrato de empréstimo excluído; lançamentos preservados", loan_id)
        self.send_json({"ok": True})

    def handle_loan_archive_route(self) -> None:
        user = self.require_user()
        try:
            loan_id = int(self.route_path().split("/")[-2])
            archive_loan(user["id"], loan_id)
        except (LoanError, TypeError, ValueError) as exc:
            self.send_json({"error": str(exc)}, getattr(exc, "status", HTTPStatus.BAD_REQUEST))
            return
        self.record_operation(user["id"], "loans", "archive", "loan", "Empréstimo arquivado", loan_id)
        self.send_json({"ok": True})

    def handle_emergency_reserve_summary(self) -> None:
        user = self.require_user()
        self.send_json({"emergency_reserve": emergency_reserve_summary(user["id"])})

    def handle_financial_goals_overview(self) -> None:
        user = self.require_user()
        self.send_json(financial_goals_overview(user["id"]))

    def handle_list_goal_movements(self) -> None:
        user = self.require_user()
        goal_id = self.route_path().split("/")[-2]
        self.send_json({"movements": list_goal_movements(user["id"], goal_id)})

    def handle_available_goal_funding_sources(self) -> None:
        user = self.require_user()
        self.send_json({"funding_options": available_funding_sources(user["id"])})

    def handle_list_goal_funding_sources(self) -> None:
        user = self.require_user()
        goal_id = self.route_path().split("/")[-2]
        self.send_json({"funding_sources": list_goal_funding_sources(user["id"], goal_id)})

    def handle_create_financial_goal(self) -> None:
        user = self.require_user()
        goal = create_financial_goal(user["id"], self.read_json())
        self.record_operation(user["id"], "financial_goals", "create", "financial_goal", "Objetivo financeiro criado", goal["id"])
        self.send_json({"goal": goal}, status=HTTPStatus.CREATED)

    def handle_update_financial_goal(self) -> None:
        user = self.require_user()
        goal_id = self.route_path().rsplit("/", 1)[-1]
        goal = update_financial_goal(user["id"], goal_id, self.read_json())
        self.record_operation(user["id"], "financial_goals", "update", "financial_goal", "Objetivo financeiro atualizado", goal_id)
        self.send_json({"goal": goal})

    def handle_create_goal_movement(self) -> None:
        user = self.require_user()
        goal_id = self.route_path().split("/")[-2]
        movement = create_goal_movement(user["id"], goal_id, self.read_json())
        self.record_operation(user["id"], "financial_goals", "create", "financial_goal_movement", "Movimentacao de objetivo registrada", movement["id"], metadata={"goal_id": goal_id, "movement_type": movement.get("movement_type")})
        self.send_json({"movement": movement}, status=HTTPStatus.CREATED)

    def handle_reset_annual_provision(self) -> None:
        user = self.require_user()
        goal_id = self.route_path().split("/")[-2]
        try:
            result = reset_annual_provision(user["id"], goal_id)
        except FinancialGoalError as exc:
            self.send_json({"error": exc.message}, exc.status)
            return
        self.send_json(result)

    def handle_link_goal_funding_source(self) -> None:
        user = self.require_user()
        goal_id = self.route_path().split("/")[-2]
        source = link_goal_funding_source(user["id"], goal_id, self.read_json())
        self.record_operation(user["id"], "financial_goals", "create", "financial_goal_funding_source", "Origem de recurso vinculada ao objetivo", source["id"], metadata={"goal_id": goal_id})
        self.send_json({"funding_source": source}, status=HTTPStatus.CREATED)

    def handle_financial_goal_delete_route(self) -> None:
        user = self.require_user()
        parts = self.route_path().strip("/").split("/")
        if len(parts) == 5 and parts[3] == "funding-sources":
            unlink_goal_funding_source(user["id"], parts[2], parts[4])
            self.record_operation(user["id"], "financial_goals", "delete", "financial_goal_funding_source", "Origem de recurso desvinculada do objetivo", parts[4], metadata={"goal_id": parts[2]})
            self.send_json({"ok": True})
            return
        if len(parts) == 3:
            archive_financial_goal(user["id"], parts[2])
            self.record_operation(user["id"], "financial_goals", "archive", "financial_goal", "Objetivo financeiro arquivado", parts[2])
            self.send_json({"ok": True})
            return
        raise ApiError("Rota nao encontrada.", HTTPStatus.NOT_FOUND)

    def handle_global_search(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        term = (query.get("q") or [""])[0]
        try:
            limit = int((query.get("limit") or ["24"])[0])
            offset = int((query.get("offset") or ["0"])[0])
            self.send_json(search_global(user["id"], term, limit=limit, offset=offset))
        except (GlobalSearchError, ValueError) as exc:
            message = exc.message if isinstance(exc, GlobalSearchError) else "Paginação inválida."
            status = exc.status if isinstance(exc, GlobalSearchError) else HTTPStatus.BAD_REQUEST
            raise ApiError(message, status) from None

    def handle_list_operation_logs(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        filters = {key: values[0] for key, values in query.items() if values}
        self.send_json(list_operation_logs(user["id"], filters))

    def handle_operation_log_detail(self) -> None:
        user = self.require_user()
        log_id = self.route_path().rsplit("/", 1)[-1]
        self.send_json({"log": get_operation_log(user["id"], log_id)})

    def handle_simulate_butterfly_effect(self) -> None:
        user = self.require_user()
        data = self.read_json()
        self.send_json(simulate_butterfly_effect(user["id"], data))

    def handle_portfolio(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        force_refresh = (query.get("refresh") or [""])[0].lower() in {"1", "true", "yes", "sim"}
        self.send_json(get_portfolio(user["id"], force_refresh=force_refresh))

    def handle_portfolio_returns(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        force_refresh = (query.get("refresh") or [""])[0].lower() in {"1", "true", "yes", "sim"}
        # Otimização: reutiliza as posições já calculadas por get_portfolio.
        portfolio = get_portfolio(user["id"], force_refresh=force_refresh)
        self.send_json(get_portfolio_returns(user["id"], force_refresh=force_refresh, positions=portfolio.get("positions") or []))

    def handle_portfolio_events(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        force_refresh = (query.get("refresh") or [""])[0].lower() in {"1", "true", "yes", "sim"}
        self.send_json(get_portfolio_events(user["id"], force_refresh=force_refresh))

    def handle_portfolio_fund_quote(self) -> None:
        # spec: lancamentos v3.24 — criterio cota-fundo-lancamento
        if not self.validate_read_source():
            return
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        cnpj = (query.get("cnpj") or [""])[0]
        force_refresh = (query.get("refresh") or [""])[0].lower() in {"1", "true", "yes", "sim"}
        try:
            self.send_json(fetch_fund_quote_for_user(user["id"], cnpj, force_refresh=force_refresh))
        except PortfolioError as exc:
            self.send_json({"error": exc.message}, HTTPStatus.BAD_REQUEST)

    def handle_create_portfolio_position(self) -> None:
        user = self.require_user()
        data = self.read_json()
        result = create_opening_position(user["id"], data)
        position = result.get("opening_position") or result.get("position") or {}
        self.record_operation(
            user["id"], "portfolio", "create", "portfolio_position",
            "Posicao de portfolio cadastrada", position.get("id"),
            account_id=position.get("account_id") or data.get("account_id"),
            metadata={"asset_name": data.get("asset_name"), "asset_identifier": data.get("asset_identifier")},
        )
        self.send_json(result, status=HTTPStatus.CREATED)

    def handle_update_portfolio_position(self) -> None:
        user = self.require_user()
        position_id = self.route_path().rsplit("/", 1)[-1]
        data = self.read_json()
        result = update_opening_position(user["id"], position_id, data)
        self.record_operation(
            user["id"], "portfolio", "update", "portfolio_position",
            "Posicao de portfolio atualizada", position_id,
            account_id=data.get("account_id"),
            metadata={"asset_name": data.get("asset_name"), "asset_identifier": data.get("asset_identifier")},
        )
        self.send_json(result)

    def handle_delete_portfolio_position(self) -> None:
        user = self.require_user()
        position_id = self.route_path().rsplit("/", 1)[-1]
        result = delete_opening_position(user["id"], position_id)
        self.record_operation(user["id"], "portfolio", "delete", "portfolio_position", "Posicao de portfolio excluida", position_id)
        self.send_json(result)

    def handle_portfolio_preview(self) -> None:
        self.require_user()
        from financeiro.portfolio import preview_portfolio
        self.send_json(preview_portfolio(self.read_json()))

    def handle_redeem_portfolio_position(self) -> None:
        user = self.require_user()
        data = self.read_json()
        result = redeem_position(user["id"], data)
        self.record_operation(
            user["id"], "portfolio", "redeem", "portfolio_redemption",
            "Resgate de portfolio registrado", None,
            account_id=data.get("account_id"),
            metadata={"source_type": data.get("source_type"), "source_id": data.get("source_id")},
        )
        self.send_json(result, status=HTTPStatus.CREATED)

    def handle_close_portfolio_position(self) -> None:
        user = self.require_user()
        data = self.read_json()
        result = close_position(user["id"], data)
        self.record_operation(
            user["id"], "portfolio", "close", "portfolio_position",
            "Posicao de portfolio encerrada", None,
            account_id=data.get("account_id"),
            metadata={"asset_type": data.get("asset_type"), "closed_at": data.get("closed_at")},
        )
        self.send_json(result, status=HTTPStatus.CREATED)

    def handle_update_portfolio_value(self) -> None:
        user = self.require_user()
        data = self.read_json()
        result = update_position_value_override(user["id"], data)
        self.record_operation(
            user["id"], "portfolio", "value_update", "portfolio_position",
            "Valor de portfolio atualizado", None,
            account_id=data.get("account_id"),
            metadata={"asset_type": data.get("asset_type"), "quote_date": data.get("quote_date")},
        )
        self.send_json(result)

    def handle_save_portfolio_allocation_goals(self) -> None:
        user = self.require_user()
        data = self.read_json()
        result = save_allocation_goals(user["id"], data)
        self.record_operation(
            user["id"], "portfolio", "update", "portfolio_allocation_goals",
            "Metas de alocacao do portfolio atualizadas", None,
            metadata={"goal_count": len(data.get("goals") or [])},
        )
        self.send_json(result)

    def handle_delete_portfolio_value_override(self) -> None:
        user = self.require_user()
        data = self.read_json()
        result = delete_position_value_override(user["id"], data)
        self.record_operation(
            user["id"], "portfolio", "update", "portfolio_position",
            "Cotacao automatica de portfolio restaurada", None,
            account_id=data.get("account_id"), metadata={"asset_type": data.get("asset_type")},
        )
        self.send_json(result)

    def handle_create_account(self) -> None:
        user = self.require_user()
        data = self.read_json()
        account = create_checking_account(user["id"], data)
        self.record_operation(user["id"], "accounts", "create", "account", f"Conta criada: {account['name']}", account["id"], account_id=account["id"], metadata={"currency": account.get("currency")})
        self.send_json({"account": account}, status=HTTPStatus.CREATED)

    def handle_create_credit_card(self) -> None:
        user = self.require_user()
        data = self.read_json()
        card = create_credit_card(user["id"], data)
        self.record_operation(user["id"], "cards", "create", "credit_card", f"Cartao criado: {card['name']}", card["id"], credit_card_id=card["id"], metadata={"currency": card.get("currency")})
        self.send_json({"card": card}, status=HTTPStatus.CREATED)

    def handle_create_credit_card_transaction(self) -> None:
        user = self.require_user()
        data = self.read_json()
        transaction = create_credit_card_transaction(user["id"], data)
        self.record_operation(
            user["id"], "cards", "create", "credit_card_transaction",
            f"Lancamento de cartao criado: {transaction['description']}", transaction["id"],
            credit_card_id=transaction.get("credit_card_id"),
            operation_batch_id=transaction.get("series_id"),
            metadata={"amount": transaction.get("amount"), "invoice_month": transaction.get("invoice_month"), "series_kind": transaction.get("series_kind")},
        )
        self.send_json({"transaction": transaction}, status=HTTPStatus.CREATED)

    def handle_update_credit_card_transaction(self) -> None:
        user = self.require_user()
        transaction_id = self.path.split("?", 1)[0].split("/")[-1]
        data = self.read_json()
        previous = load_card_transaction_snapshot(user["id"], transaction_id)
        transaction = update_credit_card_transaction(user["id"], transaction_id, data)
        metadata = {
            "amount": transaction.get("amount"),
            "invoice_month": transaction.get("invoice_month"),
            **change_metadata(previous, transaction, CARD_TRANSACTION_AUDIT_FIELDS),
        }
        self.record_operation(
            user["id"], "cards", "update", "credit_card_transaction",
            f"Lancamento de cartao atualizado: {transaction['description']}", transaction["id"],
            credit_card_id=transaction.get("credit_card_id"),
            operation_batch_id=transaction.get("series_id") if data.get("scope") == "future" else None,
            metadata=metadata,
        )
        self.send_json({"transaction": transaction})

    def handle_move_credit_card_transaction_invoice(self) -> None:
        user = self.require_user()
        path_parts = self.path.split("?", 1)[0].split("/")
        transaction_id = path_parts[-2]
        data = self.read_json()
        transaction = move_credit_card_transaction_invoice(user["id"], transaction_id, data.get("direction"))
        self.record_operation(
            user["id"], "cards", "move", "credit_card_transaction",
            f"Lancamento movido para fatura {transaction['invoice_month']}", transaction["id"],
            credit_card_id=transaction.get("credit_card_id"),
            metadata={"direction": data.get("direction"), "invoice_month": transaction.get("invoice_month")},
        )
        self.send_json({"transaction": transaction})

    def handle_pay_credit_card_invoice(self) -> None:
        user = self.require_user()
        data = self.read_json()
        result = pay_credit_card_invoice(user["id"], data)
        payment = result.get("payment") or {}
        self.record_operation(
            user["id"], "cards", "pay", "credit_card_payment",
            f"Fatura paga: {data.get('invoice_month', '')}", payment.get("id"),
            account_id=data.get("account_id"),
            credit_card_id=data.get("credit_card_id"),
            metadata={
                "invoice_month": data.get("invoice_month"),
                "transaction_id": payment.get("transaction_id"),
                "amount": payment.get("amount"),
            },
        )
        self.send_json(result, status=HTTPStatus.CREATED)

    def handle_create_transaction(self) -> None:
        user = self.require_user()
        data = self.read_json()
        transaction = create_transaction(user["id"], data)
        self.record_operation(
            user["id"], "transactions", "create", "transaction",
            f"Lancamento criado: {transaction['description']}", transaction["id"],
            account_id=transaction.get("account_id"),
            operation_batch_id=transaction.get("series_id"),
            metadata={"amount": transaction.get("amount"), "type": transaction.get("type"), "date": transaction.get("date"), "series_kind": transaction.get("series_kind")},
        )
        self.send_json({"transaction": transaction}, status=HTTPStatus.CREATED)

    def handle_update_transaction(self) -> None:
        user = self.require_user()
        transaction_id = self.path.split("?", 1)[0].split("/")[-1]
        data = self.read_json()
        previous = load_transaction_snapshot(user["id"], transaction_id)
        transaction = update_transaction(user["id"], transaction_id, data)
        metadata = {
            "amount": transaction.get("amount"),
            "type": transaction.get("type"),
            "date": transaction.get("date"),
            **change_metadata(previous, transaction, TRANSACTION_AUDIT_FIELDS),
        }
        self.record_operation(
            user["id"], "transactions", "update", "transaction",
            f"Lancamento atualizado: {transaction['description']}", transaction["id"],
            account_id=transaction.get("account_id"),
            operation_batch_id=transaction.get("series_id") if data.get("scope") == "future" else None,
            metadata=metadata,
        )
        self.send_json({"transaction": transaction})

    def handle_reconcile_transaction(self) -> None:
        user = self.require_user()
        transaction_id = self.path.split("?", 1)[0].split("/")[-2]
        data = self.read_json()
        transaction = set_transaction_reconciled(user["id"], transaction_id, bool(data.get("reconciled")))
        operation_type = "reconcile" if data.get("reconciled") else "unreconcile"
        self.record_operation(
            user["id"], "transactions", operation_type, "transaction",
            f"Lancamento {'conciliado' if data.get('reconciled') else 'desconciliado'}: {transaction['description']}",
            transaction["id"], account_id=transaction.get("account_id"),
        )
        self.send_json({"transaction": transaction})

    def handle_reconcile_credit_card_transaction(self) -> None:
        user = self.require_user()
        transaction_id = self.path.split("?", 1)[0].split("/")[-2]
        data = self.read_json()
        transaction = set_credit_card_transaction_reconciled(user["id"], transaction_id, bool(data.get("reconciled")))
        operation_type = "reconcile" if data.get("reconciled") else "unreconcile"
        self.record_operation(
            user["id"], "cards", operation_type, "credit_card_transaction",
            f"Lancamento de cartao {'conciliado' if data.get('reconciled') else 'desconciliado'}: {transaction['description']}",
            transaction["id"], credit_card_id=transaction.get("credit_card_id"),
            metadata={"invoice_month": transaction.get("invoice_month")},
        )
        self.send_json({"transaction": transaction})

    def handle_create_category(self) -> None:
        user = self.require_user()
        data = self.read_json()
        category = create_category(user["id"], data.get("name", ""), data.get("group_type", "expense"))
        self.record_operation(user["id"], "classifications", "create", "category", f"Categoria criada: {category['name']}", category["id"], metadata={"group_type": category.get("group_type")})
        self.send_json({"category": category}, status=HTTPStatus.CREATED)

    def handle_create_subcategory(self) -> None:
        user = self.require_user()
        data = self.read_json()
        subcategory = create_subcategory(user["id"], data.get("category_id", ""), data.get("name", ""))
        self.record_operation(user["id"], "classifications", "create", "subcategory", f"Subcategoria criada: {subcategory['name']}", subcategory["id"], metadata={"category_id": subcategory.get("category_id")})
        self.send_json({"subcategory": subcategory}, status=HTTPStatus.CREATED)

    def handle_create_tag(self) -> None:
        user = self.require_user()
        data = self.read_json()
        tag = create_tag(user["id"], data.get("name", ""))
        self.record_operation(user["id"], "classifications", "create", "tag", f"Tag criada: {tag['name']}", tag["id"])
        self.send_json({"tag": tag}, status=HTTPStatus.CREATED)

    def handle_create_spending_limit(self) -> None:
        user = self.require_user()
        data = self.read_json()
        spending_limit = create_spending_limit(user["id"], data)
        self.record_operation(
            user["id"], "limits", "create", "spending_limit",
            "Limite de gastos criado", spending_limit["id"],
            metadata={"month": spending_limit.get("month"), "category_id": spending_limit.get("category_id"), "subcategory_id": spending_limit.get("subcategory_id")},
        )
        self.send_json({"limit": spending_limit}, status=HTTPStatus.CREATED)

    def handle_update_account(self) -> None:
        user = self.require_user()
        account_id = self.path.rsplit("/", 1)[-1]
        data = self.read_json()
        account = update_checking_account(user["id"], account_id, data)
        self.record_operation(user["id"], "accounts", "update", "account", f"Conta atualizada: {account['name']}", account["id"], account_id=account["id"], metadata={"currency": account.get("currency")})
        self.send_json({"account": account})

    def handle_update_credit_card(self) -> None:
        user = self.require_user()
        card_id = self.path.rsplit("/", 1)[-1]
        data = self.read_json()
        card = update_credit_card(user["id"], card_id, data)
        self.record_operation(user["id"], "cards", "update", "credit_card", f"Cartao atualizado: {card['name']}", card["id"], credit_card_id=card["id"], metadata={"currency": card.get("currency")})
        self.send_json({"card": card})

    def handle_update_category(self) -> None:
        user = self.require_user()
        category_id = self.path.rsplit("/", 1)[-1]
        data = self.read_json()
        category = update_category(user["id"], category_id, data.get("name", ""))
        self.record_operation(user["id"], "classifications", "update", "category", f"Categoria atualizada: {category['name']}", category["id"], metadata={"group_type": category.get("group_type")})
        self.send_json({"category": category})

    def handle_update_subcategory(self) -> None:
        user = self.require_user()
        subcategory_id = self.path.rsplit("/", 1)[-1]
        data = self.read_json()
        subcategory = update_subcategory(user["id"], subcategory_id, data.get("name", ""))
        self.record_operation(user["id"], "classifications", "update", "subcategory", f"Subcategoria atualizada: {subcategory['name']}", subcategory["id"])
        self.send_json({"subcategory": subcategory})

    def handle_update_tag(self) -> None:
        user = self.require_user()
        tag_id = self.path.rsplit("/", 1)[-1]
        data = self.read_json()
        tag = update_tag(user["id"], tag_id, data.get("name", ""))
        self.record_operation(user["id"], "classifications", "update", "tag", f"Tag atualizada: {tag['name']}", tag["id"])
        self.send_json({"tag": tag})

    def handle_update_spending_limit(self) -> None:
        user = self.require_user()
        limit_id = self.path.rsplit("/", 1)[-1]
        data = self.read_json()
        spending_limit = update_spending_limit(user["id"], limit_id, data)
        self.record_operation(
            user["id"], "limits", "update", "spending_limit",
            "Limite de gastos atualizado", spending_limit["id"],
            metadata={"month": spending_limit.get("month"), "category_id": spending_limit.get("category_id"), "subcategory_id": spending_limit.get("subcategory_id")},
        )
        self.send_json({"limit": spending_limit})

    def handle_archive_account(self) -> None:
        user = self.require_user()
        account_id = self.path.rsplit("/", 1)[-1]
        archive_checking_account(user["id"], account_id)
        self.record_operation(user["id"], "accounts", "archive", "account", "Conta arquivada", account_id, account_id=account_id)
        self.send_json({"ok": True})

    def handle_archive_credit_card(self) -> None:
        user = self.require_user()
        card_id = self.path.rsplit("/", 1)[-1]
        archive_credit_card(user["id"], card_id)
        self.record_operation(user["id"], "cards", "archive", "credit_card", "Cartao arquivado", card_id, credit_card_id=card_id)
        self.send_json({"ok": True})

    def handle_restore_account(self) -> None:
        user = self.require_user()
        account_id = self.path.split("?", 1)[0].split("/")[-2]
        account = restore_checking_account(user["id"], account_id)
        self.record_operation(user["id"], "accounts", "restore", "account", f"Conta restaurada: {account['name']}", account["id"], account_id=account["id"])
        self.send_json({"account": account})

    def handle_restore_credit_card(self) -> None:
        user = self.require_user()
        card_id = self.path.split("?", 1)[0].split("/")[-2]
        card = restore_credit_card(user["id"], card_id)
        self.record_operation(user["id"], "cards", "restore", "credit_card", f"Cartao restaurado: {card['name']}", card["id"], credit_card_id=card["id"])
        self.send_json({"card": card})

    def handle_delete_transaction(self) -> None:
        user = self.require_user()
        transaction_id = self.route_path().rsplit("/", 1)[-1]
        delete_transaction(user["id"], transaction_id, apply_to_future=self.delete_scope_is_future())
        self.record_operation(user["id"], "transactions", "delete", "transaction", "Lancamento excluido", transaction_id)
        self.send_json({"ok": True})

    def handle_delete_credit_card_transaction(self) -> None:
        user = self.require_user()
        transaction_id = self.route_path().rsplit("/", 1)[-1]
        delete_credit_card_transaction(user["id"], transaction_id, apply_to_future=self.delete_scope_is_future())
        self.record_operation(user["id"], "cards", "delete", "credit_card_transaction", "Lancamento de cartao excluido", transaction_id)
        self.send_json({"ok": True})

    def delete_scope_is_future(self) -> bool:
        query = parse_qs(urlsplit(self.path).query)
        return (query.get("scope") or [""])[0] == "future"

    def handle_delete_category(self) -> None:
        user = self.require_user()
        category_id = self.path.rsplit("/", 1)[-1]
        delete_category(user["id"], category_id)
        self.record_operation(user["id"], "classifications", "delete", "category", "Categoria excluida", category_id)
        self.send_json({"ok": True})

    def handle_delete_subcategory(self) -> None:
        user = self.require_user()
        subcategory_id = self.path.rsplit("/", 1)[-1]
        delete_subcategory(user["id"], subcategory_id)
        self.record_operation(user["id"], "classifications", "delete", "subcategory", "Subcategoria excluida", subcategory_id)
        self.send_json({"ok": True})

    def handle_delete_tag(self) -> None:
        user = self.require_user()
        tag_id = self.path.rsplit("/", 1)[-1]
        delete_tag(user["id"], tag_id)
        self.record_operation(user["id"], "classifications", "delete", "tag", "Tag excluida", tag_id)
        self.send_json({"ok": True})

    def handle_delete_spending_limit(self) -> None:
        user = self.require_user()
        limit_id = self.path.rsplit("/", 1)[-1]
        delete_spending_limit(user["id"], limit_id)
        self.record_operation(user["id"], "limits", "delete", "spending_limit", "Limite de gastos excluido", limit_id)
        self.send_json({"ok": True})

    def handle_import_legacy_transactions(self) -> None:
        user = self.require_user()
        form = self.read_multipart()
        uploaded = form["files"].get("file")
        account_id = form["fields"].get("account_id", "")
        preview_rows = form["fields"].get("preview_rows")
        if form["fields"].get("duplicate_check") == "true":
            try:
                rows_to_check = json.loads(preview_rows or "[]")
            except json.JSONDecodeError as exc:
                raise ApiError("Dados de revisão inválidos para verificar duplicidades.") from exc
            if not isinstance(rows_to_check, list) or any(not isinstance(row, dict) for row in rows_to_check):
                raise ApiError("Dados de revisão inválidos para verificar duplicidades.")
            result = check_import_duplicates(
                user["id"],
                "account",
                account_id,
                rows_to_check,
                is_legacy=True,
            )
            self.send_json({"duplicate_matches": result})
            return
        if form["fields"].get("preview") == "true":
            if not uploaded:
                raise ApiError("Envie o extrato OFX para visualizar antes da importacao.")
            result = preview_legacy_transactions(
                user["id"],
                account_id,
                uploaded["content"],
                uploaded["filename"],
            )
            self.send_json(result)
            return
        if preview_rows is not None:
            try:
                selected_rows = json.loads(preview_rows)
            except json.JSONDecodeError as exc:
                raise ApiError("Dados de revisao invalidos para importacao.") from exc
            if not isinstance(selected_rows, list) or any(not isinstance(row, dict) for row in selected_rows):
                raise ApiError("Dados de revisao invalidos para importacao.")
            result = import_legacy_transactions(
                user["id"],
                account_id,
                b"",
                "preview.ofx",
                selected_rows,
            )
            filename = form["fields"].get("source_filename", "extrato OFX")
        else:
            if not uploaded:
                raise ApiError("Envie o arquivo para importacao.")
            result = import_legacy_transactions(
                user["id"],
                account_id,
                uploaded["content"],
                uploaded["filename"],
            )
            filename = uploaded["filename"]
        self.record_operation(
            user["id"], "imports", "import", "transaction",
            f"Importacao legada: {result.get('imported', 0)} lancamentos importados", None,
            account_id=account_id,
            operation_batch_id=result.get("operation_batch_id"),
            metadata={"filename": filename, "imported": result.get("imported"), "skipped": result.get("skipped")},
        )
        self.send_json(result, status=HTTPStatus.CREATED)

    def handle_import_system_template(self) -> None:
        user = self.require_user()
        form = self.read_multipart()
        target = form["fields"].get("target", "account")
        target_id = form["fields"].get("target_id") or form["fields"].get("account_id") or form["fields"].get("credit_card_id") or ""
        preview_rows = form["fields"].get("preview_rows")
        if form["fields"].get("duplicate_check") == "true":
            try:
                rows_to_check = json.loads(preview_rows or "[]")
            except json.JSONDecodeError as exc:
                raise ApiError("Dados de revisão inválidos para verificar duplicidades.") from exc
            if not isinstance(rows_to_check, list) or any(not isinstance(row, dict) for row in rows_to_check):
                raise ApiError("Dados de revisão inválidos para verificar duplicidades.")
            result = check_import_duplicates(user["id"], target, target_id, rows_to_check)
            self.send_json({"duplicate_matches": result})
            return
        if preview_rows is not None:
            try:
                selected_rows = json.loads(preview_rows)
            except json.JSONDecodeError as exc:
                raise ApiError("Dados de revisao invalidos para importacao.") from exc
            if not isinstance(selected_rows, list) or any(not isinstance(row, dict) for row in selected_rows):
                raise ApiError("Dados de revisao invalidos para importacao.")
            result = import_system_template(
                user["id"],
                target,
                target_id,
                b"",
                "preview.csv",
                selected_rows,
            )
            self.record_operation(
                user["id"], "imports", "import", "transaction",
                f"Importacao de modelo: {result.get('imported', 0)} lancamentos importados", None,
                account_id=target_id if target == "account" else None,
                credit_card_id=target_id if target == "card" else None,
                operation_batch_id=result.get("operation_batch_id"),
                metadata={"target": target, "imported": result.get("imported"), "skipped": result.get("skipped")},
            )
            self.send_json(result, status=HTTPStatus.CREATED)
            return

        uploaded = form["files"].get("file")
        if not uploaded:
            raise ApiError("Envie o modelo preenchido.")
        if form["fields"].get("preview") == "true":
            result = preview_system_template(
                user["id"],
                target,
                target_id,
                uploaded["content"],
                uploaded["filename"],
            )
            self.send_json(result)
            return
        result = import_system_template(
            user["id"],
            target,
            target_id,
            uploaded["content"],
            uploaded["filename"],
        )
        self.record_operation(
            user["id"], "imports", "import", "transaction",
            f"Importacao de modelo: {result.get('imported', 0)} lancamentos importados", None,
            account_id=target_id if target == "account" else None,
            credit_card_id=target_id if target == "card" else None,
            operation_batch_id=result.get("operation_batch_id"),
            metadata={"filename": uploaded["filename"], "target": target, "imported": result.get("imported"), "skipped": result.get("skipped")},
        )
        self.send_json(result, status=HTTPStatus.CREATED)

    def handle_import_template_download(self) -> None:
        user = self.require_user()
        query = parse_qs(urlsplit(self.path).query)
        target = (query.get("target") or ["account"])[0]
        body = system_import_template(user["id"], target)
        filename = "modelo_importacao_cartao.xlsx" if target in {"card", "cartao"} else "modelo_importacao_conta.xlsx"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Cache-Control", "no-store")
        self.send_header("Pragma", "no-cache")
        self.send_header("Content-Length", str(len(body)))
        self.send_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def record_operation(
        self,
        user_id: int,
        module: str,
        operation_type: str,
        entity_type: str,
        description: str,
        entity_id: object | None = None,
        *,
        account_id: object | None = None,
        credit_card_id: object | None = None,
        operation_batch_id: object | None = None,
        metadata: dict | None = None,
    ) -> None:
        create_operation_log(
            user_id,
            module=module,
            operation_type=operation_type,
            entity_type=entity_type,
            entity_id=entity_id,
            account_id=account_id,
            credit_card_id=credit_card_id,
            operation_batch_id=operation_batch_id,
            description=description,
            metadata=metadata or {},
        )

    def serve_static(self) -> None:
        request = _static_request_path(self.path)
        if request is None:
            self.send_error(HTTPStatus.FORBIDDEN)
            return
        path, relative_path = request
        file_path = _static_file_index().get(relative_path)
        if file_path is None:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        content_type = _STATIC_CONTENT_TYPES.get(file_path.suffix.lower(), "application/octet-stream")
        body = file_path.read_bytes()
        stat = file_path.stat()
        etag = f'"{hashlib.sha256(body).hexdigest()}"'
        last_modified = formatdate(stat.st_mtime, usegmt=True)
        if self.headers.get("If-None-Match") == etag or self.client_cache_is_fresh(stat.st_mtime):
            self.send_response(HTTPStatus.NOT_MODIFIED)
            self.send_header("ETag", etag)
            self.send_header("Last-Modified", last_modified)
            if path.startswith("/assets/"):
                self.send_header("Cache-Control", "public, max-age=31536000, immutable")
            else:
                self.send_header("Cache-Control", "no-cache")
            self.send_security_headers()
            self.end_headers()
            return
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("ETag", etag)
        self.send_header("Last-Modified", last_modified)
        if path.startswith("/assets/"):
            self.send_header("Cache-Control", "public, max-age=31536000, immutable")
        else:
            self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Length", str(len(body)))
        self.send_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def client_cache_is_fresh(self, mtime: float) -> bool:
        raw = self.headers.get("If-Modified-Since")
        if not raw:
            return False
        try:
            return parsedate_to_datetime(raw).timestamp() >= int(mtime)
        except (TypeError, ValueError, OverflowError):
            return False

    def require_user(self, allow_anonymous: bool = False) -> dict | None:
        token = self.get_cookie("session")
        user = get_current_user(token) if token else None
        if not user and not allow_anonymous:
            raise ApiError("Sessao expirada. Entre novamente.", HTTPStatus.UNAUTHORIZED)
        return user

    def pagination_params(self) -> tuple[int, int]:
        query = parse_qs(urlsplit(self.path).query)
        try:
            limit = int((query.get("limit") or ["2000"])[0])
            offset = int((query.get("offset") or ["0"])[0])
        except ValueError as exc:
            raise ApiError("Parametros de paginacao invalidos.") from exc
        return min(max(limit, 1), 5000), max(offset, 0)

    def read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError as exc:
            raise ApiError("Content-Length invalido.", HTTPStatus.BAD_REQUEST) from exc
        if length < 0:
            raise ApiError("Content-Length invalido.", HTTPStatus.BAD_REQUEST)
        if length > MAX_JSON_BODY_BYTES:
            raise ApiError("JSON muito grande. Envie ate 1 MB.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        if length == 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise ApiError("JSON invalido.", HTTPStatus.BAD_REQUEST) from exc

    def read_multipart(self) -> dict:
        content_type = self.headers.get("Content-Type", "")
        match = re.search(r"boundary=(?P<boundary>[^;]+)", content_type)
        if not match:
            raise ApiError("Formulario de upload invalido.")
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0:
            raise ApiError("Envie o arquivo para importacao.")
        if length > 5 * 1024 * 1024:
            raise ApiError("Arquivo muito grande. Envie um arquivo de ate 5 MB.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        boundary = match.group("boundary").strip('"').encode("utf-8")
        body = self.rfile.read(length)
        fields = {}
        files = {}
        for part in body.split(b"--" + boundary):
            part = part.strip(b"\r\n")
            if not part or part == b"--" or b"\r\n\r\n" not in part:
                continue
            raw_headers, content = part.split(b"\r\n\r\n", 1)
            headers = raw_headers.decode("utf-8", "ignore")
            name_match = re.search(r'name="([^"]+)"', headers)
            if not name_match:
                continue
            name = name_match.group(1)
            filename_match = re.search(r'filename="([^"]*)"', headers)
            if filename_match:
                if content.endswith(b"\r\n"):
                    content = content[:-2]
                files[name] = {
                    "filename": Path(filename_match.group(1)).name,
                    "content": content,
                }
            else:
                fields[name] = content.decode("utf-8", "ignore").strip()
        return {"fields": fields, "files": files}

    def send_json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK, headers: dict | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        use_gzip = len(body) >= GZIP_MIN_BYTES and "gzip" in self.headers.get("Accept-Encoding", "").lower()
        if use_gzip:
            body = gzip.compress(body)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Pragma", "no-cache")
        if use_gzip:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(body)))
        self.send_security_headers()
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def send_security_headers(self) -> None:
        for key, value in SECURITY_HEADERS.items():
            self.send_header(key, value)

    def validate_mutation_source(self) -> bool:
        if not self.is_allowed_host(self.headers.get("Host", "")):
            self.send_json({"error": "Origem da requisicao nao permitida."}, HTTPStatus.FORBIDDEN)
            return False
        origin = self.headers.get("Origin")
        if not origin or not self.is_allowed_origin(origin):
            self.send_json({"error": "Origem da requisicao nao permitida."}, HTTPStatus.FORBIDDEN)
            return False
        return True

    def validate_read_source(self) -> bool:
        if not self.is_allowed_host(self.headers.get("Host", "")):
            self.send_json({"error": "Origem da requisicao nao permitida."}, HTTPStatus.FORBIDDEN)
            return False
        origin = self.headers.get("Origin")
        if origin and not self.is_allowed_origin(origin):
            self.send_json({"error": "Origem da requisicao nao permitida."}, HTTPStatus.FORBIDDEN)
            return False
        return True

    def is_allowed_host(self, host_header: str) -> bool:
        return normalize_netloc(host_header) in allowed_host_values()

    def is_allowed_origin(self, origin_header: str) -> bool:
        origin = urlsplit(origin_header)
        if not origin.scheme or not origin.netloc or origin.path not in {"", "/"}:
            return False
        return f"{origin.scheme.lower()}://{normalize_netloc(origin.netloc)}" in allowed_origin_values()

    def get_cookie(self, name: str) -> str | None:
        raw_cookie = self.headers.get("Cookie", "")
        for part in raw_cookie.split(";"):
            key, _, value = part.strip().partition("=")
            if key == name:
                return value
        return None

    def session_cookie(self, token: str) -> dict:
        return {"Set-Cookie": self.cookie_header(f"session={token}; Max-Age={SESSION_COOKIE_MAX_AGE_SECONDS}")}

    def expired_session_cookie(self) -> str:
        return self.cookie_header("session=; Max-Age=0")

    def cookie_header(self, value: str) -> str:
        attributes = [value, "Path=/", "SameSite=Lax", "HttpOnly"]
        if PUBLIC_URL.startswith("https://"):
            attributes.append("Secure")
        return "; ".join(attributes)

    def client_source_key(self) -> str:
        return str(self.client_address[0])

    def handle_one_request(self) -> None:
        try:
            super().handle_one_request()
        except Exception as exc:
            if is_database_busy_error(exc):
                message = "O banco esta ocupado por outra operacao. Aguarde alguns segundos e tente novamente."
                status = HTTPStatus.SERVICE_UNAVAILABLE
            else:
                message = getattr(exc, "message", "Erro inesperado.")
                status = getattr(exc, "status", HTTPStatus.INTERNAL_SERVER_ERROR)
            self.send_json({"error": message}, status)

    def log_message(self, format: str, *args: object) -> None:
        return


class ApiError(Exception):
    def __init__(self, message: str, status: HTTPStatus = HTTPStatus.BAD_REQUEST) -> None:
        self.message = message
        self.status = status
        super().__init__(message)


def is_database_busy_error(exc: Exception) -> bool:
    if not isinstance(exc, sqlite3.OperationalError):
        return False
    message = str(exc).lower()
    return "database is locked" in message or "database table is locked" in message or "database is busy" in message


TRANSACTION_AUDIT_FIELDS = (
    ("type", "Tipo"),
    ("description", "Descricao"),
    ("amount", "Valor"),
    ("date", "Data"),
    ("account_name", "Conta"),
    ("destination_account_name", "Conta destino"),
    ("category_name", "Categoria"),
    ("subcategory_name", "Subcategoria"),
    ("tag_name", "Tags"),
    ("notes", "Observacoes"),
)

CARD_TRANSACTION_AUDIT_FIELDS = (
    ("type", "Tipo"),
    ("description", "Descricao"),
    ("amount", "Valor"),
    ("date", "Data"),
    ("invoice_month", "Fatura"),
    ("category_name", "Categoria"),
    ("subcategory_name", "Subcategoria"),
    ("tag_name", "Tags"),
    ("notes", "Observacoes"),
)


def load_transaction_snapshot(user_id: int, transaction_id: object) -> dict | None:
    try:
        with get_connection() as conn:
            row = fetch_transaction(conn, user_id, int(transaction_id))
        return format_transaction(row) if row else None
    except Exception:
        return None


def load_card_transaction_snapshot(user_id: int, transaction_id: object) -> dict | None:
    try:
        with get_connection() as conn:
            row = fetch_card_transaction(conn, user_id, int(transaction_id))
        currency = row.get("card_currency", "BRL") if row else "BRL"
        return format_card_transaction(row, currency) if row else None
    except Exception:
        return None


def change_metadata(before: dict | None, after: dict, fields: tuple[tuple[str, str], ...]) -> dict:
    if not before:
        return {"changed_fields": [], "changes": []}
    changes = []
    for key, label in fields:
        previous = audit_value(before.get(key))
        current = audit_value(after.get(key))
        if previous != current:
            changes.append({"field": key, "label": label, "before": previous, "after": current})
    return {
        "changed_fields": [change["field"] for change in changes],
        "changes": changes,
    }


def audit_value(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    return str(value)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    initialize_database()
    run_scheduled_backup_if_due()
    refresh_anbima_calendar_if_due(DB_PATH, connection_factory=get_connection)
    server = ThreadingHTTPServer((HOST, PORT), AppHandler)
    print(f"Sistema Financeiro rodando em {PUBLIC_URL}")
    warning = insecure_lan_warning(HOST, PUBLIC_URL)
    if warning:
        print(warning)
    server.serve_forever()


def insecure_lan_warning(host: str, public_url: str) -> str | None:
    if urlsplit(public_url).scheme.lower() != "http":
        return None
    normalized_host = host.strip().strip("[]").lower()
    if normalized_host in {"localhost", "127.0.0.1", "::1"}:
        return None
    try:
        if ipaddress.ip_address(normalized_host).is_loopback:
            return None
    except ValueError:
        pass
    return "AVISO DE SEGURANCA: app exposto na rede local via HTTP. Configure HTTPS para proteger credenciais e sessoes."


if __name__ == "__main__":
    main()
