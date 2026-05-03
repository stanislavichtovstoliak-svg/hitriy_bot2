import telebot

TOKEN = '8799144349:AAGu_QfPPmOiwpPYl10O3Fd_T3AXT9P2Adk'
bot = telebot.TeleBot(TOKEN)

@bot.message_handler(commands=['start'])
def start(m):
    bot.send_message(m.chat.id, "🎮 Бот работает! Пиши 'команды'")

@bot.message_handler(func=lambda m: m.text and m.text.lower() == 'команды')
def commands(m):
    bot.send_message(m.chat.id, "📋 Привет! Бот в разработке. Скоро добавим:\n• Работа\n• Слоты\n• Рулетка\n• Банк\n• Лотерея")

print("Бот запущен!")
bot.infinity_polling()
