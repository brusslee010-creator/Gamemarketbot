#!/usr/bin/env python3
# VEGEX — Telegram vegetable exchange game
# Python 3.10+ | python-telegram-bot 21+
# VEGEX v2: daily reward, balance center and Telegram Stars top-ups.

import os
import math
import random
import sqlite3
import logging
from datetime import datetime, timedelta, timezone

from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup, LabeledPrice, BotCommand,
)
from telegram.constants import ParseMode
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, ContextTypes,
    PreCheckoutQueryHandler, MessageHandler, filters,
)

TOKEN = os.getenv("BOT_TOKEN", "PASTE_YOUR_BOT_TOKEN_HERE")
ADMIN_IDS = {
    int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",")
    if x.strip().isdigit()
}
DB_PATH = "vegex.sqlite3"
ROUND_DAYS = 30
PRICE_INTERVAL_SECONDS = 300
START_BALANCE = 0
DAILY_REWARD = 200
# Telegram Stars top-ups: Stars paid -> VEGEX game credits
TOPUP_PACKAGES = {10: 1000, 25: 2700, 50: 6000, 100: 13000}
CURRENCY = "VGC"

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.INFO
)
log = logging.getLogger("VEGEX")

PRODUCTS = {
    "carrot": ("🥕", {"hy": "Գազար", "ru": "Морковь", "en": "Carrot"}, 120),
    "potato": ("🥔", {"hy": "Կարտոֆիլ", "ru": "Картофель", "en": "Potato"}, 85),
    "tomato": ("🍅", {"hy": "Լոլիկ", "ru": "Помидор", "en": "Tomato"}, 160),
    "cucumber": ("🥒", {"hy": "Վարունգ", "ru": "Огурец", "en": "Cucumber"}, 95),
    "onion": ("🧅", {"hy": "Սոխ", "ru": "Лук", "en": "Onion"}, 70),
    "cabbage": ("🥬", {"hy": "Կաղամբ", "ru": "Капуста", "en": "Cabbage"}, 110),
    "pepper": ("🫑", {"hy": "Պղպեղ", "ru": "Перец", "en": "Pepper"}, 145),
    "eggplant": ("🍆", {"hy": "Սմբուկ", "ru": "Баклажан", "en": "Eggplant"}, 130),
    "broccoli": ("🥦", {"hy": "Բրոկկոլի", "ru": "Брокколи", "en": "Broccoli"}, 180),
    "garlic": ("🧄", {"hy": "Սխտոր", "ru": "Чеснок", "en": "Garlic"}, 200),
}

