from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from http import HTTPStatus
import json
import sqlite3
from uuid import uuid4
from urllib.parse import quote
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from financeiro.accounts import cents_to_money, empty_to_none, money_to_cents, recompute_account_balance
from financeiro.categories import ClassificationError, get_or_create_category, get_or_create_subcategory, get_or_create_tag, normalize_name
from financeiro.classification_suggestions import normalize_description
from financeiro.calendar_rules import add_months, month_end_date, normalize_iso_date
from financeiro.database import begin_immediate, get_connection, row_to_dict
from financeiro.identifiers import positive_int_id
from financeiro.money import split_cents, split_optional_cents
from financeiro.outbound_json import MAX_EXCHANGE_RATE_JSON_BYTES, OutboundJsonError, read_limited_json
from financeiro.recurrence import RECURRENCE_FREQUENCIES, SERIES_KINDS, add_recurrence

TRANSACTION_TYPES = {"income", "expense", "transfer", "investment"}
INVESTMENT_ASSET_TYPES = {"stock", "crypto", "stablecoin", "fund", "fixed_income", "private_pension", "savings", "other"}
STABLECOIN_ASSETS = {"USDC", "USDT", "DAI", "FDUSD", "PYUSD", "TUSD", "USDP", "USDE"}
FIXED_INCOME_MODES = {"pre", "post", "hybrid"}
EXCHANGE_RATE_SCALE = Decimal("1000000")
QUANTITY_SCALE = Decimal("100000000")
PTAX_RATE_URL = (
    "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
    "CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)"
    "?@moeda='{currency}'&@dataInicial='{start}'&@dataFinalCotacao='{end}'&$format=json"
)


class TransactionError(Exception):
    def __init__(self, message: str, status: HTTPStatus = HTTPStatus.BAD_REQUEST) -> None:
        self.message = message
        self.status = status
        super().__init__(message)


def list_transactions(
    user_id: int,
    month: str | None = None,
    account_id: int | None = None,
    limit: int | None = None,
    offset: int = 0,
) -> list[dict]:
    filters = ["transactions.user_id = ?", "transactions.archived_at IS NULL"]
    params: list[object] = [user_id]
    if month:
        normalized_month = normalize_month_filter(month)
        # spec: lancamentos/lancamentos v3.56 — a lista da conta transporta
        # somente a competência; saldos acumulados vêm de balance-projection.
        filters.append("transactions.date >= ? AND transactions.date <= ?")
        params.extend([f"{normalized_month}-01", month_end_date(normalized_month)])
    if account_id:
        filters.append("(transactions.account_id = ? OR transactions.destination_account_id = ?)")
        params.extend([account_id, account_id])
    where_clause = " AND ".join(filters)
    pagination = ""
    if limit is not None:
        pagination = " LIMIT ? OFFSET ?"
        params.extend([limit, offset])
    with get_connection() as conn:
        rows = conn.execute(
            f"""
            SELECT
                transactions.*,
                source.name AS account_name,
                source.currency AS account_currency,
                source.account_type AS account_type,
                destination.name AS destination_account_name,
                destination.account_type AS destination_account_type,
                destination.currency AS destination_account_currency,
                categories.name AS category_name,
                subcategories.name AS subcategory_name,
                investment_operations.asset_type AS investment_asset_type,
                investment_operations.asset_identifier AS investment_asset_identifier,
                investment_operations.asset_name AS investment_asset_name,
                investment_operations.cnpj AS investment_cnpj,
                investment_operations.quantity_micros AS investment_quantity_micros,
                investment_operations.unit_price_cents AS investment_unit_price_cents,
                investment_operations.invested_amount_cents AS investment_invested_amount_cents,
                investment_operations.brokerage_fee_cents AS investment_brokerage_fee_cents,
                investment_operations.exchange_fee_cents AS investment_exchange_fee_cents,
                investment_operations.tax_cents AS investment_tax_cents,
                investment_operations.other_costs_cents AS investment_other_costs_cents,
                investment_operations.fixed_income_mode AS investment_fixed_income_mode,
                investment_operations.fixed_income_indexer AS investment_fixed_income_indexer,
                investment_operations.fixed_income_rate_micros AS investment_fixed_income_rate_micros,
                investment_operations.fixed_income_maturity_date AS investment_fixed_income_maturity_date,
                investment_operations.emergency_reserve_eligible AS investment_emergency_reserve_eligible,
                investment_operations.savings_anniversaries_json AS investment_savings_anniversaries_json,
                CASE
                    WHEN EXISTS (
                        SELECT 1 FROM investment_redemptions r
                        WHERE r.user_id = transactions.user_id
                          AND r.transaction_id = transactions.id
                    ) THEN 1
                    WHEN transactions.type = 'income'
                        AND transactions.description LIKE 'Encerramento - %'
                        AND EXISTS (
                            SELECT 1
                            FROM investment_closed_positions p
                            WHERE p.user_id = transactions.user_id
                              AND p.account_id = transactions.account_id
                              AND substr(p.closed_at, 1, 10) = transactions.date
                              AND p.closing_value_cents = transactions.amount_cents
                        ) THEN 1
                    ELSE 0
                END AS classification_exempt,
                credit_card_payments.id AS credit_card_payment_id,
                (SELECT p.loan_id FROM loan_payment_links p WHERE p.user_id=transactions.user_id
                  AND p.transaction_id=transactions.id AND p.valid=1) AS loan_id,
                (SELECT p.revolving_loan_id FROM revolving_loan_payment_links p WHERE p.user_id=transactions.user_id
                  AND p.transaction_id=transactions.id AND p.valid=1) AS revolving_loan_id,
                GROUP_CONCAT(tags.name, '||') AS tag_names
            FROM transactions
            JOIN checking_accounts AS source
                ON source.id = transactions.account_id
                AND source.user_id = transactions.user_id
            LEFT JOIN checking_accounts AS destination
                ON destination.id = transactions.destination_account_id
                AND destination.user_id = transactions.user_id
            LEFT JOIN categories
                ON categories.id = transactions.category_id
                AND categories.user_id = transactions.user_id
            LEFT JOIN subcategories
                ON subcategories.id = transactions.subcategory_id
                AND subcategories.user_id = transactions.user_id
            LEFT JOIN investment_operations
                ON investment_operations.transaction_id = transactions.id
                AND investment_operations.user_id = transactions.user_id
            LEFT JOIN credit_card_payments
                ON credit_card_payments.transaction_id = transactions.id
                AND credit_card_payments.user_id = transactions.user_id
            LEFT JOIN transaction_tags
                ON transaction_tags.transaction_id = transactions.id
            LEFT JOIN tags
                ON tags.id = transaction_tags.tag_id
                AND tags.user_id = transactions.user_id
            WHERE {where_clause}
            GROUP BY transactions.id
            ORDER BY transactions.date DESC, transactions.id DESC
            {pagination}
            """,
            params,
        ).fetchall()
    return [format_transaction(row_to_dict(row)) for row in rows]


def normalize_month_filter(value: str) -> str:
    raw = str(value or "").strip()
    try:
        parsed = date.fromisoformat(f"{raw}-01")
    except ValueError as exc:
        raise TransactionError("Informe um mes valido.") from exc
    return parsed.strftime("%Y-%m")


MAX_LIST_LIMIT = 5000


def normalize_limit(value: object | None) -> int:
    try:
        limit = int(value or 2000)
    except (TypeError, ValueError) as exc:
        raise TransactionError("Limite invalido.") from exc
    return min(max(limit, 1), MAX_LIST_LIMIT)


def normalize_offset(value: object | None) -> int:
    try:
        return max(int(value or 0), 0)
    except (TypeError, ValueError) as exc:
        raise TransactionError("Pagina invalida.") from exc


