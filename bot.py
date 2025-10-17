import asyncio
import os
import requests
from telegram import Bot
from telegram.error import TelegramError
import logging
import time
import random

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID", "@tononline247")
THRESHOLD = float(os.getenv("THRESHOLD", "0.01"))
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "30"))
COIN_ID = os.getenv("COIN_ID", "the-open-network")

PRICE_URL = f"https://api.coingecko.com/api/v3/simple/price?ids={COIN_ID}&vs_currencies=usd&include_24hr_change=true"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

if not TELEGRAM_TOKEN:
    logger.error("TELEGRAM_TOKEN не установлен! Добавьте его в переменные окружения.")
    exit(1)

last_price = None

CRAZY_PHRASES_PUMP = [
    "HOLY FUCKING PUMP! 🚀",
    "WHAT THE ACTUAL FUCK?! 😱", 
    "GODDAMN THIS IS CRAZY! 🔥",
    "ARE YOU FUCKING KIDDING ME?! 🤯",
    "THIS IS ABSOLUTELY INSANE! 💥",
    "WHAT THE FUCK IS HAPPENING?! 🎯",
    "THIS SHIT IS GOING PARABOLIC! 📈",
    "HOLY FUCKING BALLS! 🚀",
    "GODDAMN SON! 🔥",
    "THIS IS FUCKING NUTS! 🌰",
    "PUMP IT FUCKING HARDER! ⚡",
    "ABSOLUTELY MIND-BLOWING! 💎",
    "WHAT A FUCKING RIDE! 🎢",
    "THIS IS UNREAL! 🌕",
    "FUCKING MOON MISSION! 🚀"
]

CRAZY_PHRASES_DUMP = [
    "HOLY FUCKING DUMP! 💩",
    "WHAT THE ACTUAL FUCK?! 😨", 
    "GODDAMN THIS IS BRUTAL! 🔪",
    "ARE YOU FUCKING KIDDING ME?! 😱",
    "THIS IS ABSOLUTELY SAVAGE! 💀",
    "WHAT THE FUCK IS HAPPENING?! 🩸",
    "THIS SHIT IS DUMPING HARD! 📉",
    "HOLY FUCKING BLOODBATH! 🩸",
    "GODDAMN THIS HURTS! 💔",
    "THIS IS FUCKING PAINFUL! 😫",
    "DUMP IT FUCKING HARDER! ⚡",
    "ABSOLUTELY BRUTAL! 🔥",
    "WHAT A FUCKING NIGHTMARE! 😨",
    "THIS IS UNREAL PAIN! 💀",
    "FUCKING HELL! 🔥"
]

CRAZY_PHRASES_CRAZY = [
    "HOLY FUCKING VOLATILITY! ⚡",
    "WHAT THE ACTUAL FUCK IS THIS?! 🎢", 
    "GODDAMN THIS IS WILD! 🔥",
    "ARE YOU FUCKING SEEING THIS?! 🤯",
    "THIS IS ABSOLUTELY BANANAS! 🍌",
    "WHAT IN THE FUCKING WORLD?! 🌍",
    "THIS SHIT IS CRAZY VOLATILE! ⚡",
    "HOLY FUCKING ROLLERCOASTER! 🎢",
    "GODDAMN THIS IS NUTS! 🌰",
    "THIS IS FUCKING INSANE! 💥",
    "VOLATILITY THROUGH THE ROOF! 🚀",
    "ABSOLUTELY MENTAL! 🧠",
    "WHAT A FUCKING SHOW! 🎪",
    "THIS IS UNREAL ACTION! ⚡",
    "FUCKING WILD RIDE! 🎢"
]

def get_crazy_phrase(change_24h, diff):
    if diff is None:
        return ""
    
    if abs(diff) > 0.10:
        return random.choice(CRAZY_PHRASES_CRAZY) + "\n"
    elif diff > 0.06:
        return random.choice(CRAZY_PHRASES_PUMP) + "\n"
    elif diff < -0.06:
        return random.choice(CRAZY_PHRASES_DUMP) + "\n"
    elif abs(diff) > 0.03:
        if diff > 0:
            return random.choice(CRAZY_PHRASES_PUMP) + "\n"
        else:
            return random.choice(CRAZY_PHRASES_DUMP) + "\n"
    return ""

def format_dollar_change(diff):
    if diff is None:
        return ""
    
    if diff > 0:
        return f"+${abs(diff):.2f}"
    else:
        return f"-${abs(diff):.2f}"

def create_ton_message(price, change, diff=None):
    if change > 0:
        arrow = "↗️"
        color = "🟢"
    else:
        arrow = "↘️" 
        color = "🔴"
    
    dollar_change = format_dollar_change(diff)
    crazy_text = get_crazy_phrase(change, diff if diff else 0)
    
    message = (
        f"{crazy_text}"
        f"💎 TON | ${price:.2f} | {dollar_change}\n"
        f"{color} {change:+.2f}% {arrow} | 24h\n"
    )
    return message

async def get_price():
    try:
        response = requests.get(PRICE_URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if COIN_ID in data:
                price = data[COIN_ID]["usd"]
                change_24h = data[COIN_ID].get("usd_24h_change", 0)
                return price, change_24h
        return None, None
    except Exception as e:
        logger.error(f"Ошибка получения цены: {e}")
        return None, None

async def send_telegram_message(bot, message):
    try:
        await bot.send_message(
            chat_id=CHAT_ID, 
            text=message, 
            parse_mode="Markdown"
        )
        logger.info("Сообщение отправлено в Telegram")
        return True
    except Exception as e:
        logger.error(f"Ошибка отправки в Telegram: {e}")
        return False

async def watch_price(bot):
    global last_price
    
    logger.info(f"Начинаю мониторинг {COIN_ID}...")
    logger.info(f"Порог изменения: ${THRESHOLD}")
    logger.info(f"Интервал проверки: {CHECK_INTERVAL} секунд")
    logger.info(f"Канал: {CHAT_ID}")
    
    while True:
        try:
            price, change_24h = await get_price()
            
            if price is not None:
                logger.info(f"Текущая цена: ${price:.2f} | Изменение 24ч: {change_24h:+.2f}%")
                
                if last_price is None:
                    last_price = price
                    message = create_ton_message(price, change_24h)
                    await send_telegram_message(bot, message)
                    
                elif abs(price - last_price) >= THRESHOLD:
                    diff = price - last_price
                    logger.info(f"Изменение цены: {format_dollar_change(diff)}")
                    message = create_ton_message(price, change_24h, diff)
                    await send_telegram_message(bot, message)
                    last_price = price
            else:
                logger.warning("Не удалось получить цену")
                    
        except Exception as e:
            logger.error(f"Ошибка в цикле мониторинга: {e}")
            
        await asyncio.sleep(CHECK_INTERVAL)

async def main():
    logger.info("=" * 50)
    logger.info("🚀 Запуск Telegram бота для мониторинга TON")
    logger.info("=" * 50)
    
    bot = Bot(token=TELEGRAM_TOKEN)
    
    async with bot:
        try:
            me = await bot.get_me()
            logger.info(f"✅ Бот подключен: @{me.username}")
            logger.info(f"✅ ID бота: {me.id}")
            await watch_price(bot)
        except Exception as e:
            logger.error(f"❌ Ошибка запуска бота: {e}")
            logger.error("Проверьте TELEGRAM_TOKEN в переменных окружения")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n⛔ Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
