import random
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum

class Team(Enum):
    RED = "red"
    BLUE = "blue"
    
class Role(Enum):
    SPYMASTER = "spymaster"  # агент
    OPERATIVE = "operative"  # игрок

class CardType(Enum):
    RED = "red"
    BLUE = "blue"
    NEUTRAL = "neutral"
    ASSASSIN = "assassin"

@dataclass
class Player:
    user_id: int
    username: str
    team: Team
    role: Role

@dataclass
class Card:
    word: str
    card_type: CardType
    revealed: bool = False

class GameState(Enum):
    WAITING = "waiting"  # ожидание игроков
    COUNTDOWN = "countdown"  # обратный отсчет
    SPYMASTER_TURN = "spymaster_turn"  # ход агента
    OPERATIVE_TURN = "operative_turn"  # ход игрока
    FINISHED = "finished"  # игра окончена

class CodenamesGame:
    # Футбольные слова
    FOOTBALL_WORDS = [
        "КИТАЙ", "АВТОМАТ", "МУШКА", "КИТ", "ДЕСНА",
        "ПАССАЖ", "НОРКА", "СТРОЙ", "КОРОЛЬ", "САТУРН",
        "СТЕНА", "ФАЛАНГА", "БОКС", "СНАРЯД", "АДВОКАТ",
        "ГРУША", "ПОДКОВА", "ПИРАТ", "БОМБА", "МИР",
        "ЯКОРЬ", "НОТА", "АТЛАНТИДА", "СОБАКА", "УЧИТЕЛЬ"
    ]
    
    ADMIN_ID = 1044738445
    
    def __init__(self, game_id: str):
        self.game_id = game_id
        self.players: Dict[str, Player] = {}  # key: "team_role"
        self.cards: List[Card] = []
        self.state = GameState.WAITING
        self.current_team: Optional[Team] = None
        self.first_team: Optional[Team] = None
        self.clue_word: str = ""
        self.clue_number: int = 0
        self.guesses_remaining: int = 0
        self.red_remaining: int = 0
        self.blue_remaining: int = 0
        self.winner: Optional[Team] = None
        self.admin_mode: bool = False
        self.admin_user_id: Optional[int] = None
        
    def can_join(self, team: Team, role: Role) -> bool:
        """Проверка, можно ли присоединиться к команде с этой ролью"""
        key = f"{team.value}_{role.value}"
        return key not in self.players
    
    def add_player(self, user_id: int, username: str, team: Team, role: Role) -> bool:
        """Добавить игрока"""
        if not self.can_join(team, role):
            return False
        key = f"{team.value}_{role.value}"
        self.players[key] = Player(user_id, username, team, role)
        return True
    
    def remove_player(self, user_id: int) -> bool:
        """Удалить игрока (только до начала игры)"""
        if self.state != GameState.WAITING:
            return False
        for key, player in list(self.players.items()):
            if player.user_id == user_id:
                del self.players[key]
                return True
        return False
    
    def is_full(self) -> bool:
        """Все места заполнены?"""
        return len(self.players) == 4
    
    def activate_admin_mode(self, user_id: int) -> bool:
        """Активировать админ режим"""
        if user_id != self.ADMIN_ID or self.admin_mode:
            return False
        self.admin_mode = True
        self.admin_user_id = user_id
        # Заполнить все роли администратором
        for team in [Team.RED, Team.BLUE]:
            for role in [Role.SPYMASTER, Role.OPERATIVE]:
                self.add_player(user_id, "Admin", team, role)
        return True
    
    def start_game(self):
        """Начать игру"""
        if not self.is_full():
            return False
            
        # Инициализировать карты
        words = random.sample(self.FOOTBALL_WORDS, 25)
        
        # Определить первую команду случайно
        self.first_team = random.choice([Team.RED, Team.BLUE])
        self.current_team = self.first_team
        
        # Распределение карт: первая команда 9, вторая 8, нейтральные 7, ассасин 1
        card_types = []
        if self.first_team == Team.RED:
            card_types = [CardType.RED] * 9 + [CardType.BLUE] * 8
            self.red_remaining = 9
            self.blue_remaining = 8
        else:
            card_types = [CardType.BLUE] * 9 + [CardType.RED] * 8
            self.blue_remaining = 9
            self.red_remaining = 8
            
        card_types += [CardType.NEUTRAL] * 7 + [CardType.ASSASSIN]
        random.shuffle(card_types)
        
        self.cards = [Card(word, card_type) for word, card_type in zip(words, card_types)]
        self.state = GameState.SPYMASTER_TURN
        
        return True
    
    def give_clue(self, user_id: int, word: str, number: int) -> bool:
        """Агент дает подсказку"""
        if self.state != GameState.SPYMASTER_TURN:
            return False
            
        # Проверить, что это агент текущей команды
        key = f"{self.current_team.value}_{Role.SPYMASTER.value}"
        if key not in self.players or self.players[key].user_id != user_id:
            return False
            
        self.clue_word = word.upper()
        self.clue_number = number
        self.guesses_remaining = number + 1  # можно угадать на 1 больше
        self.state = GameState.OPERATIVE_TURN
        return True
    
    def make_guess(self, user_id: int, card_index: int) -> dict:
        """Игрок угадывает карту"""
        if self.state != GameState.OPERATIVE_TURN:
            return {"success": False, "error": "Not operative turn"}
            
        # Проверить, что это игрок текущей команды
        key = f"{self.current_team.value}_{Role.OPERATIVE.value}"
        if key not in self.players or self.players[key].user_id != user_id:
            return {"success": False, "error": "Not your turn"}
            
        if card_index < 0 or card_index >= len(self.cards):
            return {"success": False, "error": "Invalid card"}
            
        card = self.cards[card_index]
        if card.revealed:
            return {"success": False, "error": "Card already revealed"}
            
        card.revealed = True
        self.guesses_remaining -= 1
        
        result = {
            "success": True,
            "card_type": card.card_type.value,
            "word": card.word
        }
        
        # Проверить результат
        if card.card_type == CardType.ASSASSIN:
            # Команда проиграла
            self.winner = Team.BLUE if self.current_team == Team.RED else Team.RED
            self.state = GameState.FINISHED
            result["game_over"] = True
            result["winner"] = self.winner.value
            
        elif card.card_type.value == self.current_team.value:
            # Правильная карта
            if self.current_team == Team.RED:
                self.red_remaining -= 1
                if self.red_remaining == 0:
                    self.winner = Team.RED
                    self.state = GameState.FINISHED
                    result["game_over"] = True
                    result["winner"] = Team.RED.value
            else:
                self.blue_remaining -= 1
                if self.blue_remaining == 0:
                    self.winner = Team.BLUE
                    self.state = GameState.FINISHED
                    result["game_over"] = True
                    result["winner"] = Team.BLUE.value
                    
            # Если еще есть попытки, продолжить
            if self.state != GameState.FINISHED and self.guesses_remaining > 0:
                result["continue"] = True
            else:
                # Ход переходит к другой команде
                self.switch_team()
                
        else:
            # Неправильная карта (противник или нейтральная)
            if card.card_type == CardType.RED:
                self.red_remaining -= 1
                if self.red_remaining == 0:
                    self.winner = Team.RED
                    self.state = GameState.FINISHED
                    result["game_over"] = True
                    result["winner"] = Team.RED.value
            elif card.card_type == CardType.BLUE:
                self.blue_remaining -= 1
                if self.blue_remaining == 0:
                    self.winner = Team.BLUE
                    self.state = GameState.FINISHED
                    result["game_over"] = True
                    result["winner"] = Team.BLUE.value
                    
            # Ход переходит к другой команде
            if self.state != GameState.FINISHED:
                self.switch_team()
                
        return result
    
    def end_turn(self, user_id: int) -> bool:
        """Игрок заканчивает ход (нажимает подтвердить)"""
        if self.state != GameState.OPERATIVE_TURN:
            return False
            
        key = f"{self.current_team.value}_{Role.OPERATIVE.value}"
        if key not in self.players or self.players[key].user_id != user_id:
            return False
            
        self.switch_team()
        return True
    
    def switch_team(self):
        """Переключить команду"""
        self.current_team = Team.BLUE if self.current_team == Team.RED else Team.RED
        self.state = GameState.SPYMASTER_TURN
        self.guesses_remaining = 0
        
    def get_game_state(self, user_id: int) -> dict:
        """Получить состояние игры для конкретного игрока"""
        player_info = None
        for player in self.players.values():
            if player.user_id == user_id:
                player_info = player
                break
                
        is_spymaster = player_info and player_info.role == Role.SPYMASTER
        
        cards_data = []
        for i, card in enumerate(self.cards):
            card_data = {
                "word": card.word,
                "revealed": card.revealed,
                "index": i
            }
            
            # Агенты видят все цвета
            if is_spymaster or card.revealed:
                card_data["type"] = card.card_type.value
            else:
                card_data["type"] = "hidden"
                
            cards_data.append(card_data)
            
        return {
            "game_id": self.game_id,
            "state": self.state.value,
            "current_team": self.current_team.value if self.current_team else None,
            "first_team": self.first_team.value if self.first_team else None,
            "red_remaining": self.red_remaining,
            "blue_remaining": self.blue_remaining,
            "clue_word": self.clue_word,
            "clue_number": self.clue_number,
            "guesses_remaining": self.guesses_remaining,
            "cards": cards_data,
            "player_info": {
                "team": player_info.team.value,
                "role": player_info.role.value
            } if player_info else None,
            "winner": self.winner.value if self.winner else None,
            "admin_mode": self.admin_mode
        }

# Глобальное хранилище игр
games: Dict[str, CodenamesGame] = {}

def get_or_create_game(game_id: str) -> CodenamesGame:
    if game_id not in games:
        games[game_id] = CodenamesGame(game_id)
    return games[game_id]