def create_transaction(user_id: int, data: dict) -> dict:
    with get_connection() as conn:
        return create_transaction_with_conn(conn, user_id, data)


def create_transaction_with_conn(conn: sqlite3.Connection, user_id: int, data: dict) -> dict:
    transaction = normalize_transaction_payload(data)
    begin_immediate(conn)
    if (transaction.get("loan_id") or transaction.get("revolving_loan_id")) and transaction["series_kind"] != "single":
        raise TransactionError("Associe empréstimos somente a lançamentos avulsos.")
    source = get_active_account(conn, user_id, transaction["account_id"])
    if source["account_type"] == "wallet":
        force_single_transaction(transaction)
    destination = None
    if transaction["type"] == "transfer":
        destination = get_active_account(conn, user_id, transaction["destination_account_id"])
        ensure_transfer_accounts(source, destination)
        normalize_transfer_amounts(transaction, source, destination)
    exchange_rate_micros = resolve_exchange_rate_micros(
        source["currency"],
        transaction["date"],
        transaction["exchange_rate"],
    )
    category_id, subcategory_id = resolve_transaction_category(conn, user_id, transaction, destination)
    if transaction.get("use_average") and transaction["series_kind"] == "recurring":
        average_amount = average_amount_for_recurring_description(
            conn, user_id, transaction["description"], transaction["type"], category_id, subcategory_id,
            max_date=transaction["date"],
        )
        if average_amount is not None:
            transaction["average_amount_cents"] = average_amount
    occurrences = build_transaction_occurrences(transaction)
    tag_ids = [get_or_create_tag(conn, user_id, tag) for tag in transaction["tags"]]
    first_transaction_id = None
    series_id = str(uuid4()) if transaction["series_kind"] != "single" else None
    for occurrence in occurrences:
        occurrence_amount_cents = occurrence["amount_cents"]
        occurrence_destination_amount_cents = occurrence["destination_amount_cents"]
        occurrence_amount_brl_cents = convert_to_brl_cents(occurrence_amount_cents, exchange_rate_micros)
        cursor = conn.execute(
            """
            INSERT INTO transactions (
                user_id, type, description, normalized_description, amount_cents, destination_amount_cents,
                exchange_rate_micros, transfer_exchange_rate_micros, amount_brl_cents, date, account_id,
                destination_account_id, category_id, subcategory_id, series_id, series_kind, installment_index,
                installment_count, recurrence_frequency, use_average, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                transaction["type"],
                occurrence["description"],
                normalize_description(occurrence["description"]),
                occurrence_amount_cents,
                occurrence_destination_amount_cents,
                exchange_rate_micros,
                transaction["transfer_exchange_rate_micros"],
                occurrence_amount_brl_cents,
                occurrence["date"],
                source["id"],
                destination["id"] if destination else None,
                category_id,
                subcategory_id,
                series_id,
                transaction["series_kind"],
                occurrence["installment_index"],
                occurrence["installment_count"],
                transaction["recurrence_frequency"],
                1 if transaction.get("use_average") else 0,
                transaction["notes"],
            ),
        )
        if first_transaction_id is None:
            first_transaction_id = cursor.lastrowid
        replace_transaction_tags(conn, cursor.lastrowid, tag_ids)
        upsert_investment_operation(conn, user_id, cursor.lastrowid, source["id"], transaction)
    recompute_account_balance(conn, user_id, source["id"])
    if destination:
        recompute_account_balance(conn, user_id, destination["id"])
    if transaction.get("loan_id"):
        # spec: emprestimos-quitacao/emprestimos-quitacao v0.63 — critérios 24–25
        # O vínculo nasce na mesma transação do lançamento, sem criar um segundo débito.
        from financeiro.loans import link_payment_with_conn
        link_payment_with_conn(conn, user_id, transaction["loan_id"], int(first_transaction_id))
    if transaction.get("revolving_loan_id"):
        from financeiro.revolving_loans import link_payment_with_conn
        link_payment_with_conn(conn, user_id, transaction["revolving_loan_id"], int(first_transaction_id))
    return format_transaction(fetch_transaction(conn, user_id, first_transaction_id))


def update_transaction(user_id: int, transaction_id: str, data: dict) -> dict:
    normalized_id = normalize_id(transaction_id, "Lancamento nao encontrado.")
    transaction = normalize_transaction_update_payload(data)
    apply_to_future = should_apply_to_future(data)
    with get_connection() as conn:
        begin_immediate(conn)
        existing = conn.execute(
            """
            SELECT *
            FROM transactions
            WHERE id = ? AND user_id = ? AND archived_at IS NULL
            """,
            (normalized_id, user_id),
        ).fetchone()
        if not existing:
            raise TransactionError("Lancamento nao encontrado.", HTTPStatus.NOT_FOUND)
        if transaction.get("revolving_loan_id") and transaction["series_kind"] != "single":
            raise TransactionError("Associe empréstimos somente a lançamentos avulsos.")
        from financeiro.loans import invalidate_loan_payment_links, is_payable_loan_series
        invalidate_loan_payment_links(conn, user_id, normalized_id)
        from financeiro.revolving_loans import invalidate_payment_links_with_conn
        invalidate_payment_links_with_conn(conn, user_id, normalized_id)
        if "series_kind" not in data and "payment_mode" not in data:
            preserve_existing_series_metadata(transaction, existing, data)
        source = get_active_account(conn, user_id, transaction["account_id"])
        if source["account_type"] == "wallet" or transaction["type"] == "transfer":
            force_single_transaction(transaction)
        destination = None
        if transaction["type"] == "transfer":
            destination = get_active_account(conn, user_id, transaction["destination_account_id"])
            ensure_transfer_accounts(source, destination)
            normalize_transfer_amounts(transaction, source, destination)
        exchange_rate_micros = resolve_exchange_rate_micros(source["currency"], transaction["date"], transaction["exchange_rate"])
        category_id, subcategory_id = resolve_transaction_category(conn, user_id, transaction, destination)
        if transaction.get("loan_id") and transaction["series_kind"] != "single" and not is_payable_loan_series(conn, user_id, category_id, apply_to_future):
            raise TransactionError("Associe empréstimos somente a lançamentos avulsos ou a uma parcela de pagamento de empréstimo, sem aplicar a outras ocorrências.")
        tag_ids = [get_or_create_tag(conn, user_id, tag) for tag in transaction["tags"]]
        series_id = existing["series_id"]
        current_occurrence = {
            "description": transaction["description"],
            "amount_cents": transaction["amount_cents"],
            "destination_amount_cents": transaction["destination_amount_cents"],
            "date": transaction["date"],
            "installment_index": existing["installment_index"],
            "installment_count": existing["installment_count"],
        }
        additional_occurrences: list[dict] = []
        if not existing["series_id"] and transaction["series_kind"] != "single":
            if transaction.get("use_average") and transaction["series_kind"] == "recurring":
                average_amount = average_amount_for_recurring_description(
                    conn, user_id, transaction["description"], transaction["type"], category_id, subcategory_id,
                    max_date=transaction["date"],
                )
                if average_amount is not None:
                    transaction["average_amount_cents"] = average_amount
            occurrences = build_transaction_occurrences(transaction)
            current_occurrence = occurrences[0]
            additional_occurrences = occurrences[1:]
            series_id = str(uuid4())

        # spec: lancamentos/lancamentos v3.56 — criterios 46, 56, 57 e 60
        # (a cascata automatica so ocorre quando a flag de media muda no
        #  salvamento — ativada agora ou desmarcada — ou quando o usuario
        #  escolhe futuro no modal; serie com flag ativa mas inalterada e
        #  escolha "apenas este" nao propaga)
        use_average_changed = (
            "use_average" in data
            and bool(transaction.get("use_average")) != bool(existing["use_average"])
        )
        average_active = bool(transaction.get("use_average")) and existing["series_kind"] == "recurring"
        force_apply_to_future = average_active and (use_average_changed or apply_to_future)
        current_amount_brl_cents = convert_to_brl_cents(current_occurrence["amount_cents"], exchange_rate_micros)
        conn.execute(
            """
            UPDATE transactions
            SET type = ?, description = ?, normalized_description = ?, amount_cents = ?, destination_amount_cents = ?,
                exchange_rate_micros = ?, transfer_exchange_rate_micros = ?,
                amount_brl_cents = ?, date = ?, account_id = ?, destination_account_id = ?,
                category_id = ?, subcategory_id = ?, series_id = ?, series_kind = ?, installment_index = ?,
                installment_count = ?, recurrence_frequency = ?, use_average = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ? AND archived_at IS NULL
            """,
            (
                transaction["type"],
                current_occurrence["description"],
                normalize_description(current_occurrence["description"]),
                current_occurrence["amount_cents"],
                current_occurrence["destination_amount_cents"],
                exchange_rate_micros,
                transaction["transfer_exchange_rate_micros"],
                current_amount_brl_cents,
                current_occurrence["date"],
                source["id"],
                destination["id"] if destination else None,
                category_id,
                subcategory_id,
                series_id,
                transaction["series_kind"],
                current_occurrence["installment_index"],
                current_occurrence["installment_count"],
                transaction["recurrence_frequency"],
                1 if transaction.get("use_average") else 0,
                transaction["notes"],
                normalized_id,
                user_id,
            ),
        )
        replace_transaction_tags(conn, normalized_id, tag_ids)
        upsert_investment_operation(conn, user_id, normalized_id, source["id"], transaction)
        if transaction.get("loan_id"):
            # spec: lancamentos/lancamentos v3.56 — critério 61
            from financeiro.loans import link_payment_with_conn
            link_payment_with_conn(conn, user_id, transaction["loan_id"], normalized_id)
        if transaction.get("revolving_loan_id"):
            from financeiro.revolving_loans import link_payment_with_conn
            link_payment_with_conn(conn, user_id, transaction["revolving_loan_id"], normalized_id)
        if additional_occurrences:
            insert_additional_series_occurrences(
                conn, user_id, transaction, additional_occurrences, source, destination,
                exchange_rate_micros, category_id, subcategory_id, tag_ids, series_id,
            )
        if apply_to_future or (use_average_changed and average_active):
            update_future_series_transactions(conn, user_id, existing, transaction, force_apply_to_future)
        recompute_account_balance(conn, user_id, existing["account_id"])
        if existing["destination_account_id"]:
            recompute_account_balance(conn, user_id, existing["destination_account_id"])
        recompute_account_balance(conn, user_id, source["id"])
        if destination:
            recompute_account_balance(conn, user_id, destination["id"])
        row = fetch_transaction(conn, user_id, normalized_id)
    return format_transaction(row)


def update_future_series_transactions(conn, user_id: int, existing, transaction: dict, force_apply_to_future: bool = False) -> None:
    # spec: lancamentos/lancamentos v3.56 — criterios 56, 57, 59 e 60
    # (series recorrentes com use_average ativo no salvamento recalculam
    #  valores futuros pela media; demais series mantem apply_to_future)
    # spec: lancamentos/lancamentos v3.56 — criterio 7 (apply_to_future)
    # (propaga apenas para ocorrencias futuras nao conciliadas da mesma serie;
    #  o delta de data e reaplicado, nao a data absoluta, para preservar o espacamento)
    if not existing["series_id"]:
        return
    is_installment = existing["series_kind"] == "installment" or (
        existing["installment_index"] and existing["installment_count"]
    )
    if existing["series_kind"] != "recurring" and not is_installment:
        return
    date_delta = date.fromisoformat(transaction["date"]) - date.fromisoformat(existing["date"])
    future_filter = "installment_index > ?" if is_installment and existing["installment_index"] else "date > ?"
    future_marker = existing["installment_index"] if is_installment and existing["installment_index"] else existing["date"]
    future_rows = conn.execute(
        f"""
        SELECT *
        FROM transactions
        WHERE user_id = ? AND archived_at IS NULL
            AND series_id = ? AND id <> ? AND reconciled_at IS NULL
            AND {future_filter}
        ORDER BY date ASC, id ASC
        """,
        (user_id, existing["series_id"], existing["id"], future_marker),
    ).fetchall()
    if not future_rows:
        return
    source = get_active_account(conn, user_id, transaction["account_id"])
    destination = None
    if transaction["type"] == "transfer":
        destination = get_active_account(conn, user_id, transaction["destination_account_id"])
        ensure_transfer_accounts(source, destination)
        normalize_transfer_amounts(transaction, source, destination)
    exchange_rate_micros = resolve_exchange_rate_micros(
        source["currency"],
        transaction["date"],
        transaction["exchange_rate"],
    )
    category_id, subcategory_id = resolve_transaction_category(conn, user_id, transaction, destination)
    # spec: lancamentos/lancamentos v3.56 — criterios 56, 57 e 59
    # (quando use_average estiver ativo no salvamento, recalcula o valor da serie pela media)
    if force_apply_to_future and existing["series_kind"] == "recurring":
        average_amount = average_amount_for_recurring_description(
            conn, user_id, transaction["description"], transaction["type"], category_id, subcategory_id,
            max_date=existing["date"],
        )
        if average_amount is not None:
            transaction["amount_cents"] = average_amount
            normalize_transfer_amounts(transaction, source, destination)
    amount_brl_cents = convert_to_brl_cents(transaction["amount_cents"], exchange_rate_micros)
    tag_ids = [get_or_create_tag(conn, user_id, tag) for tag in transaction["tags"]]
    destination_id = destination["id"] if destination else None
    conn.execute("SAVEPOINT future_series_update")
    try:
        apply_future_series_updates(
            conn,
            user_id,
            future_rows,
            transaction,
            date_delta,
            source,
            destination_id,
            exchange_rate_micros,
            amount_brl_cents,
            category_id,
            subcategory_id,
            tag_ids,
        )
    except Exception:
        conn.execute("ROLLBACK TO SAVEPOINT future_series_update")
        raise
    finally:
        conn.execute("RELEASE SAVEPOINT future_series_update")


def apply_future_series_updates(
    conn,
    user_id: int,
    future_rows,
    transaction: dict,
    date_delta: timedelta,
    source,
    destination_id: int | None,
    exchange_rate_micros: int,
    amount_brl_cents: int,
    category_id: int | None,
    subcategory_id: int | None,
    tag_ids: list[int],
) -> None:
    for row in future_rows:
        row_date = date.fromisoformat(row["date"])
        future_transaction = {**transaction, "date": (row_date + date_delta).isoformat()}
        conn.execute(
            """
            UPDATE transactions
            SET type = ?, description = ?, normalized_description = ?, amount_cents = ?, destination_amount_cents = ?,
                exchange_rate_micros = ?, transfer_exchange_rate_micros = ?,
                amount_brl_cents = ?, date = ?, account_id = ?, destination_account_id = ?,
                category_id = ?, subcategory_id = ?, use_average = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ? AND archived_at IS NULL
            """,
            (
                future_transaction["type"],
                future_transaction["description"],
                normalize_description(future_transaction["description"]),
                future_transaction["amount_cents"],
                future_transaction["destination_amount_cents"],
                exchange_rate_micros,
                future_transaction["transfer_exchange_rate_micros"],
                amount_brl_cents,
                future_transaction["date"],
                source["id"],
                destination_id,
                category_id,
                subcategory_id,
                1 if transaction.get("use_average") else 0,
                future_transaction["notes"],
                row["id"],
                user_id,
            ),
        )
        replace_transaction_tags(conn, row["id"], tag_ids)
        upsert_investment_operation(conn, user_id, row["id"], source["id"], future_transaction)
    affected_account_ids = {row["account_id"] for row in future_rows}
    affected_account_ids.update(row["destination_account_id"] for row in future_rows if row["destination_account_id"])
    affected_account_ids.add(source["id"])
    if destination_id:
        affected_account_ids.add(destination_id)
    for affected_account_id in affected_account_ids:
        recompute_account_balance(conn, user_id, affected_account_id)


def insert_additional_series_occurrences(
    conn,
    user_id: int,
    transaction: dict,
    occurrences: list[dict],
    source,
    destination,
    exchange_rate_micros: int,
    category_id: int | None,
    subcategory_id: int | None,
    tag_ids: list[int],
    series_id: str,
) -> None:
    # spec: lancamentos/lancamentos v3.56 — critério 47
    # (editar um lançamento avulso para parcelado/recorrente reaproveita a
    # ocorrência atual como primeira parcela e cria somente as próximas)
    for occurrence in occurrences:
        amount_brl_cents = convert_to_brl_cents(occurrence["amount_cents"], exchange_rate_micros)
        cursor = conn.execute(
            """
            INSERT INTO transactions (
                user_id, type, description, normalized_description, amount_cents, destination_amount_cents,
                exchange_rate_micros, transfer_exchange_rate_micros, amount_brl_cents, date, account_id,
                destination_account_id, category_id, subcategory_id, series_id, series_kind, installment_index,
                installment_count, recurrence_frequency, use_average, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                transaction["type"],
                occurrence["description"],
                normalize_description(occurrence["description"]),
                occurrence["amount_cents"],
                occurrence["destination_amount_cents"],
                exchange_rate_micros,
                transaction["transfer_exchange_rate_micros"],
                amount_brl_cents,
                occurrence["date"],
                source["id"],
                destination["id"] if destination else None,
                category_id,
                subcategory_id,
                series_id,
                transaction["series_kind"],
                occurrence["installment_index"],
                occurrence["installment_count"],
                transaction["recurrence_frequency"],
                1 if transaction.get("use_average") else 0,
                transaction["notes"],
            ),
        )
        replace_transaction_tags(conn, cursor.lastrowid, tag_ids)
        upsert_investment_operation(conn, user_id, cursor.lastrowid, source["id"], transaction)