TEXT = {
"hy": {
    "welcome": "Բարի գալուստ <b>VEGEX</b> 🌱\nՎիրտուալ բանջարեղենի բորսա։",
    "menu": "Ընտրիր բաժինը։",
    "market": "🥕 <b>ՇՈՒԿԱ</b>\nԳները թարմացվում են յուրաքանչյուր 5 րոպեն մեկ։",
    "balance": "💰 <b>Քո հաշիվը</b>\nԲալանս՝ <b>{balance} {currency}</b>\nՕգտանուն՝ @{username}\nID՝ <code>{uid}</code>",
    "leader": "🏆 <b>ԱՌԱՋԱՏԱՐՆԵՐ</b>\n",
    "daily_ok": "🎁 Ստացար {reward} {currency}։",
    "daily_wait": "🎁 Հաջորդ նվերը հասանելի կլինի՝ {time}",
    "choose_lang": "🌐 Ընտրիր լեզուն։",
    "lang_saved": "Լեզուն փոխվեց։",
    "not_enough": "Բալանսը բավարար չէ։",
    "bought": "Գնվեց՝ {qty} հատ։ Ընդհանուր՝ {total} {currency}։",
    "sold": "Վաճառվեց՝ {qty} հատ։ Ստացար՝ {total} {currency}։",
    "no_stock": "Այսքան ապրանք չունես վաճառելու համար։",
    "qty_prompt": "Ընտրիր գործողությունը և քանակը։",
    "confirm": "Հաստատե՞լ {action} {qty} հատ {name}՝ {total} {currency} արժեքով։",
    "yes": "Հաստատել",
    "cancel": "Չեղարկել",
    "cancelled": "Գործողությունը չեղարկվեց։",
    "history": "📜 <b>Վերջին գործարքները</b>\n",
    "no_history": "Դեռ գործարքներ չկան։",
    "chart": "📊 <b>Ընթացիկ գներ</b>\n",
    "round": "⏳ Մրցույթի ավարտին մնացել է՝ <b>{remaining}</b>",
    "ended": "🏁 Մրցույթն ավարտված է։\nՀաղթող՝ {winner}\nTelegram ID՝ <code>{uid}</code>\nNFT մրցանակը տրամադրվում է ադմինի կողմից։",
    "ended_no_winner": "🏁 Մրցույթն ավարտված է, մասնակիցներ չկան։",
    "admin_only": "Այս բաժինը միայն ադմինի համար է։",
    "admin": "🛠 <b>ԱԴՄԻՆԻ ՎԱՀԱՆԱԿ</b>\nՕգտատերեր՝ {users}\nԳործարքներ՝ {trades}\nՇրջանի կարգավիճակ՝ {status}",
    "unknown": "Չհասկացա։ Օգտվիր ներքևի կոճակներից։",
    "inventory": "📦 <b>Քո պահեստը</b>\n",
    "empty": "Պահեստը դատարկ է։",
    "buy": "Գնել",
    "sell": "Վաճառել",
    "market_btn": "🥕 Շուկա",
    "balance_btn": "💰 Իմ բալանսը",
    "chart_btn": "📊 Գների գրաֆիկ",
    "leaders_btn": "🏆 Առաջատարներ",
    "daily_btn": "🎁 Ամենօրյա նվեր",
    "inventory_btn": "📦 Իմ պահեստը",
    "history_btn": "📜 Պատմություն",
    "language_btn": "🌐 Լեզու",
    "round_btn": "⏳ Մրցույթի ժամ",
    "admin_btn": "🛠 Ադմին",
    "back": "⬅️ Հետ",
},
"ru": {
    "welcome": "Добро пожаловать в <b>VEGEX</b> 🌱\nВиртуальная овощная биржа.",
    "menu": "Выбери раздел.",
    "market": "🥕 <b>РЫНОК</b>\nЦены обновляются каждые 5 минут.",
    "balance": "💰 <b>Твой счёт</b>\nБаланс: <b>{balance} {currency}</b>\nИмя: @{username}\nID: <code>{uid}</code>",
    "leader": "🏆 <b>ЛИДЕРЫ</b>\n",
    "daily_ok": "🎁 Ты получил {reward} {currency}.",
    "daily_wait": "🎁 Следующий бонус будет доступен: {time}",
    "choose_lang": "🌐 Выбери язык.",
    "lang_saved": "Язык изменён.",
    "not_enough": "Недостаточно средств.",
    "bought": "Куплено: {qty} шт. Итого: {total} {currency}.",
    "sold": "Продано: {qty} шт. Получено: {total} {currency}.",
    "no_stock": "Недостаточно товара для продажи.",
    "qty_prompt": "Выбери действие и количество.",
    "confirm": "Подтвердить: {action} {qty} шт. {name} за {total} {currency}?",
    "yes": "Подтвердить",
    "cancel": "Отмена",
    "cancelled": "Операция отменена.",
    "history": "📜 <b>Последние сделки</b>\n",
    "no_history": "Сделок пока нет.",
    "chart": "📊 <b>Текущие цены</b>\n",
    "round": "⏳ До конца соревнования: <b>{remaining}</b>",
    "ended": "🏁 Соревнование завершено.\nПобедитель: {winner}\nTelegram ID: <code>{uid}</code>\nNFT выдаётся администратором.",
    "ended_no_winner": "🏁 Соревнование завершено. Участников нет.",
    "admin_only": "Этот раздел доступен только администратору.",
    "admin": "🛠 <b>ПАНЕЛЬ АДМИНИСТРАТОРА</b>\nПользователи: {users}\nСделки: {trades}\nСтатус раунда: {status}",
    "unknown": "Не понял. Используй кнопки ниже.",
    "inventory": "📦 <b>Твой склад</b>\n",
    "empty": "Склад пуст.",
    "buy": "Купить",
    "sell": "Продать",
    "market_btn": "🥕 Рынок",
    "balance_btn": "💰 Мой баланс",
    "chart_btn": "📊 Цены",
    "leaders_btn": "🏆 Лидеры",
    "daily_btn": "🎁 Ежедневный бонус",
    "inventory_btn": "📦 Мой склад",
    "history_btn": "📜 История",
    "language_btn": "🌐 Язык",
    "round_btn": "⏳ Таймер",
    "admin_btn": "🛠 Админ",
    "back": "⬅️ Назад",
},
"en": {
    "welcome": "Welcome to <b>VEGEX</b> 🌱\nThe virtual vegetable exchange.",
    "menu": "Choose a section.",
    "market": "🥕 <b>MARKET</b>\nPrices update every 5 minutes.",
    "balance": "💰 <b>Your account</b>\nBalance: <b>{balance} {currency}</b>\nUsername: @{username}\nID: <code>{uid}</code>",
    "leader": "🏆 <b>LEADERBOARD</b>\n",
    "daily_ok": "🎁 You received {reward} {currency}.",
    "daily_wait": "🎁 Next reward available: {time}",
    "choose_lang": "🌐 Choose your language.",
    "lang_saved": "Language updated.",
    "not_enough": "Insufficient balance.",
    "bought": "Bought {qty} units. Total: {total} {currency}.",
    "sold": "Sold {qty} units. Received: {total} {currency}.",
    "no_stock": "You do not have enough items to sell.",
    "qty_prompt": "Choose an action and quantity.",
    "confirm": "Confirm {action} {qty} {name} for {total} {currency}?",
    "yes": "Confirm",
    "cancel": "Cancel",
    "cancelled": "Operation cancelled.",
    "history": "📜 <b>Recent trades</b>\n",
    "no_history": "No trades yet.",
    "chart": "📊 <b>Current prices</b>\n",
    "round": "⏳ Time until the round ends: <b>{remaining}</b>",
    "ended": "🏁 Round finished.\nWinner: {winner}\nTelegram ID: <code>{uid}</code>\nThe admin will deliver the NFT prize.",
    "ended_no_winner": "🏁 Round finished. No participants.",
    "admin_only": "Admin only.",
    "admin": "🛠 <b>ADMIN PANEL</b>\nUsers: {users}\nTrades: {trades}\nRound status: {status}",
    "unknown": "I didn't understand. Use the buttons below.",
    "inventory": "📦 <b>Your inventory</b>\n",
    "empty": "Your inventory is empty.",
    "buy": "Buy",
    "sell": "Sell",
    "market_btn": "🥕 Market",
    "balance_btn": "💰 My balance",
    "chart_btn": "📊 Prices",
    "leaders_btn": "🏆 Leaders",
    "daily_btn": "🎁 Daily reward",
    "inventory_btn": "📦 Inventory",
    "history_btn": "📜 History",
    "language_btn": "🌐 Language",
    "round_btn": "⏳ Round timer",
    "admin_btn": "🛠 Admin",
    "back": "⬅️ Back",
},
}

