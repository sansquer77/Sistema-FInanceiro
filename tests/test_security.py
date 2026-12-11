from __future__ import annotations

import contextlib
import gzip
from io import BytesIO
import os
import sqlite3
import tempfile
import unittest
from http import HTTPStatus
from pathlib import Path
from unittest import mock

import app
from financeiro import auth as auth_module
from financeiro import database
from financeiro.accounts import AccountError, create_checking_account, update_checking_account
from financeiro.auth import (
    AuthError,
    create_public_user,
    create_session,
    create_user,
    get_current_user,
    hash_session_token,
    login_user,
    request_password_reset,
    update_user_password,
)
from financeiro.categories import ClassificationError, create_category, get_category_evolution, update_category
from financeiro.credit_cards import (
    CreditCardError,
    create_credit_card,
    create_credit_card_transaction,
    list_credit_card_invoice,
    update_credit_card,
    update_credit_card_transaction,
)
from financeiro.database import initialize_database
from financeiro.portfolio import PortfolioError, create_opening_position, update_opening_position
from financeiro.secure_config import (
    ai_settings_status,
    config_key_path,
    decrypt_json_from_storage,
    email_config_key_path,
    email_config_path,
    email_config_status,
    encrypt_json_for_storage,
    load_ai_settings,
    save_ai_settings,
    save_email_config,
    save_encrypted_config,
)
from financeiro.spending_limits import SpendingLimitError, create_spending_limit, list_spending_limits, update_spending_limit
from financeiro.transactions import TransactionError, create_transaction, update_transaction


class IsolatedDatabaseTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.original_data_dir = database.DATA_DIR
        self.original_db_path = database.DB_PATH
        database.DATA_DIR = Path(self.tempdir.name)
        database.DB_PATH = database.DATA_DIR / "test-finance.db"
        self.key_env_patch = mock.patch.dict(
            os.environ,
            {"SISTEMA_FINANCEIRO_CONFIG_KEY_PATH": f"{self.tempdir.name}-secure/config.key"},
        )
        self.key_env_patch.start()
        initialize_database()
        self.seed_patch = mock.patch("financeiro.categories.seed_default_categories", lambda conn, user_id: None)
        self.seed_patch.start()

    def tearDown(self) -> None:
        self.seed_patch.stop()
        self.key_env_patch.stop()
        database.DATA_DIR = self.original_data_dir
        database.DB_PATH = self.original_db_path
        self.tempdir.cleanup()


class BruteForceProtectionTest(IsolatedDatabaseTest):
    def test_register_handler_uses_direct_client_address_as_source(self) -> None:
        handler = object.__new__(app.AppHandler)
        handler.client_address = ("192.0.2.40", 43210)
        handler.read_json = mock.Mock(return_value={
            "name": "Route User",
            "email": "route@example.com",
            "password": "correct-password",
        })
        handler.send_json = mock.Mock()
        handler.session_cookie = mock.Mock(return_value={"Set-Cookie": "session=test"})

        with (
            mock.patch("app.create_public_user", return_value={"id": 1, "email": "route@example.com"}) as create,
            mock.patch("app.create_session", return_value="test"),
        ):
            handler.handle_register()

        self.assertEqual(create.call_args.kwargs["source_key"], "192.0.2.40")
        handler.send_json.assert_called_once_with(
            {"user": {"id": 1, "email": "route@example.com"}},
            headers={"Set-Cookie": "session=test"},
            status=HTTPStatus.CREATED,
        )

    def test_public_registration_is_limited_persistently_by_source(self) -> None:
        for index in range(auth_module.PUBLIC_REGISTRATION_MAX_REQUESTS):
            user = create_public_user(
                f"User {index}",
                f"user-{index}@example.com",
                "correct-password",
                source_key="192.0.2.10",
            )
            self.assertEqual(user["email"], f"user-{index}@example.com")

        with self.assertRaises(AuthError) as locked:
            create_public_user(
                "Blocked User",
                "blocked@example.com",
                "correct-password",
                source_key="192.0.2.10",
            )

        self.assertEqual(locked.exception.status, HTTPStatus.TOO_MANY_REQUESTS)
        with database.get_connection() as conn:
            self.assertIsNone(conn.execute("SELECT id FROM users WHERE email = ?", ("blocked@example.com",)).fetchone())

    def test_public_registration_limit_does_not_block_another_source(self) -> None:
        for index in range(auth_module.PUBLIC_REGISTRATION_MAX_REQUESTS):
            create_public_user(
                f"User {index}",
                f"source-a-{index}@example.com",
                "correct-password",
                source_key="192.0.2.20",
            )

        user = create_public_user(
            "Legitimate User",
            "legitimate@example.com",
            "correct-password",
            source_key="192.0.2.21",
        )

        self.assertEqual(user["email"], "legitimate@example.com")

    def test_invalid_public_registrations_also_consume_the_source_budget(self) -> None:
        for _ in range(auth_module.PUBLIC_REGISTRATION_MAX_REQUESTS):
            with self.assertRaises(AuthError) as invalid:
                create_public_user("", "invalid", "short", source_key="192.0.2.30")
            self.assertEqual(invalid.exception.status, HTTPStatus.BAD_REQUEST)

        with self.assertRaises(AuthError) as locked:
            create_public_user(
                "Valid User",
                "valid-after-abuse@example.com",
                "correct-password",
                source_key="192.0.2.30",
            )
        self.assertEqual(locked.exception.status, HTTPStatus.TOO_MANY_REQUESTS)

    def test_login_uses_single_connection_on_success(self) -> None:
        create_user("Alice", "alice@example.com", "correct-password")

        with mock.patch("financeiro.auth.get_connection", wraps=auth_module.get_connection) as get_connection:
            login_user("alice@example.com", "correct-password", source_key="127.0.0.1")

        self.assertEqual(get_connection.call_count, 1)

    def test_login_uses_single_connection_on_invalid_password(self) -> None:
        create_user("Alice", "alice@example.com", "correct-password")

        with mock.patch("financeiro.auth.get_connection", wraps=auth_module.get_connection) as get_connection:
            with self.assertRaises(AuthError):
                login_user("alice@example.com", "wrong-password", source_key="127.0.0.1")

        self.assertEqual(get_connection.call_count, 1)

    def test_login_locks_after_repeated_failures(self) -> None:
        create_user("Alice", "alice@example.com", "correct-password")

        for _ in range(5):
            with self.assertRaises(AuthError) as failure:
                login_user("alice@example.com", "wrong-password", source_key="127.0.0.1")
            self.assertEqual(failure.exception.status, HTTPStatus.UNAUTHORIZED)

        with self.assertRaises(AuthError) as locked:
            login_user("alice@example.com", "correct-password", source_key="127.0.0.1")
        self.assertEqual(locked.exception.status, HTTPStatus.TOO_MANY_REQUESTS)

    def test_password_reset_request_is_rate_limited_without_revealing_email_existence(self) -> None:
        for _ in range(3):
            response = request_password_reset("missing@example.com", source_key="127.0.0.1")
            self.assertTrue(response["ok"])

        with self.assertRaises(AuthError) as locked:
            request_password_reset("missing@example.com", source_key="127.0.0.1")
        self.assertEqual(locked.exception.status, HTTPStatus.TOO_MANY_REQUESTS)

    def test_password_reset_email_failure_invalidates_created_token(self) -> None:
        create_user("Alice", "alice@example.com", "correct-password")

        with (
            mock.patch("financeiro.auth.send_password_reset_email", side_effect=RuntimeError("SMTP offline")),
            self.assertRaises(RuntimeError),
        ):
            request_password_reset("alice@example.com", source_key="127.0.0.1")

        with database.get_connection() as conn:
            reset = conn.execute("SELECT used_at FROM password_resets").fetchone()

        self.assertIsNotNone(reset["used_at"])

    def test_password_reset_uses_requested_users_email_config(self) -> None:
        user = create_user("Alice", "alice@example.com", "correct-password")

        with mock.patch("financeiro.auth.send_password_reset_email") as send_email:
            request_password_reset("alice@example.com", source_key="127.0.0.1")

        self.assertEqual(send_email.call_args.args[0], user["id"])
        self.assertEqual(send_email.call_args.args[1], "alice@example.com")