def preserve_existing_series_metadata(transaction: dict, existing, data: dict) -> None:
    transaction["series_kind"] = existing["series_kind"] or "single"
    transaction["installment_count"] = existing["installment_count"]
    transaction["recurrence_frequency"] = existing["recurrence_frequency"]
    transaction["recurrence_count"] = existing["installment_count"]
    # spec: lancamentos/lancamentos v3.56 — criterio 52
    # (a flag de media so e herdada da serie quando o payload nao a envia;
    #  ao editar um recorrente, o frontend envia o estado do checkbox explicitamente)
    if "use_average" not in data:
        transaction["use_average"] = bool(existing["use_average"])


def delete_transaction(user_id: int, transaction_id: str, apply_to_future: bool = False) -> None:
    with get_connection() as conn:
        begin_immediate(conn)
        transaction = conn.execute(
            """
            SELECT *
            FROM transactions
            WHERE id = ? AND user_id = ? AND archived_at IS NULL
            """,
            (transaction_id, user_id),
        ).fetchone()
        if not transaction:
            raise TransactionError("Lancamento nao encontrado.", HTTPStatus.NOT_FOUND)
        transactions = [transaction, *future_transactions_to_delete(conn, user_id, transaction, apply_to_future)]
        transaction_ids = [item["id"] for item in transactions]
        from financeiro.loans import invalidate_loan_payment_links
        from financeiro.revolving_loans import invalidate_payment_links_with_conn
        for linked_transaction_id in transaction_ids:
            invalidate_loan_payment_links(conn, user_id, linked_transaction_id)
            invalidate_payment_links_with_conn(conn, user_id, linked_transaction_id)
        conn.execute(
            f"""
            DELETE FROM transactions
            WHERE user_id = ? AND id IN ({",".join("?" for _ in transaction_ids)})
            """,
            (user_id, *transaction_ids),
        )
        affected_account_ids = {item["account_id"] for item in transactions}
        affected_account_ids.update(item["destination_account_id"] for item in transactions if item["destination_account_id"])
        for affected_account_id in affected_account_ids:
            recompute_account_balance(conn, user_id, affected_account_id)