def now():
    return datetime.now(timezone.utc)

def stamp(dt):
    return dt.isoformat()

def parse_dt(value):
    return datetime.fromisoformat(value)

def db():
    conn = sqlite3.connect(DB_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            uid INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
            lang TEXT DEFAULT 'hy', balance INTEGER NOT NULL DEFAULT 0,
            joined_at TEXT NOT NULL, last_daily TEXT
        );
        CREATE TABLE IF NOT EXISTS inventory(
            uid INTEGER NOT NULL, product TEXT NOT NULL, qty INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(uid, product), FOREIGN KEY(uid) REFERENCES users(uid)
        );
        CREATE TABLE IF NOT EXISTS prices(
            product TEXT PRIMARY KEY, price REAL NOT NULL, change REAL NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS trades(
            id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER NOT NULL,
            product TEXT NOT NULL, side TEXT NOT NULL, qty INTEGER NOT NULL,
            unit_price REAL NOT NULL, total INTEGER NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS payments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid INTEGER NOT NULL,
            telegram_charge_id TEXT NOT NULL UNIQUE,
            stars INTEGER NOT NULL,
            credits INTEGER NOT NULL,
            created_at TEXT NOT NULL
        );
        """)
        # Migrate older Railway databases safely: CREATE TABLE IF NOT EXISTS
        # does not add columns to an already-existing users table.
        existing = {row["name"] for row in c.execute("PRAGMA table_info(users)").fetchall()}
        migrations = {
            "username": "TEXT DEFAULT ''",
            "first_name": "TEXT DEFAULT ''",
            "lang": "TEXT DEFAULT 'hy'",
            "balance": "INTEGER NOT NULL DEFAULT 0",
            "joined_at": "TEXT NOT NULL DEFAULT ''",
            "last_daily": "TEXT",
        }
        for column, definition in migrations.items():
            if column not in existing:
                c.execute(f"ALTER TABLE users ADD COLUMN {column} {definition}")
        for key, (_, _, price) in PRODUCTS.items():
            c.execute("INSERT OR IGNORE INTO prices(product,price,change) VALUES(?,?,0)",
                      (key, price))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('round_start',?)",
                  (stamp(now()),))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('round_ended','0')")

def setting(key):
    with db() as c:
        row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else None

def set_setting(key, value):
    with db() as c:
        c.execute("INSERT INTO settings(key,value) VALUES(?,?) "
                  "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))

def get_lang(uid):
    with db() as c:
        row = c.execute("SELECT lang FROM users WHERE uid=?", (uid,)).fetchone()
        return row["lang"] if row and row["lang"] in TEXT else "hy"

def tr(uid, key, **kwargs):
    lang = get_lang(uid)
    return TEXT[lang].get(key, TEXT["en"].get(key, key)).format(**kwargs)

def register_user(user):
    with db() as c:
        # Explicit balance=0 also overrides the old DB schema's DEFAULT 1000.
        # Existing users are untouched because INSERT OR IGNORE never rewrites them.
        c.execute("""INSERT OR IGNORE INTO users(uid,username,first_name,joined_at,balance)
                     VALUES(?,?,?,?,?)""",
                  (user.id, user.username or "", user.first_name or "", stamp(now()), START_BALANCE))
        c.execute("UPDATE users SET username=?, first_name=? WHERE uid=?",
                  (user.username or "", user.first_name or "", user.id))

def main_keyboard(uid):
    rows = [
        [InlineKeyboardButton(tr(uid, "market_btn"), callback_data="market"),
         InlineKeyboardButton(tr(uid, "balance_btn"), callback_data="balance")],
        [InlineKeyboardButton(tr(uid, "chart_btn"), callback_data="chart"),
         InlineKeyboardButton(tr(uid, "leaders_btn"), callback_data="leaders")],
        [InlineKeyboardButton(tr(uid, "daily_btn"), callback_data="daily"),
         InlineKeyboardButton(tr(uid, "inventory_btn"), callback_data="inventory")],
        [InlineKeyboardButton(tr(uid, "history_btn"), callback_data="history"),
         InlineKeyboardButton(tr(uid, "round_btn"), callback_data="round")],
        [InlineKeyboardButton("💎 Լիցքավորել բալանսը", callback_data="donate")],
        [InlineKeyboardButton(tr(uid, "language_btn"), callback_data="language")],
    ]
    if uid in ADMIN_IDS:
        rows.append([InlineKeyboardButton(tr(uid, "admin_btn"), callback_data="admin")])
    return InlineKeyboardMarkup(rows)

def back_keyboard(uid):
    return InlineKeyboardMarkup([[InlineKeyboardButton(tr(uid, "back"), callback_data="home")]])

def balance_keyboard(uid):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💎 Լիցքավորել բալանսը", callback_data="donate")],
        [InlineKeyboardButton(tr(uid, "back"), callback_data="home")],
    ])

def donate_keyboard(uid):
    rows = [
        [InlineKeyboardButton("⭐ 10 Stars → 1,000 VGC", callback_data="topup:10")],
        [InlineKeyboardButton("🌟 25 Stars → 2,700 VGC", callback_data="topup:25")],
        [InlineKeyboardButton("💫 50 Stars → 6,000 VGC", callback_data="topup:50")],
        [InlineKeyboardButton("🚀 100 Stars → 13,000 VGC", callback_data="topup:100")],
        [InlineKeyboardButton("⬅️ Հետ", callback_data="balance")],
    ]
    return InlineKeyboardMarkup(rows)

def get_round_end():
    return parse_dt(setting("round_start")) + timedelta(days=ROUND_DAYS)

def remaining_text(delta):
    seconds = max(0, int(delta.total_seconds()))
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, _ = divmod(seconds, 60)
    return f"{days}d {hours}h {minutes}m"

def update_prices_job(context: ContextTypes.DEFAULT_TYPE):
    if setting("round_ended") == "1":
        return
    with db() as c:
        rows = c.execute("SELECT product,price FROM prices").fetchall()
        for row in rows:
            pct = random.uniform(-0.10, 0.10)
            new_price = max(1, round(row["price"] * (1 + pct), 2))
            c.execute("UPDATE prices SET price=?,change=? WHERE product=?",
                      (new_price, pct * 100, row["product"]))

async def end_round_job(context: ContextTypes.DEFAULT_TYPE):
    if setting("round_ended") == "1":
        return
    if now() < get_round_end():
        return
    with db() as c:
        winner = c.execute(
            "SELECT uid,username,balance FROM users ORDER BY balance DESC,joined_at ASC LIMIT 1"
        ).fetchone()
    set_setting("round_ended", "1")
    if winner:
        username = "@" + winner["username"] if winner["username"] else "No username"
        message = (
            "🏁 <b>VEGEX ROUND FINISHED</b>\n"
            f"🏆 Winner: {username}\n🆔 ID: <code>{winner['uid']}</code>\n"
            f"💰 Final balance: {winner['balance']} {CURRENCY}\n"
            "🎁 NFT prize: to be delivered manually by the administrator."
        )
    else:
        message = "🏁 VEGEX round finished. No participants."
    with db() as c:
        ids = [r["uid"] for r in c.execute("SELECT uid FROM users").fetchall()]
    for uid in ids:
        try:
            await context.bot.send_message(uid, message, parse_mode=ParseMode.HTML)
        except Exception:
            log.warning("Could not notify user %s", uid)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    register_user(user)
    uid = user.id
    end = get_round_end()
    text = tr(uid, "welcome") + "\n\n" + tr(uid, "round", remaining=remaining_text(end-now()))
    await update.message.reply_text(text + "\n\n" + tr(uid, "menu"),
                                    parse_mode=ParseMode.HTML,
                                    reply_markup=main_keyboard(uid))

async def show_screen(q, uid, key, text, markup=None):
    """Edit the current bot screen; fall back to a new message if editing fails."""
    keyboard = markup if markup is not None else back_keyboard(uid)
    try:
        await q.edit_message_text(
            text, parse_mode=ParseMode.HTML, reply_markup=keyboard,
            disable_web_page_preview=True,
        )
    except Exception as exc:
        # Telegram can reject edits to old/inaccessible messages. Keep buttons usable.
        log.warning("Screen edit failed (%s); sending a fresh screen", exc)
        try:
            await q.message.reply_text(
                text, parse_mode=ParseMode.HTML, reply_markup=keyboard,
                disable_web_page_preview=True,
            )
        except Exception:
            log.exception("Could not display screen %s for user %s", key, uid)
            raise

def market_text(uid):
    result = [tr(uid, "market")]
    with db() as c:
        rows = c.execute("SELECT product,price,change FROM prices ORDER BY product").fetchall()
    for r in rows:
        emoji, names, _ = PRODUCTS[r["product"]]
        name = names[get_lang(uid)]
        sign = "+" if r["change"] >= 0 else ""
        result.append(f"{emoji} <b>{name}</b> — {r['price']:.2f} {CURRENCY} "
                      f"(<code>{sign}{r['change']:.1f}%</code>)")
    return "\n".join(result)

def market_keyboard(uid):
    rows = []
    with db() as c:
        prices = {r["product"]: r["price"] for r in c.execute("SELECT * FROM prices")}
    for key, (emoji, names, _) in PRODUCTS.items():
        rows.append([InlineKeyboardButton(
            f"{emoji} {names[get_lang(uid)]} · {prices[key]:.0f} {CURRENCY}",
            callback_data=f"product:{key}"
        )])
    rows.append([InlineKeyboardButton(tr(uid, "back"), callback_data="home")])
    return InlineKeyboardMarkup(rows)

async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    user = q.from_user
    register_user(user)
    uid = user.id
    data = q.data

    if data == "home":
        await show_screen(q, uid, "home", tr(uid, "menu"), main_keyboard(uid))
    elif data == "market":
        if setting("round_ended") == "1":
            await show_screen(q, uid, "ended", tr(uid, "ended_no_winner"))
        else:
            await show_screen(q, uid, "market", market_text(uid), market_keyboard(uid))
    elif data == "balance":
        # Always register first, then fetch the current value from SQLite.
        # If the row is unexpectedly absent, create it and retry instead of failing silently.
        with db() as c:
            row = c.execute("SELECT balance,username FROM users WHERE uid=?", (uid,)).fetchone()
        if row is None:
            register_user(user)
            with db() as c:
                row = c.execute("SELECT balance,username FROM users WHERE uid=?", (uid,)).fetchone()
        if row is None:
            await q.message.reply_text("Չհաջողվեց բացել բալանսը։ Փորձիր /balance հրամանը։")
            return
        text = tr(uid, "balance", balance=row["balance"], username=row["username"] or "—",
                  uid=uid, currency=CURRENCY)
        await show_screen(q, uid, "balance", text, balance_keyboard(uid))
    elif data == "donate":
        text = ("💎 <b>VEGEX BALANCE CENTER</b>\n\n"
                "Ընտրիր լիցքավորման փաթեթը։ Վճարումը կատարվում է Telegram Stars-ով։\n"
                "⭐ Stars-ը փոխարկվում է խաղային VGC բալանսի։")
        await show_screen(q, uid, "donate", text, donate_keyboard(uid))
    elif data.startswith("topup:"):
        try:
            stars = int(data.split(":", 1)[1])
            credits = TOPUP_PACKAGES[stars]
        except (ValueError, KeyError):
            await q.answer("Փաթեթը հասանելի չէ։", show_alert=True)
            return
        await q.message.reply_invoice(
            title=f"VEGEX balance · {credits} VGC",
            description=f"Լիցքավորում՝ {credits} VGC խաղային բալանս։",
            payload=f"vegex_topup:{uid}:{stars}:{credits}",
            currency="XTR",
            prices=[LabeledPrice(label=f"{credits} VGC", amount=stars)],
            provider_token="",
        )
    elif data == "chart":
        await show_screen(q, uid, "chart", tr(uid, "chart") + "\n" + market_text(uid))
    elif data == "leaders":
        with db() as c:
            rows = c.execute("SELECT uid,username,balance FROM users "
                             "ORDER BY balance DESC,joined_at ASC LIMIT 10").fetchall()
        lines = [tr(uid, "leader")]
        for i, r in enumerate(rows, 1):
            name = "@" + r["username"] if r["username"] else str(r["uid"])
            lines.append(f"{i}. {name} — <b>{r['balance']} {CURRENCY}</b>")
        await show_screen(q, uid, "leaders", "\n".join(lines))
    elif data == "daily":
        # Serialize claims so rapid taps cannot award the daily bonus twice.
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT last_daily FROM users WHERE uid=?", (uid,)).fetchone()
            last = parse_dt(row["last_daily"]) if row and row["last_daily"] else None
            current = now()
            if last and current < last + timedelta(hours=24):
                text = tr(uid, "daily_wait", time=remaining_text(last + timedelta(hours=24)-current))
                c.commit()
            else:
                c.execute("UPDATE users SET balance=balance+?,last_daily=? WHERE uid=?",
                          (DAILY_REWARD, stamp(current), uid))
                c.commit()
                text = tr(uid, "daily_ok", reward=DAILY_REWARD, currency=CURRENCY)
        await show_screen(q, uid, "daily", text, main_keyboard(uid))
    elif data == "language":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🇦🇲 Հայերեն", callback_data="lang:hy")],
            [InlineKeyboardButton("🇷🇺 Русский", callback_data="lang:ru")],
            [InlineKeyboardButton("🇬🇧 English", callback_data="lang:en")],
            [InlineKeyboardButton(tr(uid, "back"), callback_data="home")],
        ])
        await show_screen(q, uid, "language", tr(uid, "choose_lang"), kb)
    elif data.startswith("lang:"):
        lang = data.split(":")[1]
        if lang in TEXT:
            with db() as c:
                c.execute("UPDATE users SET lang=? WHERE uid=?", (lang, uid))
            await show_screen(q, uid, "lang", tr(uid, "lang_saved"), main_keyboard(uid))
    elif data == "inventory":
        with db() as c:
            rows = c.execute("SELECT product,qty FROM inventory WHERE uid=? AND qty>0",
                             (uid,)).fetchall()
        lines = [tr(uid, "inventory")]
        for r in rows:
            emoji, names, _ = PRODUCTS[r["product"]]
            lines.append(f"{emoji} {names[get_lang(uid)]}: <b>{r['qty']}</b>")
        await show_screen(q, uid, "inventory",
                          "\n".join(lines) if rows else tr(uid, "empty"))
    elif data == "history":
        with db() as c:
            rows = c.execute("SELECT product,side,qty,total,created_at FROM trades "
                             "WHERE uid=? ORDER BY id DESC LIMIT 8", (uid,)).fetchall()
        if not rows:
            text = tr(uid, "no_history")
        else:
            lines = [tr(uid, "history")]
            for r in rows:
                emoji, names, _ = PRODUCTS[r["product"]]
                side = tr(uid, "buy") if r["side"] == "buy" else tr(uid, "sell")
                lines.append(f"{emoji} {side} · {r['qty']} · {r['total']} {CURRENCY}")
            text = "\n".join(lines)
        await show_screen(q, uid, "history", text)
    elif data == "round":
        if setting("round_ended") == "1":
            text = tr(uid, "ended_no_winner")
        else:
            text = tr(uid, "round", remaining=remaining_text(get_round_end()-now()))
        await show_screen(q, uid, "round", text)
    elif data.startswith("product:"):
        key = data.split(":", 1)[1]
        if key not in PRODUCTS:
            return
        emoji, names, _ = PRODUCTS[key]
        with db() as c:
            p = c.execute("SELECT price,change FROM prices WHERE product=?", (key,)).fetchone()
            stock = c.execute("SELECT qty FROM inventory WHERE uid=? AND product=?",
                              (uid, key)).fetchone()
            user_row = c.execute("SELECT balance FROM users WHERE uid=?", (uid,)).fetchone()
        name = names[get_lang(uid)]
        text = (f"{emoji} <b>{name}</b>\n"
                f"Գին / Price: <b>{p['price']:.2f} {CURRENCY}</b>\n"
                f"Փոփոխություն: <b>{p['change']:+.1f}%</b>\n"
                f"Քո պահեստում: <b>{stock['qty'] if stock else 0}</b>\n"
                f"Բալանս: <b>{user_row['balance']} {CURRENCY}</b>")
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🟢 " + tr(uid, "buy"), callback_data=f"trade:buy:{key}:1"),
             InlineKeyboardButton("🔴 " + tr(uid, "sell"), callback_data=f"trade:sell:{key}:1")],
            [InlineKeyboardButton("1", callback_data=f"trade:buy:{key}:1"),
             InlineKeyboardButton("5", callback_data=f"trade:buy:{key}:5"),
             InlineKeyboardButton("10", callback_data=f"trade:buy:{key}:10")],
            [InlineKeyboardButton(tr(uid, "back"), callback_data="market")],
        ])
        await show_screen(q, uid, "product", text, kb)
    elif data.startswith("trade:"):
        if setting("round_ended") == "1":
            await show_screen(q, uid, "ended", tr(uid, "ended_no_winner"))
            return
        _, side, key, qty_s = data.split(":")
        qty = int(qty_s)
        if key not in PRODUCTS or qty < 1 or qty > 10000 or side not in ("buy", "sell"):
            return
        with db() as c:
            p = c.execute("SELECT price FROM prices WHERE product=?", (key,)).fetchone()
        total = math.ceil(p["price"] * qty) if side == "buy" else math.floor(p["price"] * qty)
        emoji, names, _ = PRODUCTS[key]
        action = tr(uid, side)
        text = tr(uid, "confirm", action=action, qty=qty,
                  name=names[get_lang(uid)], total=total, currency=CURRENCY)
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ " + tr(uid, "yes"),
                                  callback_data=f"confirm:{side}:{key}:{qty}")],
            [InlineKeyboardButton("❌ " + tr(uid, "cancel"), callback_data="market")],
        ])
        await show_screen(q, uid, "confirm", text, kb)
    elif data.startswith("confirm:"):
        if setting("round_ended") == "1":
            await show_screen(q, uid, "ended", tr(uid, "ended_no_winner"))
            return
        _, side, key, qty_s = data.split(":")
        qty = int(qty_s)
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            p = c.execute("SELECT price FROM prices WHERE product=?", (key,)).fetchone()
            u = c.execute("SELECT balance FROM users WHERE uid=?", (uid,)).fetchone()
            inv = c.execute("SELECT qty FROM inventory WHERE uid=? AND product=?",
                            (uid, key)).fetchone()
            if not p or not u:
                c.rollback()
                return
            price = p["price"]
            total = math.ceil(price * qty) if side == "buy" else math.floor(price * qty)
            current_qty = inv["qty"] if inv else 0
            if side == "buy":
                if u["balance"] < total:
                    c.rollback()
                    await show_screen(q, uid, "funds", tr(uid, "not_enough"))
                    return
                c.execute("UPDATE users SET balance=balance-? WHERE uid=?", (total, uid))
                c.execute("""INSERT INTO inventory(uid,product,qty) VALUES(?,?,?)
                             ON CONFLICT(uid,product) DO UPDATE SET qty=qty+excluded.qty""",
                          (uid, key, qty))
                msg = tr(uid, "bought", qty=qty, total=total, currency=CURRENCY)
            else:
                if current_qty < qty:
                    c.rollback()
                    await show_screen(q, uid, "stock", tr(uid, "no_stock"))
                    return
                c.execute("UPDATE users SET balance=balance+? WHERE uid=?", (total, uid))
                c.execute("UPDATE inventory SET qty=qty-? WHERE uid=? AND product=?",
                          (qty, uid, key))
                msg = tr(uid, "sold", qty=qty, total=total, currency=CURRENCY)
            c.execute("""INSERT INTO trades(uid,product,side,qty,unit_price,total,created_at)
                         VALUES(?,?,?,?,?,?,?)""",
                      (uid, key, side, qty, price, total, stamp(now())))
            c.commit()
        await show_screen(q, uid, "done", "✅ " + msg, main_keyboard(uid))
    elif data == "admin":
        if uid not in ADMIN_IDS:
            await show_screen(q, uid, "admin", tr(uid, "admin_only"))
            return
        with db() as c:
            users = c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
            trades = c.execute("SELECT COUNT(*) n FROM trades").fetchone()["n"]
        status = "ENDED" if setting("round_ended") == "1" else "ACTIVE"
        await show_screen(q, uid, "admin",
                          tr(uid, "admin", users=users, trades=trades, status=status))
    else:
        await show_screen(q, uid, "unknown", tr(uid, "unknown"), main_keyboard(uid))

async def precheckout_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.pre_checkout_query
    try:
        parts = query.invoice_payload.split(":")
        if len(parts) != 4 or parts[0] != "vegex_topup":
            raise ValueError("bad payload")
        uid, stars, credits = map(int, parts[1:])
        if uid != query.from_user.id or TOPUP_PACKAGES.get(stars) != credits or query.currency != "XTR" or query.total_amount != stars:
            raise ValueError("payment mismatch")
    except Exception:
        await query.answer(ok=False, error_message="Վճարման տվյալները սխալ են։ Խնդրում եմ կրկին փորձել։")
        return
    await query.answer(ok=True)

async def successful_payment_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    payment = update.message.successful_payment
    uid = update.effective_user.id
    try:
        parts = payment.invoice_payload.split(":")
        if len(parts) != 4 or parts[0] != "vegex_topup":
            raise ValueError("bad payload")
        target_uid, stars, credits = map(int, parts[1:])
        if target_uid != uid or TOPUP_PACKAGES.get(stars) != credits or payment.currency != "XTR" or payment.total_amount != stars:
            raise ValueError("payment mismatch")
    except Exception:
        log.error("Rejected invalid successful payment payload for user %s", uid)
        await update.message.reply_text("Վճարումը ստացվել է, բայց տվյալները չհաստատվեցին։ Կապվիր ադմինի հետ։")
        return

    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        try:
            c.execute("INSERT INTO payments(uid,telegram_charge_id,stars,credits,created_at) VALUES(?,?,?,?,?)",
                      (uid, payment.telegram_payment_charge_id, stars, credits, stamp(now())))
        except sqlite3.IntegrityError:
            c.rollback()
            await update.message.reply_text("Այս վճարումն արդեն հաշվառված է։")
            return
        c.execute("UPDATE users SET balance=balance+? WHERE uid=?", (credits, uid))
        c.commit()
    await update.message.reply_text(
        f"🎉 <b>Լիցքավորումը հաջողվեց։</b>\n+{credits:,} VGC\n⭐ Վճարված՝ {stars} Stars",
        parse_mode=ParseMode.HTML,
        reply_markup=main_keyboard(uid),
    )


def build_balance_screen(user):
    """Single source of truth for both /balance and the inline balance button."""
    register_user(user)
    uid = user.id
    with db() as c:
        row = c.execute(
            "SELECT balance, username FROM users WHERE uid = ?", (uid,)
        ).fetchone()
    if row is None:
        raise RuntimeError(f"Balance row missing after registration for uid={uid}")
    screen_text = tr(
        uid, "balance",
        balance=int(row["balance"] or 0),
        username=row["username"] or "—",
        uid=uid,
        currency=CURRENCY,
    )
    return screen_text, balance_keyboard(uid)


async def balance_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user is None or update.effective_message is None:
        return
    try:
        screen_text, markup = build_balance_screen(user)
        await update.effective_message.reply_text(
            screen_text, parse_mode=ParseMode.HTML, reply_markup=markup
        )
    except Exception:
        log.exception("Failed to show /balance for user %s", user.id)
        await update.effective_message.reply_text(
            "⚠️ Բալանսը բացել չհաջողվեց։ Խնդիրը գրանցվել է, փորձիր կրկին։"
        )


async def balance_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Dedicated callback handler so the balance button cannot be swallowed by other routes."""
    query = update.callback_query
    if query is None:
        return
    await query.answer()
    user = query.from_user
    try:
        screen_text, markup = build_balance_screen(user)
        await show_screen(query, user.id, "balance", screen_text, markup)
    except Exception:
        log.exception("Failed to show balance button for user %s", user.id)
        try:
            await query.message.reply_text(
                "⚠️ Բալանսը բացել չհաջողվեց։ Փորձիր /balance հրամանը։"
            )
        except Exception:
            log.exception("Could not send balance fallback for user %s", user.id)

async def donate_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    register_user(user)
    uid = user.id
    text = ("💎 <b>VEGEX BALANCE CENTER</b>\n\n"
            "Ընտրիր լիցքավորման փաթեթը։ Վճարումը կատարվում է Telegram Stars-ով։\n"
            "⭐ Stars-ը փոխարկվում է խաղային VGC բալանսի։")
    await update.message.reply_text(text, parse_mode=ParseMode.HTML,
                                    reply_markup=donate_keyboard(uid))

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    register_user(user)
    text = (
        "📖 <b>VEGEX հրամաններ</b>\n\n"
        "/start — բացել գլխավոր մենյուն\n"
        "/balance — տեսնել բալանսը\n"
        "/donate — լիցքավորել խաղային բալանսը\n"
        "/admin — ադմին վահանակ (միայն ադմինի համար)\n"
        "/help — օգնություն"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.HTML,
                                    reply_markup=main_keyboard(user.id))


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    register_user(update.effective_user)
    if uid not in ADMIN_IDS:
        await update.message.reply_text(tr(uid, "admin_only"))
        return
    with db() as c:
        users = c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
        trades = c.execute("SELECT COUNT(*) n FROM trades").fetchone()["n"]
        totals = c.execute("SELECT COALESCE(SUM(balance),0) n FROM users").fetchone()["n"]
    status = "ENDED" if setting("round_ended") == "1" else "ACTIVE"
    await update.message.reply_text(
        tr(uid, "admin", users=users, trades=trades, status=status)
        + f"\nTotal game credits: {totals} {CURRENCY}",
        parse_mode=ParseMode.HTML
    )

async def post_init(app: Application):
    # Publish the supported slash commands in Telegram's command menu.
    await app.bot.set_my_commands([
        BotCommand("start", "🚀 Սկսել"),
        BotCommand("balance", "💰 Իմ բալանսը"),
        BotCommand("donate", "⭐ Լիցքավորել բալանսը"),
        BotCommand("help", "❓ Օգնություն"),
        BotCommand("admin", "🛠 Ադմին (միայն ադմինի համար)"),
    ])
    app.job_queue.run_repeating(update_prices_job, interval=PRICE_INTERVAL_SECONDS,
                                first=PRICE_INTERVAL_SECONDS, name="price_updates")
    app.job_queue.run_repeating(end_round_job, interval=30, first=5, name="round_check")

def main():
    if TOKEN == "PASTE_YOUR_BOT_TOKEN_HERE":
        raise SystemExit("Set BOT_TOKEN first. See README instructions.")
    init_db()
    app = Application.builder().token(TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("balance", balance_command))
    app.add_handler(CommandHandler("donate", donate_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(PreCheckoutQueryHandler(precheckout_handler))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment_handler))
    # Register the exact balance callback before the general callback router.
    app.add_handler(CallbackQueryHandler(balance_button, pattern=r"^balance$"))
    app.add_handler(CallbackQueryHandler(callback))
    log.info("VEGEX is starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
