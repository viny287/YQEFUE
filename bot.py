import telebot
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import threading
import os
from game_logic import get_or_create_game, GameState, Team, Role

# Замените на свой токен
BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
WEBAPP_URL = os.environ.get("WEBAPP_URL", "https://your-webapp-url.com")  # URL вашего веб-приложения

bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__, static_folder='web')
CORS(app)

# Хранилище активных игр по chat_id
active_games = {}

@bot.message_handler(commands=['start'])
def start(message):
    """Начало игры"""
    chat_id = message.chat.id
    game_id = f"game_{chat_id}"
    
    # Создать или получить игру
    game = get_or_create_game(game_id)
    active_games[chat_id] = game_id
    
    # Создать кнопку с веб-приложением
    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    web_app_button = telebot.types.KeyboardButton(
        text="🎮 Играть в Codenames",
        web_app=telebot.types.WebAppInfo(url=f"{WEBAPP_URL}/web/index.html?game_id={game_id}")
    )
    markup.add(web_app_button)
    
    bot.send_message(
        chat_id,
        "Добро пожаловать в футбольный Codenames!\n\n"
        "Нажмите кнопку ниже, чтобы начать игру.",
        reply_markup=markup
    )

@bot.message_handler(content_types=['web_app_data'])
def handle_web_app_data(message):
    """Обработка данных из веб-приложения"""
    data = message.web_app_data.data
    bot.send_message(message.chat.id, f"Получены данные: {data}")

# API endpoints для веб-приложения

@app.route('/web/<path:path>')
def serve_webapp(path):
    """Отдача статических файлов веб-приложения"""
    return send_from_directory('web', path)

@app.route('/api/game/<game_id>/state', methods=['GET'])
def get_game_state(game_id):
    """Получить состояние игры"""
    user_id = int(request.args.get('user_id', 0))
    game = get_or_create_game(game_id)
    return jsonify(game.get_game_state(user_id))

@app.route('/api/game/<game_id>/join', methods=['POST'])
def join_game(game_id):
    """Присоединиться к игре"""
    data = request.json
    user_id = data.get('user_id')
    username = data.get('username', 'Player')
    team = Team(data.get('team'))
    role = Role(data.get('role'))
    
    game = get_or_create_game(game_id)
    
    if game.can_join(team, role):
        success = game.add_player(user_id, username, team, role)
        if success and game.is_full():
            # Начать обратный отсчет
            game.state = GameState.COUNTDOWN
        return jsonify({"success": success, "full": game.is_full()})
    else:
        return jsonify({"success": False, "error": "Position taken"})

@app.route('/api/game/<game_id>/leave', methods=['POST'])
def leave_game(game_id):
    """Покинуть игру"""
    data = request.json
    user_id = data.get('user_id')
    
    game = get_or_create_game(game_id)
    success = game.remove_player(user_id)
    return jsonify({"success": success})

@app.route('/api/game/<game_id>/admin', methods=['POST'])
def activate_admin(game_id):
    """Активировать админ режим"""
    data = request.json
    user_id = data.get('user_id')
    
    game = get_or_create_game(game_id)
    success = game.activate_admin_mode(user_id)
    
    if success:
        # Начать обратный отсчет
        game.state = GameState.COUNTDOWN
        
    return jsonify({"success": success})

@app.route('/api/game/<game_id>/start', methods=['POST'])
def start_game(game_id):
    """Начать игру после обратного отсчета"""
    game = get_or_create_game(game_id)
    success = game.start_game()
    return jsonify({"success": success})

@app.route('/api/game/<game_id>/clue', methods=['POST'])
def give_clue(game_id):
    """Агент дает подсказку"""
    data = request.json
    user_id = data.get('user_id')
    word = data.get('word', '')
    number = data.get('number', 0)
    
    game = get_or_create_game(game_id)
    success = game.give_clue(user_id, word, number)
    return jsonify({"success": success})

@app.route('/api/game/<game_id>/guess', methods=['POST'])
def make_guess(game_id):
    """Игрок делает попытку угадать"""
    data = request.json
    user_id = data.get('user_id')
    card_index = data.get('card_index')
    
    game = get_or_create_game(game_id)
    result = game.make_guess(user_id, card_index)
    return jsonify(result)

@app.route('/api/game/<game_id>/end_turn', methods=['POST'])
def end_turn(game_id):
    """Игрок заканчивает ход"""
    data = request.json
    user_id = data.get('user_id')
    
    game = get_or_create_game(game_id)
    success = game.end_turn(user_id)
    return jsonify({"success": success})

def run_flask():
    """Запуск Flask сервера"""
    app.run(host='0.0.0.0', port=5000, debug=False)

def run_bot():
    """Запуск бота"""
    bot.infinity_polling()

if __name__ == "__main__":
    # Запуск Flask в отдельном потоке
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    
    print("Bot and Flask server started!")
    print(f"Web app URL: {WEBAPP_URL}/web/index.html")
    
    # Запуск бота
    run_bot()