def future_transactions_to_delete(conn, user_id: int, transaction, apply_to_future: bool):
    # spec: lancamentos/lancamentos v3.56 — criterio 6 (scope=future)
    # (so remove ocorrencias futuras ainda nao conciliadas da mesma serie;
    #  uma vez conciliada, a ocorrencia fica fora do alcance da exclusao em cascata)
    if not apply_to_future or not transaction["series_id"]:
        return []
    is_installment = transaction["series_kind"] == "installment" or (
        transaction["installment_index"] and transaction["installment_count"]
    )
    if transaction["series_kind"] != "recurring" and not is_installment:
        return []
    future_filter = "installment_index > ?" if is_installment and transaction["installment_index"] else "date > ?"
    future_marker = transaction["installment_index"] if is_installment and transaction["installment_index"] else transaction["date"]
    return conn.execute(
        f"""
        SELECT *
        FROM transactions
        WHERE user_id = ? AND archived_at IS NULL
            AND series_id = ? AND id <> ? AND reconciled_at IS NULL
            AND {future_filter}
        ORDER BY date ASC, id ASC
        """,
        (user_id, transaction["series_id"], transaction["id"], future_marker),
    ).fetchall()


def set_transaction_reconciled(user_id: int, transaction_id: str, reconciled: bool) -> dict:
    with get_connection() as conn:
        from financeiro.loans import invalidate_loan_payment_links, recognize_loan_payment_with_conn
        from financeiro.revolving_loans import invalidate_payment_links_with_conn, recognize_payment_with_conn
        begin_immediate(conn)
        existing = conn.execute(
            "SELECT reconciled_at FROM transactions WHERE id=? AND user_id=? AND archived_at IS NULL",
            (transaction_id, user_id),
        ).fetchone()
        if not existing:
            raise TransactionError("Lancamento nao encontrado.", HTTPStatus.NOT_FOUND)
        if not reconciled:
            invalidate_loan_payment_links(conn, user_id, int(transaction_id))
            invalidate_payment_links_with_conn(conn, user_id, int(transaction_id))
        cursor = conn.execute(
            """
            UPDATE transactions
            SET reconciled_at = CASE WHEN ? THEN CURRENT_TIMESTAMP ELSE NULL END,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ? AND archived_at IS NULL
            """,
            (1 if reconciled else 0, transaction_id, user_id),
        )
        if cursor.rowcount == 0:
            raise TransactionError("Lancamento nao encontrado.", HTTPStatus.NOT_FOUND)
        if reconciled and not existing["reconciled_at"]:
            recognize_loan_payment_with_conn(conn, user_id, int(transaction_id))
            recognize_payment_with_conn(conn, user_id, int(transaction_id))
        row = fetch_transaction(conn, user_id, int(transaction_id))
    return format_transaction(row)