class HttpCachingAndCompressionTest(unittest.TestCase):
    def test_csp_allows_wasm_runtime_without_javascript_eval(self) -> None:
        policy = app.SECURITY_HEADERS["Content-Security-Policy"]

        self.assertIn("script-src 'self' 'wasm-unsafe-eval'", policy)
        self.assertNotIn("'unsafe-eval'", policy)

    def test_send_json_gzips_large_payload_when_client_accepts_it(self) -> None:
        handler = object.__new__(app.AppHandler)
        handler.headers = {"Accept-Encoding": "br, gzip"}
        handler.wfile = BytesIO()
        handler.send_response = mock.Mock()
        handler.send_header = mock.Mock()
        handler.end_headers = mock.Mock()

        handler.send_json({"items": ["x" * 2000]})

        header_calls = handler.send_header.call_args_list
        self.assertIn(mock.call("Content-Encoding", "gzip"), header_calls)
        self.assertIn(mock.call("Vary", "Accept-Encoding"), header_calls)
        decompressed = gzip.decompress(handler.wfile.getvalue()).decode("utf-8")
        self.assertIn('"items"', decompressed)

    def test_send_json_disables_caching_for_api_responses(self) -> None:
        handler = object.__new__(app.AppHandler)
        handler.headers = {}
        handler.wfile = BytesIO()
        handler.send_response = mock.Mock()
        handler.send_header = mock.Mock()
        handler.end_headers = mock.Mock()

        handler.send_json({"user": {"id": 1}})

        header_calls = handler.send_header.call_args_list
        self.assertIn(mock.call("Cache-Control", "no-store"), header_calls)
        self.assertIn(mock.call("Pragma", "no-cache"), header_calls)

    def test_authenticated_import_template_download_disables_caching(self) -> None:
        handler = object.__new__(app.AppHandler)
        handler.path = "/api/import/template?target=account"
        handler.wfile = BytesIO()
        handler.send_response = mock.Mock()
        handler.send_header = mock.Mock()
        handler.end_headers = mock.Mock()
        handler.require_user = mock.Mock(return_value={"id": 7})

        with mock.patch("app.system_import_template", return_value=b"template"):
            handler.handle_import_template_download()

        header_calls = handler.send_header.call_args_list
        self.assertIn(mock.call("Cache-Control", "no-store"), header_calls)
        self.assertIn(mock.call("Pragma", "no-cache"), header_calls)

    def test_static_file_returns_not_modified_with_matching_etag(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            web_root = Path(tmpdir)
            (web_root / "app.js").write_text("console.log('ok');\n", encoding="utf-8")
            first = object.__new__(app.AppHandler)
            first.path = "/app.js"
            first.headers = {}
            first.wfile = BytesIO()
            first.send_response = mock.Mock()
            first.send_header = mock.Mock()
            first.end_headers = mock.Mock()
            with mock.patch.object(app, "WEB_ROOT", web_root):
                first.serve_static()
            etag = next(call.args[1] for call in first.send_header.call_args_list if call.args[0] == "ETag")

            second = object.__new__(app.AppHandler)
            second.path = "/app.js"
            second.headers = {"If-None-Match": etag}
            second.wfile = BytesIO()
            second.send_response = mock.Mock()
            second.send_header = mock.Mock()
            second.end_headers = mock.Mock()
            with mock.patch.object(app, "WEB_ROOT", web_root):
                second.serve_static()

        second.send_response.assert_called_once_with(HTTPStatus.NOT_MODIFIED)
        self.assertEqual(second.wfile.getvalue(), b"")

    def test_static_file_rejects_traversal_and_control_characters(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            web_root = Path(tmpdir) / "web"
            web_root.mkdir()
            (web_root / "index.html").write_text("ok", encoding="utf-8")
            handler = object.__new__(app.AppHandler)
            handler.headers = {}
            handler.wfile = BytesIO()
            handler.send_error = mock.Mock()
            handler.send_response = mock.Mock()
            handler.send_header = mock.Mock()
            handler.end_headers = mock.Mock()

            with mock.patch.object(app, "WEB_ROOT", web_root):
                handler.path = "/../outside.txt"
                handler.serve_static()
                handler.path = "/index%0d%0aX-Injected:%20yes.html"
                handler.serve_static()

        self.assertEqual(handler.send_error.call_args_list, [
            mock.call(HTTPStatus.FORBIDDEN),
            mock.call(HTTPStatus.FORBIDDEN),
        ])
        self.assertEqual(handler.wfile.getvalue(), b"")

    def test_static_file_uses_fixed_content_type_for_user_selected_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            web_root = Path(tmpdir)
            (web_root / "app.js").write_text("console.log('ok');\n", encoding="utf-8")
            handler = object.__new__(app.AppHandler)
            handler.path = "/app.js"
            handler.headers = {}
            handler.wfile = BytesIO()
            handler.send_response = mock.Mock()
            handler.send_header = mock.Mock()
            handler.end_headers = mock.Mock()
            with mock.patch.object(app, "WEB_ROOT", web_root):
                handler.serve_static()

        self.assertIn(
            mock.call("Content-Type", "text/javascript; charset=utf-8"),
            handler.send_header.call_args_list,
        )


class IdorProtectionTest(IsolatedDatabaseTest):
    def setUp(self) -> None:
        super().setUp()
        os.environ["AI_ALLOW_PRIVATE_ENDPOINTS"] = "true"
        os.environ["AI_ALLOWED_LOCAL_ENDPOINTS"] = "127.0.0.1:11434"

    def tearDown(self) -> None:
        os.environ.pop("AI_ALLOW_PRIVATE_ENDPOINTS", None)
        os.environ.pop("AI_ALLOWED_LOCAL_ENDPOINTS", None)
        super().tearDown()

    def test_account_update_requires_owner(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        attacker = create_user("Attacker", "attacker@example.com", "strong-password")
        account = create_checking_account(owner["id"], {
            "name": "Conta principal",
            "bank_name": "Banco",
            "currency": "BRL",
            "initial_balance": "100,00",
        })

        with self.assertRaises(AccountError) as denied:
            update_checking_account(attacker["id"], str(account["id"]), {
                "name": "Conta invadida",
                "bank_name": "Banco",
                "currency": "BRL",
                "initial_balance": "100,00",
            })
        self.assertEqual(denied.exception.status, HTTPStatus.NOT_FOUND)

    def test_category_update_requires_owner(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        attacker = create_user("Attacker", "attacker@example.com", "strong-password")
        category = create_category(owner["id"], "Mercado", "expense")

        with self.assertRaises(ClassificationError) as denied:
            update_category(attacker["id"], str(category["id"]), "Outro nome")
        self.assertEqual(denied.exception.status, HTTPStatus.NOT_FOUND)

    def test_credit_card_update_requires_owner(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        attacker = create_user("Attacker", "attacker@example.com", "strong-password")
        card = create_credit_card(owner["id"], {
            "name": "Cartao",
            "issuer": "Banco",
            "currency": "BRL",
            "limit": "1000,00",
            "closing_day": "10",
            "due_day": "20",
        })

        with self.assertRaises(CreditCardError) as denied:
            update_credit_card(attacker["id"], str(card["id"]), {
                "name": "Cartao alterado",
                "issuer": "Banco",
                "currency": "BRL",
                "limit": "1000,00",
                "closing_day": "10",
                "due_day": "20",
            })
        self.assertEqual(denied.exception.status, HTTPStatus.NOT_FOUND)

    def test_credit_card_update_rejects_foreign_preferred_payment_account(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        other_user = create_user("Other", "other@example.com", "strong-password")
        foreign_account = create_checking_account(other_user["id"], {
            "name": "Conta de outro usuario",
            "bank_name": "Banco",
            "currency": "BRL",
            "initial_balance": "100,00",
        })
        card = create_credit_card(owner["id"], {
            "name": "Cartao",
            "issuer": "Banco",
            "currency": "BRL",
            "limit": "1000,00",
            "closing_day": "10",
            "due_day": "20",
        })

        with self.assertRaises(CreditCardError):
            update_credit_card(owner["id"], str(card["id"]), {
                "name": "Cartao",
                "issuer": "Banco",
                "currency": "BRL",
                "limit": "1000,00",
                "closing_day": "10",
                "due_day": "20",
                "preferred_payment_account_id": str(foreign_account["id"]),
            })

    def test_transaction_update_requires_owner(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        attacker = create_user("Attacker", "attacker@example.com", "strong-password")
        owner_account = create_checking_account(owner["id"], {
            "name": "Conta owner",
            "bank_name": "Banco",
            "currency": "BRL",
            "initial_balance": "100,00",
        })
        attacker_account = create_checking_account(attacker["id"], {
            "name": "Conta attacker",
            "bank_name": "Banco",
            "currency": "BRL",
            "initial_balance": "100,00",
        })
        transaction = create_transaction(owner["id"], transaction_payload(owner_account["id"]))

        with self.assertRaises(TransactionError) as denied:
            update_transaction(attacker["id"], str(transaction["id"]), transaction_payload(attacker_account["id"]))
        self.assertEqual(denied.exception.status, HTTPStatus.NOT_FOUND)

    def test_transaction_create_rejects_foreign_account(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        other_user = create_user("Other", "other@example.com", "strong-password")
        foreign_account = create_checking_account(other_user["id"], {
            "name": "Conta de outro usuario",
            "bank_name": "Banco",
            "currency": "BRL",
            "initial_balance": "100,00",
        })

        with self.assertRaises(TransactionError) as denied:
            create_transaction(owner["id"], transaction_payload(foreign_account["id"]))
        self.assertEqual(denied.exception.status, HTTPStatus.NOT_FOUND)

    def test_credit_card_transaction_update_requires_owner(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        attacker = create_user("Attacker", "attacker@example.com", "strong-password")
        owner_card = create_credit_card(owner["id"], credit_card_payload("Cartao owner"))
        attacker_card = create_credit_card(attacker["id"], credit_card_payload("Cartao attacker"))
        transaction = create_credit_card_transaction(owner["id"], card_transaction_payload(owner_card["id"]))

        with self.assertRaises(CreditCardError) as denied:
            update_credit_card_transaction(
                attacker["id"],
                str(transaction["id"]),
                card_transaction_payload(attacker_card["id"]),
            )
        self.assertEqual(denied.exception.status, HTTPStatus.NOT_FOUND)

    def test_credit_card_invoice_rejects_foreign_card(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        attacker = create_user("Attacker", "attacker@example.com", "strong-password")
        owner_card = create_credit_card(owner["id"], credit_card_payload("Cartao owner"))

        with self.assertRaises(CreditCardError) as denied:
            list_credit_card_invoice(attacker["id"], str(owner_card["id"]), "2026-06")
        self.assertEqual(denied.exception.status, HTTPStatus.NOT_FOUND)

    def test_spending_limit_update_requires_owner(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        attacker = create_user("Attacker", "attacker@example.com", "strong-password")
        owner_category = create_category(owner["id"], "Mercado", "expense")
        attacker_category = create_category(attacker["id"], "Mercado", "expense")
        limit = create_spending_limit(owner["id"], spending_limit_payload(owner_category["id"]))

        with self.assertRaises(SpendingLimitError) as denied:
            update_spending_limit(attacker["id"], str(limit["id"]), spending_limit_payload(attacker_category["id"]))
        self.assertEqual(denied.exception.status, HTTPStatus.NOT_FOUND)

    def test_spending_limit_create_rejects_foreign_category(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        other_user = create_user("Other", "other@example.com", "strong-password")
        foreign_category = create_category(other_user["id"], "Mercado", "expense")

        with self.assertRaises(SpendingLimitError):
            create_spending_limit(owner["id"], spending_limit_payload(foreign_category["id"]))

    def test_spending_limits_are_recurring_from_start_month(self) -> None:
        user = create_user("Alice", "alice@example.com", "strong-password")
        category = create_category(user["id"], "Restaurantes", "expense")
        create_spending_limit(user["id"], spending_limit_payload(category["id"]))

        july_limits = list_spending_limits(user["id"], "2026-07")

        self.assertEqual(len(july_limits), 1)
        self.assertEqual(july_limits[0]["month"], "2026-06")
        self.assertEqual(july_limits[0]["limit_amount"], "500.00")

    def test_spending_limits_use_latest_definition_until_month(self) -> None:
        user = create_user("Alice", "alice@example.com", "strong-password")
        category = create_category(user["id"], "Restaurantes", "expense")
        create_spending_limit(user["id"], spending_limit_payload(category["id"]))
        create_spending_limit(user["id"], {
            "month": "2026-07",
            "category_id": str(category["id"]),
            "limit_amount": "750,00",
        })

        july_limits = list_spending_limits(user["id"], "2026-07")

        self.assertEqual(len(july_limits), 1)
        self.assertEqual(july_limits[0]["month"], "2026-07")
        self.assertEqual(july_limits[0]["limit_amount"], "750.00")

    def test_editing_a_limit_in_a_later_month_preserves_the_historical_definition(self) -> None:
        user = create_user("Alice", "alice@example.com", "strong-password")
        category = create_category(user["id"], "Restaurantes", "expense")
        original = create_spending_limit(user["id"], spending_limit_payload(category["id"]))

        updated = update_spending_limit(user["id"], str(original["id"]), {
            "month": "2026-07",
            "category_id": str(category["id"]),
            "limit_amount": "750,00",
        })

        self.assertEqual(updated["month"], "2026-07")
        self.assertEqual(updated["limit_amount"], "750.00")
        june_limits = list_spending_limits(user["id"], "2026-06")
        july_limits = list_spending_limits(user["id"], "2026-07")
        self.assertEqual([(row["month"], row["limit_amount"]) for row in june_limits], [("2026-06", "500.00")])
        self.assertEqual([(row["month"], row["limit_amount"]) for row in july_limits], [("2026-07", "750.00")])

    def test_editing_an_inherited_limit_does_not_overwrite_another_future_category_limit(self) -> None:
        user = create_user("Alice", "alice@example.com", "strong-password")
        food = create_category(user["id"], "Alimentacao", "expense")
        travel = create_category(user["id"], "Viagem", "expense")
        inherited = create_spending_limit(user["id"], {
            "month": "2026-06", "category_id": str(food["id"]), "limit_amount": "500,00", "notes": "Comida",
        })
        existing_future = create_spending_limit(user["id"], {
            "month": "2026-07", "category_id": str(travel["id"]), "limit_amount": "900,00", "notes": "Ferias",
        })

        with self.assertRaises(SpendingLimitError) as conflict:
            update_spending_limit(user["id"], str(inherited["id"]), {
                "month": "2026-07", "category_id": str(travel["id"]),
                "limit_amount": "750,00", "notes": "Comida",
            })

        self.assertEqual(conflict.exception.status, HTTPStatus.CONFLICT)
        july_limits = list_spending_limits(user["id"], "2026-07")
        self.assertEqual(len(july_limits), 2)
        travel_limit = next(row for row in july_limits if row["category_id"] == travel["id"])
        self.assertEqual(travel_limit["id"], existing_future["id"])
        self.assertEqual(travel_limit["limit_amount"], "900.00")
        self.assertEqual(travel_limit["notes"], "Ferias")

    def test_future_limit_definition_remains_effective_in_following_months(self) -> None:
        user = create_user("Alice", "alice@example.com", "strong-password")
        category = create_category(user["id"], "Restaurantes", "expense")
        create_spending_limit(user["id"], {
            "month": "2026-10",
            "category_id": str(category["id"]),
            "limit_amount": "500,00",
        })
        create_spending_limit(user["id"], {
            "month": "2026-11",
            "category_id": str(category["id"]),
            "limit_amount": "750,00",
        })

        december_limits = list_spending_limits(user["id"], "2026-12")
        january_limits = list_spending_limits(user["id"], "2027-01")
        self.assertEqual([(row["month"], row["limit_amount"]) for row in december_limits], [("2026-11", "750.00")])
        self.assertEqual([(row["month"], row["limit_amount"]) for row in january_limits], [("2026-11", "750.00")])

    def test_category_evolution_rejects_foreign_category(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        attacker = create_user("Attacker", "attacker@example.com", "strong-password")
        category = create_category(owner["id"], "Mercado", "expense")

        with self.assertRaises(ClassificationError) as denied:
            get_category_evolution(attacker["id"], category["id"])
        self.assertEqual(denied.exception.status, HTTPStatus.NOT_FOUND)

    def test_portfolio_position_update_requires_owner(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        attacker = create_user("Attacker", "attacker@example.com", "strong-password")
        owner_account = create_checking_account(owner["id"], investment_account_payload("Investimentos owner"))
        attacker_account = create_checking_account(attacker["id"], investment_account_payload("Investimentos attacker"))
        create_opening_position(owner["id"], portfolio_position_payload(owner_account["id"]))

        with database.get_connection() as conn:
            position_id = conn.execute(
                "SELECT id FROM investment_opening_positions WHERE user_id = ?",
                (owner["id"],),
            ).fetchone()["id"]

        with self.assertRaises(PortfolioError) as denied:
            update_opening_position(attacker["id"], position_id, portfolio_position_payload(attacker_account["id"]))
        self.assertEqual(denied.exception.status, HTTPStatus.NOT_FOUND)

    def test_portfolio_position_create_rejects_foreign_account(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        other_user = create_user("Other", "other@example.com", "strong-password")
        foreign_account = create_checking_account(other_user["id"], investment_account_payload("Investimentos outro"))

        with self.assertRaises(PortfolioError) as denied:
            create_opening_position(owner["id"], portfolio_position_payload(foreign_account["id"]))
        self.assertEqual(denied.exception.status, HTTPStatus.NOT_FOUND)

    def test_email_config_is_isolated_per_user(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        other_user = create_user("Other", "other@example.com", "strong-password")

        save_email_config(owner["id"], email_config_payload("owner-smtp@example.com"))

        owner_status = email_config_status(owner["id"])
        other_status = email_config_status(other_user["id"])

        self.assertTrue(owner_status["configured"])
        self.assertEqual(owner_status["sender"], "owner-smtp@example.com")
        self.assertFalse(other_status["configured"])
        self.assertEqual(other_status["sender"], "")

    def test_ai_settings_store_secret_encrypted_and_hide_api_key(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")

        status = save_ai_settings(owner["id"], {
            "enabled": True,
            "provider": "openai",
            "model": "gpt-test",
            "api_key": "sk-local-secret",
        })

        self.assertTrue(status["configured"])
        self.assertTrue(status["enabled"])
        self.assertTrue(status["has_api_key"])
        self.assertNotIn("api_key", status)
        with database.get_connection() as conn:
            row = conn.execute(
                "SELECT payload_enc FROM secure_configs WHERE user_id = ? AND config_type = 'ai'",
                (owner["id"],),
            ).fetchone()
        self.assertIsNotNone(row)
        self.assertNotIn("sk-local-secret", row["payload_enc"])

        loaded = load_ai_settings(owner["id"])
        self.assertEqual(loaded["api_key"], "sk-local-secret")

    def test_secure_configs_migrate_legacy_files_and_copy_key_outside_data(self) -> None:
        owner = create_user("Owner", "legacy@example.com", "strong-password")
        legacy_key = email_config_key_path()
        legacy_path = email_config_path(owner["id"])
        save_encrypted_config(email_config_payload("legacy-smtp@example.com"), legacy_path, key_path=legacy_key)

        self.assertTrue(legacy_key.exists())
        self.assertFalse(config_key_path().exists())

        status = email_config_status(owner["id"])

        self.assertTrue(status["configured"])
        self.assertEqual(status["sender"], "legacy-smtp@example.com")
        self.assertTrue(config_key_path().exists())
        self.assertNotEqual(config_key_path(), legacy_key)
        with database.get_connection() as conn:
            row = conn.execute(
                "SELECT payload_enc, source_path FROM secure_configs WHERE user_id = ? AND config_type = 'email'",
                (owner["id"],),
            ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["source_path"], str(legacy_path))

    def test_json_storage_helpers_round_trip_without_profile_files(self) -> None:
        payload_text = encrypt_json_for_storage({
            "idade": 42,
            "objetivo_financeiro_principal": "aposentadoria",
            "possui_dependentes": True,
        })

        loaded = decrypt_json_from_storage(payload_text)

        self.assertEqual(loaded["idade"], 42)
        self.assertEqual(loaded["objetivo_financeiro_principal"], "aposentadoria")
        self.assertTrue(loaded["possui_dependentes"])
        self.assertTrue(config_key_path().exists())
        self.assertEqual(list(database.DATA_DIR.glob("consultor*.enc")), [])
        self.assertNotIn("aposentadoria", payload_text)

    def test_json_storage_helpers_can_read_payload_encrypted_with_legacy_key(self) -> None:
        legacy_key = email_config_key_path()
        payload_text = encrypt_json_for_storage({"perfil": "moderado"}, key_path=legacy_key)

        loaded = decrypt_json_from_storage(payload_text)

        self.assertEqual(loaded["perfil"], "moderado")
        self.assertTrue(config_key_path().exists())
        self.assertNotEqual(config_key_path(), legacy_key)

    def test_ai_settings_are_isolated_per_user(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")
        other_user = create_user("Other", "other@example.com", "strong-password")

        save_ai_settings(owner["id"], {
            "enabled": True,
            "provider": "custom",
            "base_url": "http://127.0.0.1:11434/v1",
            "model": "local-model",
            "api_key": "local-secret",
        })

        owner_status = ai_settings_status(owner["id"])
        other_status = ai_settings_status(other_user["id"])

        self.assertTrue(owner_status["configured"])
        self.assertEqual(owner_status["provider"], "custom")
        self.assertFalse(other_status["configured"])
        self.assertFalse(other_status["has_api_key"])

    def test_ai_settings_allow_local_provider_without_api_key(self) -> None:
        owner = create_user("Owner", "owner@example.com", "strong-password")

        status = save_ai_settings(owner["id"], {
            "enabled": True,
            "provider": "local",
            "base_url": "http://127.0.0.1:11434/v1",
            "model": "local-model",
            "auth_type": "none",
        })

        self.assertTrue(status["configured"])
        self.assertTrue(status["enabled"])
        self.assertFalse(status["has_api_key"])

    def test_ai_provider_settings_are_isolated_and_switching_restores_previous_key(self) -> None:
        owner = create_user("Owner", "providers@example.com", "strong-password")

        save_ai_settings(owner["id"], {
            "enabled": True,
            "provider": "google",
            "model": "gemini-test",
            "api_key": "gemini-secret",
        })
        save_ai_settings(owner["id"], {
            "enabled": True,
            "provider": "deepseek",
            "model": "deepseek-test",
            "api_key": "deepseek-secret",
        })

        deepseek = load_ai_settings(owner["id"])
        google_status = ai_settings_status(owner["id"], provider="google")
        self.assertEqual(deepseek["provider"], "deepseek")
        self.assertEqual(deepseek["api_key"], "deepseek-secret")
        self.assertEqual(google_status["model"], "gemini-test")
        self.assertTrue(google_status["has_api_key"])

        save_ai_settings(owner["id"], {
            "enabled": True,
            "provider": "google",
            "model": google_status["model"],
            "api_key": "",
        })
        restored = load_ai_settings(owner["id"])
        self.assertEqual(restored["provider"], "google")
        self.assertEqual(restored["api_key"], "gemini-secret")
        self.assertEqual(ai_settings_status(owner["id"], provider="deepseek")["model"], "deepseek-test")

        with database.get_connection() as conn:
            row = conn.execute(
                "SELECT payload_enc FROM secure_configs WHERE user_id = ? AND config_type = 'ai'",
                (owner["id"],),
            ).fetchone()
        self.assertNotIn("gemini-secret", row["payload_enc"])
        self.assertNotIn("deepseek-secret", row["payload_enc"])


class SessionCookieTest(unittest.TestCase):
    def test_session_cookie_is_httponly_samesite_and_not_secure_on_http(self) -> None:
        handler = object.__new__(app.AppHandler)
        with mock.patch.object(app, "PUBLIC_URL", "http://sistema-financeiro.localhost:8020"):
            cookie = handler.session_cookie("token")["Set-Cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        self.assertIn("Max-Age=2592000", cookie)
        self.assertNotIn("Secure", cookie)

    def test_session_cookie_adds_secure_on_https(self) -> None:
        handler = object.__new__(app.AppHandler)
        with mock.patch.object(app, "PUBLIC_URL", "https://financeiro.example.test"):
            cookie = handler.session_cookie("token")["Set-Cookie"]
        self.assertIn("Secure", cookie)


class SessionSecurityTest(IsolatedDatabaseTest):
    def test_session_database_stores_only_token_hash(self) -> None:
        user = create_user("Alice", "alice@example.com", "strong-password")
        token = create_session(user["id"])
        with database.get_connection() as conn:
            row = conn.execute("SELECT token_hash FROM sessions").fetchone()
            columns = {item["name"] for item in conn.execute("PRAGMA table_info(sessions)")}
        self.assertNotIn("token", columns)
        self.assertEqual(row["token_hash"], hash_session_token(token))
        self.assertIsNotNone(get_current_user(token))

    def test_existing_plaintext_sessions_are_migrated_and_remain_valid(self) -> None:
        user = create_user("Alice", "alice@example.com", "strong-password")
        token = "legacy-session-token"
        with database.get_connection() as conn:
            conn.execute("DROP TABLE sessions")
            conn.execute(
                "CREATE TABLE sessions (token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, created_at TEXT NOT NULL)"
            )
            conn.execute(
                "INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
                (token, user["id"]),
            )
            conn.execute("PRAGMA user_version = 0")
        initialize_database()
        self.assertIsNotNone(get_current_user(token))
        with database.get_connection() as conn:
            columns = {item["name"] for item in conn.execute("PRAGMA table_info(sessions)")}
        self.assertEqual(columns, {"token_hash", "user_id", "created_at", "expires_at"})

    def test_expired_session_does_not_authenticate(self) -> None:
        user = create_user("Alice", "alice@example.com", "strong-password")
        token = create_session(user["id"])
        with database.get_connection() as conn:
            conn.execute(
                "UPDATE sessions SET expires_at = datetime('now', '-1 second') WHERE token_hash = ?",
                (hash_session_token(token),),
            )
        self.assertIsNone(get_current_user(token))

    def test_password_change_revokes_all_sessions(self) -> None:
        user = create_user("Alice", "alice@example.com", "strong-password")
        first = create_session(user["id"])
        second = create_session(user["id"])
        update_user_password(user["id"], "strong-password", "new-strong-password")
        self.assertIsNone(get_current_user(first))
        self.assertIsNone(get_current_user(second))


class RequestSourceProtectionTest(unittest.TestCase):
    def test_mutation_without_origin_is_rejected(self) -> None:
        handler = object.__new__(app.AppHandler)
        handler.headers = {"Host": "sistema-financeiro.localhost:8020"}
        handler.send_json = mock.Mock()
        with (
            mock.patch.object(app, "PORT", 8020),
            mock.patch.object(app, "PUBLIC_URL", "http://sistema-financeiro.localhost:8020"),
        ):
            self.assertFalse(handler.validate_mutation_source())
        handler.send_json.assert_called_once_with(
            {"error": "Origem da requisicao nao permitida."}, HTTPStatus.FORBIDDEN
        )

    def test_local_http_does_not_warn(self) -> None:
        self.assertIsNone(app.insecure_lan_warning("127.0.0.1", "http://sistema-financeiro.localhost:8020"))

    def test_lan_http_warns_without_blocking(self) -> None:
        warning = app.insecure_lan_warning("0.0.0.0", "http://192.168.1.20:8020")
        self.assertIn("AVISO DE SEGURANCA", warning)

    def test_lan_https_does_not_warn(self) -> None:
        self.assertIsNone(app.insecure_lan_warning("0.0.0.0", "https://financeiro.example.test"))

    def test_allowed_hosts_include_local_hosts_on_expected_port(self) -> None:
        with (
            mock.patch.object(app, "PORT", 8020),
            mock.patch.object(app, "PUBLIC_URL", "http://sistema-financeiro.localhost:8020"),
        ):
            self.assertIn("sistema-financeiro.localhost:8020", app.allowed_host_values())
            self.assertIn("localhost:8020", app.allowed_host_values())
            self.assertIn("127.0.0.1:8020", app.allowed_host_values())
            self.assertIn("http://localhost:8020", app.allowed_origin_values())

    def test_public_https_url_with_port_is_allowed_as_host_and_origin(self) -> None:
        handler = object.__new__(app.AppHandler)
        with (
            mock.patch.object(app, "PORT", 8030),
            mock.patch.object(app, "PUBLIC_URL", "https://sistema-financeiro.net:8030"),
        ):
            self.assertTrue(handler.is_allowed_host("sistema-financeiro.net:8030"))
            self.assertTrue(handler.is_allowed_origin("https://sistema-financeiro.net:8030"))

    def test_disallows_unknown_origin(self) -> None:
        handler = object.__new__(app.AppHandler)
        with (
            mock.patch.object(app, "PORT", 8020),
            mock.patch.object(app, "PUBLIC_URL", "http://sistema-financeiro.localhost:8020"),
        ):
            self.assertTrue(handler.is_allowed_origin("http://sistema-financeiro.localhost:8020"))
            self.assertFalse(handler.is_allowed_origin("http://evil.example:8020"))

    def test_invalid_host_is_rejected_without_exception(self) -> None:
        handler = object.__new__(app.AppHandler)
        self.assertFalse(handler.is_allowed_host("sistema-financeiro.localhost:not-a-port"))

    def test_read_source_accepts_allowed_host_without_origin(self) -> None:
        handler = object.__new__(app.AppHandler)
        handler.headers = {"Host": "sistema-financeiro.localhost:8020"}
        handler.send_json = mock.Mock()
        with (
            mock.patch.object(app, "PORT", 8020),
            mock.patch.object(app, "PUBLIC_URL", "http://sistema-financeiro.localhost:8020"),
        ):
            self.assertTrue(handler.validate_read_source())
        handler.send_json.assert_not_called()

    def test_read_source_rejects_unknown_origin(self) -> None:
        handler = object.__new__(app.AppHandler)
        handler.headers = {
            "Host": "sistema-financeiro.localhost:8020",
            "Origin": "http://evil.example:8020",
        }
        handler.send_json = mock.Mock()
        with (
            mock.patch.object(app, "PORT", 8020),
            mock.patch.object(app, "PUBLIC_URL", "http://sistema-financeiro.localhost:8020"),
        ):
            self.assertFalse(handler.validate_read_source())
        handler.send_json.assert_called_once_with(
            {"error": "Origem da requisicao nao permitida."}, HTTPStatus.FORBIDDEN
        )


class ExactGetRouteDispatchTest(unittest.TestCase):
    def build_handler(self, path: str) -> app.AppHandler:
        handler = object.__new__(app.AppHandler)
        handler.path = path
        handler.handle_me = mock.Mock()
        handler.handle_list_accounts = mock.Mock()
        handler.handle_list_credit_cards = mock.Mock()
        handler.handle_list_transactions = mock.Mock()
        handler.serve_static = mock.Mock()
        return handler

    def test_get_collection_routes_dispatch_only_on_exact_path(self) -> None:
        cases = (
            ("/api/me", "handle_me"),
            ("/api/checking-accounts?status=archived", "handle_list_accounts"),
            ("/api/credit-cards?status=archived", "handle_list_credit_cards"),
            ("/api/transactions?month=2026-08", "handle_list_transactions"),
        )
        for path, expected_handler in cases:
            with self.subTest(path=path):
                handler = self.build_handler(path)
                handler.do_GET()
                getattr(handler, expected_handler).assert_called_once_with()
                handler.serve_static.assert_not_called()

    def test_get_prefix_collisions_do_not_dispatch_collection_handlers(self) -> None:
        cases = (
            ("/api/me/password", "handle_me"),
            ("/api/checking-accounts-invalid", "handle_list_accounts"),
            ("/api/credit-cards/123", "handle_list_credit_cards"),
            ("/api/transactions/123", "handle_list_transactions"),
        )
        for path, forbidden_handler in cases:
            with self.subTest(path=path):
                handler = self.build_handler(path)
                handler.do_GET()
                getattr(handler, forbidden_handler).assert_not_called()
                handler.serve_static.assert_called_once_with()


class FinancialHealthRouteTest(IsolatedDatabaseTest):
    def test_financial_health_score_requires_session_user(self) -> None:
        handler = object.__new__(app.AppHandler)
        handler.headers = {"Host": "sistema-financeiro.localhost:8020"}
        handler.path = "/api/financial-health-score?month=2026-07"
        handler.send_json = mock.Mock()
        with (
            mock.patch.object(app, "PORT", 8020),
            mock.patch.object(app, "PUBLIC_URL", "http://sistema-financeiro.localhost:8020"),
            mock.patch.object(app.AppHandler, "get_cookie", return_value=None),
        ):
            with self.assertRaises(app.ApiError) as error:
                handler.handle_financial_health_score()
        self.assertEqual(error.exception.status, HTTPStatus.UNAUTHORIZED)

    def test_financial_health_history_invalid_months_returns_bad_request(self) -> None:
        user = create_user("Alice", "alice@example.com", "strong-password")
        handler = object.__new__(app.AppHandler)
        handler.headers = {"Host": "sistema-financeiro.localhost:8020"}
        handler.path = "/api/financial-health-score/history?months=1000"
        handler.send_json = mock.Mock()
        with (
            mock.patch.object(app, "PORT", 8020),
            mock.patch.object(app, "PUBLIC_URL", "http://sistema-financeiro.localhost:8020"),
            mock.patch.object(app.AppHandler, "require_user", return_value=user),
        ):
            handler.handle_financial_health_score_history()
        handler.send_json.assert_called_once_with(
            {"error": "O parametro months deve estar entre 1 e 36."},
            HTTPStatus.BAD_REQUEST,
        )


class JsonBodyLimitTest(unittest.TestCase):
    def test_read_json_rejects_invalid_content_length(self) -> None:
        handler = json_handler("invalid", b"")

        with self.assertRaises(app.ApiError) as error:
            handler.read_json()

        self.assertEqual(error.exception.status, HTTPStatus.BAD_REQUEST)

    def test_read_json_rejects_oversized_body_before_reading(self) -> None:
        handler = json_handler(str(app.MAX_JSON_BODY_BYTES + 1), b"")

        with self.assertRaises(app.ApiError) as error:
            handler.read_json()

        self.assertEqual(error.exception.status, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)

    def test_read_json_accepts_body_at_configured_limit(self) -> None:
        body = b'{"ok":true}'
        handler = json_handler(str(len(body)), body)

        self.assertEqual(handler.read_json(), {"ok": True})


class DatabaseBusyErrorTest(unittest.TestCase):
    def test_detects_sqlite_database_busy_errors(self) -> None:
        self.assertTrue(app.is_database_busy_error(sqlite3.OperationalError("database is locked")))
        self.assertTrue(app.is_database_busy_error(sqlite3.OperationalError("database table is locked")))
        self.assertTrue(app.is_database_busy_error(sqlite3.OperationalError("database is busy")))

    def test_ignores_other_operational_errors(self) -> None:
        self.assertFalse(app.is_database_busy_error(sqlite3.OperationalError("no such table: users")))
        self.assertFalse(app.is_database_busy_error(RuntimeError("database is locked")))


def credit_card_payload(name: str = "Cartao") -> dict:
    return {
        "name": name,
        "issuer": "Banco",
        "currency": "BRL",
        "limit": "1000,00",
        "closing_day": "10",
        "due_day": "20",
    }


def email_config_payload(sender: str) -> dict:
    return {
        "provider": "gmail",
        "sender": sender,
        "password": "app-password",
    }


def card_transaction_payload(card_id: int) -> dict:
    return {
        "credit_card_id": str(card_id),
        "type": "expense",
        "description": "Compra",
        "amount": "10,00",
        "date": "2026-06-15",
        "invoice_month": "2026-06",
        "category": "Mercado",
    }


def investment_account_payload(name: str) -> dict:
    return {
        "name": name,
        "bank_name": "Banco",
        "account_type": "investment",
        "currency": "BRL",
        "initial_balance": "1000,00",
    }


def portfolio_position_payload(account_id: int) -> dict:
    return {
        "account_id": str(account_id),
        "asset_type": "other",
        "asset_name": "Ativo teste",
        "acquisition_date": "2026-06-15",
        "quantity": "1",
        "unit_price": "100,00",
        "total_cost": "100,00",
    }


def spending_limit_payload(category_id: int) -> dict:
    return {
        "month": "2026-06",
        "category_id": str(category_id),
        "limit_amount": "500,00",
    }


def transaction_payload(account_id: int) -> dict:
    return {
        "type": "expense",
        "description": "Compra",
        "amount": "10,00",
        "date": "2026-06-15",
        "account_id": str(account_id),
        "category": "Mercado",
    }


class MaisRetornoConfigRouteTest(IsolatedDatabaseTest):
    def _handler(self, path: str, user: dict, body: dict | None = None) -> app.AppHandler:
        handler = object.__new__(app.AppHandler)
        handler.headers = {
            "Host": "sistema-financeiro.localhost:8020",
            "Origin": "http://sistema-financeiro.localhost:8020",
        }
        handler.path = path
        handler.send_json = mock.Mock()
        handler.read_json = mock.Mock(return_value=body or {})
        return handler

    def _status_patches(self):
        return (
            mock.patch.object(app, "PORT", 8020),
            mock.patch.object(app, "PUBLIC_URL", "http://sistema-financeiro.localhost:8020"),
        )

    def _status_context(self, user: dict | None = None):
        stack = contextlib.ExitStack()
        for patch in self._status_patches():
            stack.enter_context(patch)
        if user is None:
            stack.enter_context(mock.patch.object(app.AppHandler, "get_cookie", return_value=None))
        else:
            stack.enter_context(mock.patch.object(app.AppHandler, "require_user", return_value=user))
        return stack

    def test_status_unconfigured_returns_false_flags(self) -> None:
        # spec: usuario/preferencias-abas v0.11 — critério 6
        user = create_user("MR1", "mr1@exemplo.com", "strong-password")
        handler = self._handler("/api/mais-retorno-config", user)
        with self._status_context(user):
            handler.handle_mais_retorno_config_status()
        status = handler.send_json.call_args[0][0]
        self.assertFalse(status["configured"])
        self.assertFalse(status["enabled"])
        self.assertFalse(status["has_api_key"])

    def test_status_requires_session_user(self) -> None:
        # spec: usuario/preferencias-abas v0.11 — critério 6 (proteção de rota)
        handler = self._handler("/api/mais-retorno-config", create_user("MR1B", "mr1b@exemplo.com", "strong-password"))
        with self._status_context():
            with self.assertRaises(app.ApiError) as error:
                handler.handle_mais_retorno_config_status()
        self.assertEqual(error.exception.status, HTTPStatus.UNAUTHORIZED)

    def test_save_enabled_without_key_is_rejected_and_state_unchanged(self) -> None:
        # spec: usuario/preferencias-abas v0.11 — critério 7
        user = create_user("MR2", "mr2@exemplo.com", "strong-password")
        handler = self._handler("/api/mais-retorno-config", user, body={"enabled": True})
        with self._status_context(user):
            handler.handle_save_mais_retorno_config()
        self.assertEqual(handler.send_json.call_args[0][1], HTTPStatus.BAD_REQUEST)
        self.assertIn("chave", handler.send_json.call_args[0][0]["error"])
        status_handler = self._handler("/api/mais-retorno-config", user)
        with self._status_context(user):
            status_handler.handle_mais_retorno_config_status()
        status = status_handler.send_json.call_args[0][0]
        self.assertFalse(status["configured"])
        self.assertFalse(status["enabled"])

    def test_save_with_key_never_exposes_secret(self) -> None:
        # spec: usuario/preferencias-abas v0.11 — critérios 8
        user = create_user("MR3", "mr3@exemplo.com", "strong-password")
        handler = self._handler("/api/mais-retorno-config", user, body={"enabled": True, "api_key": "mr-secreta-123"})
        with self._status_context(user):
            handler.handle_save_mais_retorno_config()
        status = handler.send_json.call_args[0][0]
        self.assertTrue(status["configured"])
        self.assertTrue(status["enabled"])
        self.assertTrue(status["has_api_key"])
        self.assertNotIn("api_key", status)
        with database.get_connection() as conn:
            row = conn.execute(
                "SELECT payload_enc FROM secure_configs WHERE user_id = ? AND config_type = 'mais_retorno'",
                (user["id"],),
            ).fetchone()
        self.assertIsNotNone(row)
        self.assertNotIn("mr-secreta-123", row["payload_enc"])

    def test_disable_keeps_encrypted_key_for_reenable(self) -> None:
        # spec: usuario/preferencias-abas v0.11 — critério 13
        user = create_user("MR4", "mr4@exemplo.com", "strong-password")
        from financeiro.secure_config import save_mais_retorno_settings
        save_mais_retorno_settings(user["id"], {"enabled": True, "api_key": "mr-secret-6789"})
        handler = self._handler("/api/mais-retorno-config", user, body={"enabled": False})
        with mock.patch.object(app.AppHandler, "require_user", return_value=user):
            handler.handle_save_mais_retorno_config()
        status = handler.send_json.call_args[0][0]
        self.assertFalse(status["enabled"])
        self.assertTrue(status["has_api_key"])


def json_handler(content_length: str, body: bytes):
    handler = object.__new__(app.AppHandler)
    handler.headers = {"Content-Length": content_length}
    handler.rfile = BytesIO(body)
    return handler


if __name__ == "__main__":
    unittest.main()
