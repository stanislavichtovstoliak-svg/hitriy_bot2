import telebot
import random
import json
import os
from datetime import datetime
import time

TOKEN = '8799144349:AAGu_QfPPmOiwpPYl10O3Fd_T3AXT9P2Adk'
bot = telebot.TeleBot(TOKEN)

DATA_FILE = 'users.json'

# ========== СОХРАНЕНИЯ ==========
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

data = load_data()

# ========== ПЕРЕМЕННЫЕ ==========
duels = {}

def get_user(user_id, username=None):
    uid = str(user_id)
    if uid not in data:
        data[uid] = {
            'money': 500,
            'last_duel': None,
            'username': username,
            'total_earned': 0,
            'wins': 0,
            'losses': 0
        }
        save_data(data)
    else:
        if username and data[uid].get('username') != username:
            data[uid]['username'] = username
            save_data(data)
    return data[uid]

def can_duel(uid):
    user = get_user(uid)
    last = user.get('last_duel')
    if last:
        diff = time.time() - last
        if diff < 600:  # 10 минут КД
            return 600 - int(diff)
    return 0

def set_duel_cooldown(uid):
    user = get_user(uid)
    user['last_duel'] = time.time()
    save_data(data)

# ========== КНОПКИ ==========
def duel_keyboard():
    kb = telebot.types.InlineKeyboardMarkup(row_width=3)
    kb.add(
        telebot.types.InlineKeyboardButton("⚔️ АТАКА", callback_data='duel_attack'),
        telebot.types.InlineKeyboardButton("🛡️ ЗАЩИТА", callback_data='duel_defense'),
        telebot.types.InlineKeyboardButton("💊 ЛЕЧЕНИЕ", callback_data='duel_heal')
    )
    return kb

# ========== ДУЭЛЬ ==========
@bot.message_handler(commands=['start'])
def start_cmd(m):
    u = get_user(m.from_user.id, m.from_user.username)
    bot.send_message(m.chat.id,
        f"🎮 ХИТРЫЙ ЕВРЕЙ 🎮\n\n"
        f"👋 Привет, @{m.from_user.username}!\n"
        f"💰 Баланс: {u['money']} шекелей\n\n"
        f"🏆 ДУЭЛЬ С БОТОМ 🏆\n"
        f"• Каждые 10 минут можно сразиться\n"
        f"• Выигрыш: 100-500 шекелей\n"
        f"• Напиши 'дуэль' или 'игра' чтобы начать!")

@bot.message_handler(func=lambda m: m.text and m.text.lower() in ['дуэль', 'игра', 'сразиться'])
def start_duel(m):
    uid = m.from_user.id
    u = get_user(uid, m.from_user.username)
    
    cd = can_duel(uid)
    if cd > 0:
        bot.send_message(m.chat.id, f"⏰ Отдыхай {cd//60} мин {cd%60} сек до следующей дуэли!")
        return
    
    # Создаём новую дуэль
    duels[uid] = {
        'player_hp': 100,
        'bot_hp': 100,
        'player_defense': False,
        'in_progress': True
    }
    
    msg = f"🏆 ДУЭЛЬ НАЧАЛАСЬ! 🏆\n\n"
    msg += f"💚 Твоё HP: {duels[uid]['player_hp']}\n"
    msg += f"❤️ HP Бота: {duels[uid]['bot_hp']}\n\n"
    msg += f"🔽 Твой ход! Выбери действие:"
    
    bot.send_message(m.chat.id, msg, reply_markup=duel_keyboard())