def normalize_transaction_payload(data: dict) -> dict:
    transaction_type = str(data.get("type", "")).strip().lower()
    description = str(data.get("description", "")).strip()
    transaction_date = normalize_date(data.get("date"))
    if transaction_type not in TRANSACTION_TYPES:
        raise TransactionError("Tipo de lancamento invalido.")
    if not description:
        raise TransactionError("Informe a descricao do lancamento.")
    account_id = normalize_id(data.get("account_id"), "Informe a conta.")
    destination_account_id = None
    if transaction_type == "transfer":
        destination_account_id = normalize_id(data.get("destination_account_id"), "Informe a conta de destino.")
    amount_cents = money_to_cents(data.get("amount", "0"))
    if amount_cents <= 0:
        raise TransactionError("Informe um valor maior que zero.")
    loan_id = normalize_id(data.get("loan_id"), "Empréstimo inválido.") if str(data.get("loan_id") or "").strip() else None
    revolving_loan_id = normalize_id(data.get("revolving_loan_id"), "Dívida rotativa inválida.") if str(data.get("revolving_loan_id") or "").strip() else None
    if loan_id and revolving_loan_id:
        raise TransactionError("Associe o lançamento a apenas um contrato.")
    return {
        "type": transaction_type,
        "description": description,
        "amount_cents": amount_cents,
        "destination_amount_cents": money_to_cents(data.get("destination_amount", "0")) if str(data.get("destination_amount") or "").strip() else 0,
        "transfer_exchange_rate": data.get("transfer_exchange_rate"),
        "transfer_exchange_rate_micros": 0,
        "date": transaction_date,
        "account_id": account_id,
        "destination_account_id": destination_account_id,
        "exchange_rate": data.get("exchange_rate_to_brl") or data.get("exchange_rate"),
        "category": normalize_transaction_category(transaction_type, data.get("category")),
        "loan_id": loan_id,
        "revolving_loan_id": revolving_loan_id,
        "subcategory": normalize_optional_name(data.get("subcategory")) if transaction_type != "transfer" else None,
        "tags": normalize_optional_tags(data.get("tags") or data.get("tag")),
        "notes": empty_to_none(data.get("notes")),
        "investment_operation": normalize_investment_operation(data, amount_cents, transaction_type),
        **normalize_series_payload(data),
    }


def normalize_transaction_update_payload(data: dict) -> dict:
    return normalize_transaction_payload(data)


def normalize_transaction_category(transaction_type: str, value: object) -> str | None:
    if transaction_type == "transfer":
        return None
    return normalize_name(value, "Informe a categoria.")


def should_apply_to_future(data: dict) -> bool:
    return str(data.get("apply_to_future") or "").strip().lower() in {"1", "true", "yes", "sim"}


def normalize_series_payload(data: dict) -> dict:
    series_kind = str(data.get("series_kind") or data.get("payment_mode") or "single").strip().lower()
    if series_kind not in SERIES_KINDS:
        raise TransactionError("Tipo de repeticao invalido.")
    installment_count = None
    recurrence_frequency = None
    recurrence_count = None
    use_average = normalize_flag(data.get("use_average"))
    if series_kind == "installment":
        installment_count = normalize_count(data.get("installment_count"), "Informe a quantidade de parcelas.", maximum=120)
    if series_kind == "recurring":
        recurrence_frequency = str(data.get("recurrence_frequency", "")).strip().lower()
        if recurrence_frequency not in RECURRENCE_FREQUENCIES:
            raise TransactionError("Informe a frequencia da recorrencia.")
        # spec: lancamentos/lancamentos v3.56 — critérios 24 e 25
        # (recorrentes usam 120 ocorrencias automaticamente quando o campo nao e enviado;
        #  o campo nao e mais exibido no formulario, mas a API mantem compatibilidade)
        raw_count = str(data.get("recurrence_count") or "").strip()
        recurrence_count = normalize_count(raw_count, "Informe a quantidade de ocorrencias.", maximum=240) if raw_count else 120
    return {
        "series_kind": series_kind,
        "installment_count": installment_count,
        "recurrence_frequency": recurrence_frequency,
        "recurrence_count": recurrence_count,
        "use_average": use_average,
    }


def normalize_count(value: object, message: str, maximum: int) -> int:
    try:
        count = int(str(value or "").strip())
    except ValueError as exc:
        raise TransactionError(message) from exc
    if count < 2:
        raise TransactionError(message)
    if count > maximum:
        raise TransactionError("Quantidade de repeticoes muito alta.")
    return count


def force_single_transaction(transaction: dict) -> None:
    transaction["series_kind"] = "single"
    transaction["installment_count"] = None
    transaction["recurrence_frequency"] = None
    transaction["recurrence_count"] = None


def normalize_investment_operation(data: dict, amount_cents: int, transaction_type: str) -> dict | None:
    if transaction_type != "investment":
        return None
    category = str(data.get("category") or "").strip()
    subcategory = str(data.get("subcategory") or "").strip()
    normalized_asset_hint = normalize_investment_asset_hint(category, subcategory, data.get("investment_asset_identifier"))
    if "poupanca" in normalized_asset_hint:
        asset_type = "savings"
    elif category == "Previdência Privada" or "previdencia privada" in normalized_asset_hint or "pgbl" in normalized_asset_hint or "vgbl" in normalized_asset_hint:
        asset_type = "private_pension"
    elif category == "Renda Variável":
        asset_type = "stock"
    elif category == "Criptoativos":
        identifier = str(data.get("investment_asset_identifier") or "").strip().upper().replace("/", "-").split("-", 1)[0]
        asset_type = "stablecoin" if identifier in STABLECOIN_ASSETS else "crypto"
    elif category == "Fundos de Investimentos":
        asset_type = "fund"
    elif category == "Renda Fixa":
        asset_type = "fixed_income"
    else:
        asset_type = "other"
    fixed_income_mode = normalize_optional_key(data.get("investment_fixed_income_mode"))
    if fixed_income_mode and fixed_income_mode not in FIXED_INCOME_MODES:
        raise TransactionError("Modalidade de renda fixa invalida.")
    invested_amount_cents = money_to_cents(data.get("investment_amount", "0")) if str(data.get("investment_amount") or "").strip() else amount_cents
    asset_identifier = empty_to_none(data.get("investment_asset_identifier"))
    if asset_type == "savings":
        asset_identifier = "POUPANCA"
    return {
        "asset_type": asset_type,
        "asset_identifier": asset_identifier,
        "asset_name": empty_to_none(data.get("investment_asset_name")),
        "cnpj": empty_to_none(data.get("investment_cnpj")),
        "quantity_micros": decimal_to_micros(data.get("investment_quantity"), scale=QUANTITY_SCALE),
        "unit_price_cents": money_to_cents(data.get("investment_unit_price", "0")) if str(data.get("investment_unit_price") or "").strip() else 0,
        "invested_amount_cents": invested_amount_cents,
        "brokerage_fee_cents": money_to_cents(data.get("investment_brokerage_fee", "0")) if str(data.get("investment_brokerage_fee") or "").strip() else 0,
        "exchange_fee_cents": money_to_cents(data.get("investment_exchange_fee", "0")) if str(data.get("investment_exchange_fee") or "").strip() else 0,
        "tax_cents": money_to_cents(data.get("investment_tax", "0")) if str(data.get("investment_tax") or "").strip() else 0,
        "other_costs_cents": money_to_cents(data.get("investment_other_costs", "0")) if str(data.get("investment_other_costs") or "").strip() else 0,
        "fixed_income_mode": fixed_income_mode,
        "fixed_income_indexer": empty_to_none(data.get("investment_fixed_income_indexer")),
        "fixed_income_rate_micros": decimal_to_micros(data.get("investment_fixed_income_rate")),
        "fixed_income_maturity_date": normalize_optional_date(data.get("investment_fixed_income_maturity_date")),
        "emergency_reserve_eligible": normalize_investment_emergency_reserve_eligible(data, asset_type),
        "savings_anniversaries_json": serialize_savings_anniversary(data.get("date"), invested_amount_cents) if asset_type == "savings" else None,
    }


def normalize_investment_asset_hint(category: str, subcategory: str, asset_identifier: object) -> str:
    raw = " ".join(
        str(value or "").strip().lower()
        for value in (category, subcategory, asset_identifier)
        if str(value or "").strip()
    )
    replacements = str.maketrans("áàâãéêíóôõúç", "aaaaeeiooouc")
    return raw.translate(replacements)


def normalize_investment_emergency_reserve_eligible(data: dict, asset_type: str) -> int:
    # spec: investimentos/investimentos-portfolio v2.75 — critérios 21 e 23
    if asset_type not in {"fixed_income", "savings"}:
        return 0
    return 1 if str(data.get("investment_emergency_reserve_eligible") or "").strip().lower() in {"1", "true", "on", "yes"} else 0


def serialize_savings_anniversary(transaction_date: object, amount_cents: int) -> str | None:
    if amount_cents <= 0:
        return None
    anniversary_date = normalize_date(transaction_date)
    return json.dumps([{"date": anniversary_date, "amount_cents": amount_cents}], ensure_ascii=True)


def normalize_optional_key(value: object) -> str | None:
    raw = str(value or "").strip().lower()
    return raw or None


def normalize_flag(value: object) -> bool:
    raw = str(value or "").strip().lower()
    return raw in {"1", "true", "yes", "sim", "on"}


def decimal_to_micros(value: object, *, scale: Decimal = EXCHANGE_RATE_SCALE) -> int:
    raw = str(value or "").strip()
    if not raw:
        return 0
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    try:
        decimal_value = Decimal(raw)
    except InvalidOperation as exc:
        raise TransactionError("Informe um numero valido nos detalhes do investimento.") from exc
    if decimal_value < 0:
        raise TransactionError("Informe valores positivos nos detalhes do investimento.")
    return int((decimal_value * scale).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def average_amount_for_recurring_description(
    conn: sqlite3.Connection,
    user_id: int,
    description: str,
    transaction_type: str,
    category_id: int | None,
    subcategory_id: int | None,
    max_date: str | None = None,
) -> int | None:
    # spec: lancamentos/lancamentos v3.56 — critério 27
    # (media dos ultimos 12 lancamentos anteriores ou na data de corte; ao recalcular
    #  uma serie, os lancamentos futuros da propria serie nao devem influenciar a media)
    normalized = normalize_description(description)
    params: list[object] = [user_id, transaction_type, normalized]
    category_filter = ""
    if category_id is not None:
        category_filter = "AND category_id = ?"
        params.append(category_id)
    subcategory_filter = ""
    if subcategory_id is not None:
        subcategory_filter = "AND subcategory_id = ?"
        params.append(subcategory_id)
    date_filter = ""
    if max_date:
        date_filter = "AND date <= ?"
        params.append(max_date)
    rows = conn.execute(
        f"""
        SELECT amount_cents
        FROM (
            SELECT amount_cents, date, id, category_id, subcategory_id
            FROM transactions
            WHERE user_id = ? AND type = ? AND archived_at IS NULL
                AND normalized_description = ?
                {category_filter}
                {subcategory_filter}
                {date_filter}
            UNION ALL
            SELECT amount_cents, date, id, category_id, subcategory_id
            FROM credit_card_transactions
            WHERE user_id = ? AND type = ? AND archived_at IS NULL
                AND normalized_description = ?
                {category_filter}
                {subcategory_filter}
                {date_filter}
        )
        ORDER BY date DESC, id DESC
        LIMIT 12
        """,
        params + [user_id, transaction_type, normalized, *params[3:]],
    ).fetchall()
    if not rows:
        return None
    values = [int(row["amount_cents"]) for row in rows]
    return int(sum(values) / len(values))


def build_transaction_occurrences(transaction: dict) -> list[dict]:
    # spec: lancamentos/lancamentos v3.56 — regra de parcelamento/recorrencia (secao "Regras de negocio")
    # (parcelado: valor informado e o TOTAL, dividido entre as parcelas via split_cents;
    #  recorrente: cada ocorrencia mantem o valor informado integralmente — nao dividir)
    start_date = date.fromisoformat(transaction["date"])
    if transaction["series_kind"] == "installment":
        amounts = split_cents(transaction["amount_cents"], transaction["installment_count"])
        destination_amounts = split_optional_cents(transaction["destination_amount_cents"], transaction["installment_count"])
        return [
            {
                "date": add_months(start_date, index).isoformat(),
                "description": f"{transaction['description']} ({index + 1}/{transaction['installment_count']})",
                "amount_cents": amounts[index],
                "destination_amount_cents": destination_amounts[index],
                "installment_index": index + 1,
                "installment_count": transaction["installment_count"],
            }
            for index in range(transaction["installment_count"])
        ]
    if transaction["series_kind"] == "recurring":
        amount_cents = transaction["amount_cents"]
        if transaction.get("use_average") and transaction.get("average_amount_cents") is not None:
            amount_cents = transaction["average_amount_cents"]
        destination_amount_cents = transaction["destination_amount_cents"]
        if destination_amount_cents and destination_amount_cents != transaction["amount_cents"]:
            ratio = Decimal(destination_amount_cents) / Decimal(transaction["amount_cents"])
            destination_amount_cents = int((Decimal(amount_cents) * ratio).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return [
            {
                "date": add_recurrence(start_date, transaction["recurrence_frequency"], index).isoformat(),
                "description": transaction["description"],
                "amount_cents": amount_cents,
                "destination_amount_cents": destination_amount_cents,
                "installment_index": None,
                "installment_count": transaction["recurrence_count"],
            }
            for index in range(transaction["recurrence_count"])
        ]
    return [{
        "date": transaction["date"],
        "description": transaction["description"],
        "amount_cents": transaction["amount_cents"],
        "destination_amount_cents": transaction["destination_amount_cents"],
        "installment_index": None,
        "installment_count": None,
    }]


def normalize_id(value: object, message: str) -> int:
    try:
        return positive_int_id(value)
    except ValueError as exc:
        raise TransactionError(message) from exc


def normalize_date(value: object) -> str:
    try:
        return normalize_iso_date(value)
    except ValueError as exc:
        raise TransactionError("Informe uma data valida.") from exc


def normalize_optional_date(value: object) -> str | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        return normalize_iso_date(raw)
    except ValueError as exc:
        raise TransactionError("Informe uma data valida.") from exc


def get_active_account(conn, user_id: int, account_id: int):
    account = conn.execute(
        """
        SELECT id, currency, account_type
        FROM checking_accounts
        WHERE id = ? AND user_id = ? AND archived_at IS NULL
        """,
        (account_id, user_id),
    ).fetchone()
    if not account:
        raise TransactionError("Conta nao encontrada.", HTTPStatus.NOT_FOUND)
    return account


def get_exchange_rate_to_brl(currency: str, transaction_date: str | None = None) -> Decimal:
    normalized_currency = str(currency or "BRL").strip().upper()
    if normalized_currency == "BRL":
        return Decimal("1")
    query_date = normalize_date(transaction_date) if transaction_date else date.today().isoformat()
    url = ptax_period_url(normalized_currency, query_date)
    request = Request(url, headers={"User-Agent": "SistemaFinanceiro/0.1"})
    try:
        with urlopen(request, timeout=5) as response:
            payload = read_limited_json(response, max_bytes=MAX_EXCHANGE_RATE_JSON_BYTES)
    except (HTTPError, URLError, TimeoutError, OutboundJsonError) as exc:
        raise TransactionError("Nao foi possivel consultar a PTAX. Informe a cotacao manualmente.") from exc
    try:
        quotes = payload.get("value") or []
        latest = sorted(quotes, key=lambda item: str(item.get("dataHoraCotacao") or ""))[-1]
        return parse_exchange_rate(latest["cotacaoVenda"])
    except (KeyError, TypeError, InvalidOperation) as exc:
        raise TransactionError("PTAX nao encontrada para esta moeda/data. Informe a cotacao manualmente.") from exc


def ptax_period_url(currency: str, transaction_date: str) -> str:
    end_date = date.fromisoformat(normalize_date(transaction_date))
    start_date = end_date - timedelta(days=10)
    return PTAX_RATE_URL.format(
        currency=quote(currency, safe=""),
        start=start_date.strftime("%m-%d-%Y"),
        end=end_date.strftime("%m-%d-%Y"),
    )


def resolve_exchange_rate_micros(currency: str, transaction_date: str, raw_rate: object) -> int:
    normalized_currency = str(currency or "BRL").strip().upper()
    if normalized_currency == "BRL":
        return rate_to_micros(Decimal("1"))
    if str(raw_rate or "").strip():
        return rate_to_micros(parse_exchange_rate(raw_rate))
    return rate_to_micros(get_exchange_rate_to_brl(normalized_currency, transaction_date))


def parse_exchange_rate(value: object) -> Decimal:
    raw = str(value or "").strip()
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    try:
        rate = Decimal(raw).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    except InvalidOperation as exc:
        raise TransactionError("Cotacao invalida.") from exc
    if rate <= 0:
        raise TransactionError("Informe uma cotacao maior que zero.")
    return rate


def rate_to_micros(rate: Decimal) -> int:
    return int((rate * EXCHANGE_RATE_SCALE).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def micros_to_rate(micros: int) -> str:
    rate = Decimal(micros) / EXCHANGE_RATE_SCALE
    return f"{rate:.6f}"


def convert_to_brl_cents(amount_cents: int, exchange_rate_micros: int) -> int:
    amount = Decimal(amount_cents) * Decimal(exchange_rate_micros) / EXCHANGE_RATE_SCALE
    return int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def ensure_transfer_accounts(source, destination) -> None:
    if source["id"] == destination["id"]:
        raise TransactionError("Informe contas diferentes para transferencia.")


def normalize_transfer_amounts(transaction: dict, source, destination) -> None:
    if transaction["type"] != "transfer":
        transaction["destination_amount_cents"] = 0
        transaction["transfer_exchange_rate_micros"] = 0
        return
    if source["currency"] == destination["currency"]:
        transaction["destination_amount_cents"] = transaction["amount_cents"]
        transaction["transfer_exchange_rate_micros"] = rate_to_micros(Decimal("1"))
        return
    if transaction["destination_amount_cents"] <= 0 and str(transaction.get("transfer_exchange_rate") or "").strip():
        rate_micros = rate_to_micros(parse_exchange_rate(transaction["transfer_exchange_rate"]))
        transaction["transfer_exchange_rate_micros"] = rate_micros
        transaction["destination_amount_cents"] = convert_to_brl_cents(transaction["amount_cents"], rate_micros)
        return
    if transaction["destination_amount_cents"] <= 0:
        raise TransactionError("Informe o valor que entra na conta de destino.")
    rate = Decimal(transaction["destination_amount_cents"]) / Decimal(transaction["amount_cents"])
    transaction["transfer_exchange_rate_micros"] = rate_to_micros(rate)


def resolve_transaction_category(conn, user_id: int, transaction: dict, destination) -> tuple[int | None, int | None]:
    if not transaction["category"]:
        return None, None
    category_group_type = transaction_category_group(conn, user_id, transaction["type"], destination, transaction["category"])
    category_id = get_or_create_category(conn, user_id, transaction["category"], category_group_type)
    subcategory_id = get_or_create_subcategory(conn, user_id, category_id, transaction["subcategory"])
    return category_id, subcategory_id


def transaction_category_group(conn, user_id: int, transaction_type: str, destination, category_name: str) -> str:
    if transaction_type == "income":
        return "income"
    if transaction_type == "investment":
        return "investment"
    if transaction_type == "transfer":
        if destination and destination["account_type"] == "investment":
            return "investment"
        if category_name:
            row = conn.execute(
                "SELECT 1 FROM categories WHERE user_id = ? AND group_type = 'investment' AND name = ?",
                (user_id, category_name.strip()),
            ).fetchone()
            if row:
                return "investment"
    return "expense"


def replace_transaction_tags(conn, transaction_id: int, tag_ids: list[int]) -> None:
    conn.execute("DELETE FROM transaction_tags WHERE transaction_id = ?", (transaction_id,))
    conn.executemany(
        "INSERT OR IGNORE INTO transaction_tags (transaction_id, tag_id) VALUES (?, ?)",
        [(transaction_id, tag_id) for tag_id in tag_ids],
    )


def upsert_investment_operation(conn, user_id: int, transaction_id: int, account_id: int, transaction: dict) -> None:
    operation = transaction.get("investment_operation")
    if transaction["type"] != "investment" or not operation:
        conn.execute("DELETE FROM investment_operations WHERE transaction_id = ?", (transaction_id,))
        return
    if operation["emergency_reserve_eligible"]:
        existing = conn.execute(
            "SELECT id FROM investment_operations WHERE transaction_id = ? AND user_id = ?",
            (transaction_id, user_id),
        ).fetchone()
        if existing:
            from financeiro.financial_goals import FinancialGoalError, ensure_not_linked_to_financial_goal

            try:
                ensure_not_linked_to_financial_goal(conn, user_id, "investment_operation", existing["id"])
            except FinancialGoalError as exc:
                raise TransactionError(exc.message, exc.status) from exc
    conn.execute(
        """
        INSERT INTO investment_operations (
            user_id, transaction_id, account_id, asset_type, asset_identifier, asset_name, cnpj,
            quantity_micros, unit_price_cents, invested_amount_cents, brokerage_fee_cents,
            exchange_fee_cents, tax_cents, other_costs_cents, fixed_income_mode,
            fixed_income_indexer, fixed_income_rate_micros, fixed_income_maturity_date,
            emergency_reserve_eligible, savings_anniversaries_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(transaction_id) DO UPDATE SET
            account_id = excluded.account_id,
            asset_type = excluded.asset_type,
            asset_identifier = excluded.asset_identifier,
            asset_name = excluded.asset_name,
            cnpj = excluded.cnpj,
            quantity_micros = excluded.quantity_micros,
            unit_price_cents = excluded.unit_price_cents,
            invested_amount_cents = excluded.invested_amount_cents,
            brokerage_fee_cents = excluded.brokerage_fee_cents,
            exchange_fee_cents = excluded.exchange_fee_cents,
            tax_cents = excluded.tax_cents,
            other_costs_cents = excluded.other_costs_cents,
            fixed_income_mode = excluded.fixed_income_mode,
            fixed_income_indexer = excluded.fixed_income_indexer,
            fixed_income_rate_micros = excluded.fixed_income_rate_micros,
            fixed_income_maturity_date = excluded.fixed_income_maturity_date,
            emergency_reserve_eligible = excluded.emergency_reserve_eligible,
            savings_anniversaries_json = excluded.savings_anniversaries_json,
            updated_at = CURRENT_TIMESTAMP
        """,
        (
            user_id,
            transaction_id,
            account_id,
            operation["asset_type"],
            operation["asset_identifier"],
            operation["asset_name"],
            operation["cnpj"],
            operation["quantity_micros"],
            operation["unit_price_cents"],
            operation["invested_amount_cents"],
            operation["brokerage_fee_cents"],
            operation["exchange_fee_cents"],
            operation["tax_cents"],
            operation["other_costs_cents"],
            operation["fixed_income_mode"],
            operation["fixed_income_indexer"],
            operation["fixed_income_rate_micros"],
            operation["fixed_income_maturity_date"],
            operation["emergency_reserve_eligible"],
            operation["savings_anniversaries_json"],
        ),
    )


def fetch_transaction(conn, user_id: int, transaction_id: int) -> dict:
    row = conn.execute(
        """
        SELECT
            transactions.*,
                source.name AS account_name,
                source.currency AS account_currency,
                source.account_type AS account_type,
                destination.name AS destination_account_name,
                destination.account_type AS destination_account_type,
                destination.currency AS destination_account_currency,
                categories.name AS category_name,
                subcategories.name AS subcategory_name,
                investment_operations.asset_type AS investment_asset_type,
                investment_operations.asset_identifier AS investment_asset_identifier,
                investment_operations.asset_name AS investment_asset_name,
                investment_operations.cnpj AS investment_cnpj,
                investment_operations.quantity_micros AS investment_quantity_micros,
                investment_operations.unit_price_cents AS investment_unit_price_cents,
                investment_operations.invested_amount_cents AS investment_invested_amount_cents,
                investment_operations.brokerage_fee_cents AS investment_brokerage_fee_cents,
                investment_operations.exchange_fee_cents AS investment_exchange_fee_cents,
                investment_operations.tax_cents AS investment_tax_cents,
                investment_operations.other_costs_cents AS investment_other_costs_cents,
                investment_operations.fixed_income_mode AS investment_fixed_income_mode,
                investment_operations.fixed_income_indexer AS investment_fixed_income_indexer,
                investment_operations.fixed_income_rate_micros AS investment_fixed_income_rate_micros,
                investment_operations.fixed_income_maturity_date AS investment_fixed_income_maturity_date,
                investment_operations.emergency_reserve_eligible AS investment_emergency_reserve_eligible,
                investment_operations.savings_anniversaries_json AS investment_savings_anniversaries_json,
                credit_card_payments.id AS credit_card_payment_id,
                GROUP_CONCAT(tags.name, '||') AS tag_names
            FROM transactions
            JOIN checking_accounts AS source
                ON source.id = transactions.account_id
                AND source.user_id = transactions.user_id
            LEFT JOIN checking_accounts AS destination
                ON destination.id = transactions.destination_account_id
                AND destination.user_id = transactions.user_id
            LEFT JOIN categories
                ON categories.id = transactions.category_id
                AND categories.user_id = transactions.user_id
            LEFT JOIN subcategories
                ON subcategories.id = transactions.subcategory_id
                AND subcategories.user_id = transactions.user_id
            LEFT JOIN investment_operations
                ON investment_operations.transaction_id = transactions.id
                AND investment_operations.user_id = transactions.user_id
            LEFT JOIN credit_card_payments
                ON credit_card_payments.transaction_id = transactions.id
                AND credit_card_payments.user_id = transactions.user_id
            LEFT JOIN transaction_tags
                ON transaction_tags.transaction_id = transactions.id
            LEFT JOIN tags
                ON tags.id = transaction_tags.tag_id
                AND tags.user_id = transactions.user_id
            WHERE transactions.id = ? AND transactions.user_id = ?
            GROUP BY transactions.id
            """,
        (transaction_id, user_id),
    ).fetchone()
    return row_to_dict(row)


def format_transaction(transaction: dict) -> dict:
    investment_operation = extract_investment_operation(transaction)
    # spec: relatorios/relatorios v2.31 — criterio 6
    # (pagamento de fatura reduz saldo, mas fica fora de analises de despesa
    #  para nao duplicar os lancamentos detalhados do cartao)
    transaction["is_credit_card_payment"] = bool(transaction.pop("credit_card_payment_id", None))
    transaction["amount"] = cents_to_money(transaction.pop("amount_cents"))
    transaction["destination_amount"] = cents_to_money(transaction.pop("destination_amount_cents", 0) or 0)
    transaction["exchange_rate_to_brl"] = micros_to_rate(transaction.pop("exchange_rate_micros"))
    transaction["transfer_exchange_rate"] = micros_to_rate(transaction.pop("transfer_exchange_rate_micros", 0) or 0)
    transaction["amount_brl"] = cents_to_money(transaction.pop("amount_brl_cents"))
    transaction["use_average"] = bool(transaction.pop("use_average", 0) or 0)
    raw_tags = transaction.pop("tag_names", "") or ""
    transaction["tags"] = [tag for tag in raw_tags.split("||") if tag]
    transaction["tag_name"] = ", ".join(transaction["tags"])
    transaction["investment_operation"] = investment_operation
    transaction["classification_exempt"] = bool(transaction.pop("classification_exempt", 0))
    return transaction


def extract_investment_operation(transaction: dict) -> dict | None:
    asset_type = transaction.pop("investment_asset_type", None)
    fields = {
        "asset_identifier": transaction.pop("investment_asset_identifier", None),
        "asset_name": transaction.pop("investment_asset_name", None),
        "cnpj": transaction.pop("investment_cnpj", None),
        "quantity": micros_to_decimal(transaction.pop("investment_quantity_micros", 0) or 0, scale=QUANTITY_SCALE),
        "unit_price": cents_to_money(transaction.pop("investment_unit_price_cents", 0) or 0),
        "invested_amount": cents_to_money(transaction.pop("investment_invested_amount_cents", 0) or 0),
        "brokerage_fee": cents_to_money(transaction.pop("investment_brokerage_fee_cents", 0) or 0),
        "exchange_fee": cents_to_money(transaction.pop("investment_exchange_fee_cents", 0) or 0),
        "tax": cents_to_money(transaction.pop("investment_tax_cents", 0) or 0),
        "other_costs": cents_to_money(transaction.pop("investment_other_costs_cents", 0) or 0),
        "fixed_income_mode": transaction.pop("investment_fixed_income_mode", None),
        "fixed_income_indexer": transaction.pop("investment_fixed_income_indexer", None),
        "fixed_income_rate": micros_to_decimal(transaction.pop("investment_fixed_income_rate_micros", 0) or 0),
        "fixed_income_maturity_date": transaction.pop("investment_fixed_income_maturity_date", None),
        "emergency_reserve_eligible": bool(transaction.pop("investment_emergency_reserve_eligible", 0) or 0),
        "savings_anniversaries": parse_savings_anniversaries(transaction.pop("investment_savings_anniversaries_json", None)),
    }
    if not asset_type:
        return None
    return {"asset_type": asset_type, **fields}


def parse_savings_anniversaries(value: object) -> list[dict]:
    raw = str(value or "").strip()
    if not raw:
        return []
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if not isinstance(payload, list):
        return []
    return [
        {
            "date": str(item.get("date") or ""),
            "amount": cents_to_money(int(item.get("amount_cents") or 0)),
            "amount_cents": int(item.get("amount_cents") or 0),
        }
        for item in payload
        if isinstance(item, dict)
    ]


def micros_to_decimal(micros: int, *, scale: Decimal = EXCHANGE_RATE_SCALE) -> str:
    if not micros:
        return ""
    value = Decimal(micros) / scale
    return f"{value.normalize():f}"


def normalize_tags(value: object) -> list[str]:
    if isinstance(value, list):
        raw_parts = value
    else:
        raw = str(value or "")
        for separator in (";", "|", "\n"):
            raw = raw.replace(separator, ",")
        raw_parts = raw.split(",")
    tags = []
    seen = set()
    for part in raw_parts:
        if not str(part or "").strip():
            continue
        try:
            tag = normalize_name(part, "Informe ao menos uma tag.")
        except ClassificationError as exc:
            raise TransactionError(exc.message) from exc
        key = tag.casefold()
        if key not in seen:
            seen.add(key)
            tags.append(tag)
    if not tags:
        raise TransactionError("Informe ao menos uma tag.")
    return tags


def normalize_optional_tags(value: object) -> list[str]:
    if isinstance(value, list):
        if not any(str(item or "").strip() for item in value):
            return []
    elif not str(value or "").strip():
        return []
    return normalize_tags(value)


def normalize_optional_name(value: object) -> str | None:
    if not str(value or "").strip():
        return None
    try:
        return normalize_name(value, "Informe a subcategoria.")
    except ClassificationError as exc:
        raise TransactionError(exc.message) from exc