@bot.callback_query_handler(func=lambda c: c.data.startswith('duel_'))
def duel_action(c):
    uid = c.from_user.id
    action = c.data.split('_')[1]
    
    if uid not in duels or not duels[uid]['in_progress']:
        bot.answer_callback_query(c.id, "❌ Дуэль не найдена! Напиши 'дуэль'", show_alert=True)
        return
    
    game = duels[uid]
    
    # Ход игрока
    player_damage = 0
    heal = 0
    
    if action == 'attack':
        player_damage = random.randint(15, 35)
        game['player_defense'] = False
        action_text = f"⚔️ Ты атаковал и нанёс {player_damage} урона!"
    elif action == 'defense':
        game['player_defense'] = True
        action_text = "🛡️ Ты встал в защиту!"
    elif action == 'heal':
        heal = random.randint(15, 30)
        game['player_hp'] = min(100, game['player_hp'] + heal)
        game['player_defense'] = False
        action_text = f"💊 Ты полечился и восстановил {heal} HP!"
    else:
        bot.answer_callback_query(c.id, "❌ Ошибка!", show_alert=True)
        return
    
    # Проверка смерти игрока
    if game['player_hp'] <= 0:
        game['in_progress'] = False
        u = get_user(uid)
        u['losses'] += 1
        save_data(data)
        bot.edit_message_text(f"💀 ТЫ ПРОИГРАЛ! 💀\n\nБот победил!\n💰 Выигрыш: 0 шекелей", c.message.chat.id, c.message.message_id)
        bot.answer_callback_query(c.id)
        del duels[uid]
        set_duel_cooldown(uid)
        return
    
    # Ход бота
    bot_action = random.choice(['attack', 'attack', 'attack', 'defense', 'heal'])
    bot_damage = 0
    
    if bot_action == 'attack':
        bot_damage = random.randint(10, 30)
        if game['player_defense']:
            bot_damage = bot_damage // 2
            action_text += f"\n\n🛡️ Бот атаковал, но ты защитился! -{bot_damage} HP"
        else:
            action_text += f"\n\n⚔️ Бот атаковал и нанёс {bot_damage} урона!"
        game['player_hp'] -= bot_damage
    elif bot_action == 'defense':
        action_text += "\n\n🛡️ Бот встал в защиту!"
    elif bot_action == 'heal':
        bot_heal = random.randint(10, 25)
        game['bot_hp'] = min(100, game['bot_hp'] + bot_heal)
        action_text += f"\n\n💊 Бот полечился и восстановил {bot_heal} HP!"
    
    # Проверка смерти
    if game['player_hp'] <= 0:
        game['in_progress'] = False
        u = get_user(uid)
        u['losses'] += 1
        save_data(data)
        bot.edit_message_text(f"💀 ТЫ ПРОИГРАЛ! 💀\n\n{action_text}\n\n💚 Твоё HP: 0\n❤️ HP Бота: {game['bot_hp']}\n💰 Выигрыш: 0 шекелей", c.message.chat.id, c.message.message_id)
        bot.answer_callback_query(c.id)
        del duels[uid]
        set_duel_cooldown(uid)
        return
    
    if game['bot_hp'] <= 0:
        game['in_progress'] = False
        win_amount = random.randint(100, 500)
        u = get_user(uid)
        u['money'] += win_amount
        u['total_earned'] += win_amount
        u['wins'] += 1
        save_data(data)
        
        msg = f"🏆 ТЫ ПОБЕДИЛ! 🏆\n\n{action_text}\n\n💚 Твоё HP: {game['player_hp']}\n❤️ HP Бота: 0\n💰 ВЫИГРЫШ: +{win_amount} шекелей!\n💵 Баланс: {u['money']}"
        bot.edit_message_text(msg, c.message.chat.id, c.message.message_id)
        bot.answer_callback_query(c.id)
        del duels[uid]
        set_duel_cooldown(uid)
        return
    
    # Продолжаем дуэль
    msg = f"🏆 ДУЭЛЬ ПРОДОЛЖАЕТСЯ 🏆\n\n{action_text}\n\n💚 Твоё HP: {game['player_hp']}\n❤️ HP Бота: {game['bot_hp']}\n\n🔽 Твой ход!"
    
    bot.edit_message_text(msg, c.message.chat.id, c.message.message_id, reply_markup=duel_keyboard())
    bot.answer_callback_query(c.id)

@bot.message_handler(func=lambda m: m.text and m.text.lower() in ['баланс', 'деньги'])
def balance_cmd(m):
    u = get_user(m.from_user.id, m.from_user.username)
    bot.send_message(m.chat.id, f"💰 БАЛАНС 💰\n\n💵 {u['money']} шекелей\n🏆 Побед: {u['wins']}\n💀 Поражений: {u['losses']}\n💎 Всего заработано: {u['total_earned']}")

@bot.message_handler(func=lambda m: m.text and m.text.lower() in ['профиль', 'стата'])
def profile_cmd(m):
    u = get_user(m.from_user.id, m.from_user.username)
    msg = f"📊 ПРОФИЛЬ 📊\n\n"
    msg += f"👤 @{u.get('username') or 'Игрок'}\n"
    msg += f"💰 Денег: {u['money']}\n"
    msg += f"📈 Всего заработал: {u['total_earned']}\n"
    msg += f"🏆 Побед в дуэлях: {u['wins']}\n"
    msg += f"💀 Поражений: {u['losses']}"
    bot.send_message(m.chat.id, msg)

@bot.message_handler(func=lambda m: m.text and m.text.lower() == 'команды')
def commands_cmd(m):
    msg = f"📋 КОМАНДЫ 📋\n\n"
    msg += f"🏆 дуэль / игра - сразиться с ботом\n"
    msg += f"💰 баланс / деньги - проверить баланс\n"
    msg += f"📊 профиль / стата - твоя статистика\n"
    msg += f"📋 команды - этот список"
    bot.send_message(m.chat.id, msg)

# ========== ЗАПУСК ==========
print("=" * 40)
print("🎮 ХИТРЫЙ ЕВРЕЙ — ДУЭЛЬ С БОТОМ")
print("🏆 КД: 10 минут")
print("💰 Выигрыш: 100-500 шекелей")
print("=" * 40)

bot.infinity_polling()
