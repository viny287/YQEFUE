// Telegram Web App API
let tg = window.Telegram?.WebApp;
let userId = null;
let username = "Player";
let gameId = null;
let playerTeam = null;
let playerRole = null;
let countdownInterval = null;
let updateInterval = null;
let currentGameState = null;

// API URL - измените на свой URL сервера
const API_URL = window.location.origin;

// Инициализация
document.addEventListener('DOMContentLoaded', () => {
    if (tg) {
        tg.expand();
        tg.ready();
        
        // Получить данные пользователя из Telegram
        if (tg.initDataUnsafe?.user) {
            userId = tg.initDataUnsafe.user.id;
            username = tg.initDataUnsafe.user.first_name || "Player";
        }
    }
    
    // Получить game_id из URL
    const urlParams = new URLSearchParams(window.location.search);
    gameId = urlParams.get('game_id') || 'test_game';
    
    // Если нет userId (для тестирования), генерировать случайный
    if (!userId) {
        userId = Math.floor(Math.random() * 1000000);
        username = `Player${userId}`;
    }
    
    initEventListeners();
    loadGameState();
    
    // Обновлять состояние игры каждые 2 секунды
    updateInterval = setInterval(loadGameState, 2000);
});

function initEventListeners() {
    // Админ кнопка
    document.getElementById('admin-btn').addEventListener('click', activateAdminMode);
    
    // Кнопки выбора роли
    document.querySelectorAll('.role-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const slot = e.target.closest('.role-slot');
            const team = slot.dataset.team;
            const role = slot.dataset.role;
            joinGame(team, role);
        });
    });
    
    // Кнопка отмены
    document.getElementById('cancel-btn').addEventListener('click', leaveGame);
    
    // Агент - подать подсказку
    document.getElementById('submit-clue').addEventListener('click', submitClue);
    
    // Игрок - завершить ход
    document.getElementById('end-turn').addEventListener('click', endTurn);
    
    // Новая игра
    document.getElementById('new-game-btn').addEventListener('click', () => {
        location.reload();
    });
}

async function loadGameState() {
    try {
        const response = await fetch(`${API_URL}/api/game/${gameId}/state?user_id=${userId}`);
        const data = await response.json();
        currentGameState = data;
        
        updateUI(data);
    } catch (error) {
        console.error('Error loading game state:', error);
    }
}

function updateUI(gameState) {
    const state = gameState.state;
    
    if (state === 'waiting' || state === 'countdown') {
        showLobbyScreen(gameState);
    } else if (state === 'spymaster_turn' || state === 'operative_turn') {
        showGameScreen(gameState);
    } else if (state === 'finished') {
        showVictoryScreen(gameState);
    }
}

function showLobbyScreen(gameState) {
    document.getElementById('lobby-screen').classList.remove('hidden');
    document.getElementById('game-screen').classList.add('hidden');
    document.getElementById('victory-screen').classList.add('hidden');
    
    // Скрыть админ кнопку, если уже активирован админ режим или это не админ
    if (gameState.admin_mode || userId !== 1044738445) {
        document.getElementById('admin-button-container').classList.add('hidden');
    }
    
    // Обновить слоты ролей
    document.querySelectorAll('.role-slot').forEach(slot => {
        const team = slot.dataset.team;
        const role = slot.dataset.role;
        const btn = slot.querySelector('.role-btn');
        const playerName = slot.querySelector('.player-name');
        
        const key = `${team}_${role}`;
        const isTaken = Object.keys(gameState).some(k => k === key);
        
        // Проверить, занято ли место
        let occupied = false;
        for (let playerId in gameState) {
            if (playerId.startsWith(team) && playerId.includes(role)) {
                occupied = true;
                break;
            }
        }
        
        if (occupied) {
            btn.disabled = true;
            btn.textContent = 'ЗАНЯТО';
            playerName.classList.remove('hidden');
            playerName.textContent = '✓';
        } else {
            btn.disabled = false;
            btn.textContent = 'ВЫБРАТЬ';
            playerName.classList.add('hidden');
        }
    });
    
    // Показать/скрыть кнопку отмены
    if (gameState.player_info) {
        document.getElementById('cancel-btn').classList.remove('hidden');
        playerTeam = gameState.player_info.team;
        playerRole = gameState.player_info.role;
    } else {
        document.getElementById('cancel-btn').classList.add('hidden');
    }
    
    // Обратный отсчет
    if (gameState.state === 'countdown') {
        startCountdown();
    } else {
        stopCountdown();
    }
}

function startCountdown() {
    let seconds = 10;
    const display = document.getElementById('countdown-display');
    display.classList.remove('hidden');
    
    if (countdownInterval) clearInterval(countdownInterval);
    
    countdownInterval = setInterval(() => {
        display.textContent = `ИГРА НАЧНЕТСЯ ЧЕРЕЗ ${seconds}...`;
        seconds--;
        
        if (seconds < 0) {
            clearInterval(countdownInterval);
            startGameAPI();
        }
    }, 1000);
}

function stopCountdown() {
    if (countdownInterval) {
        clearInterval(countdownInterval);
        countdownInterval = null;
    }
    document.getElementById('countdown-display').classList.add('hidden');
}

function showGameScreen(gameState) {
    document.getElementById('lobby-screen').classList.add('hidden');
    document.getElementById('game-screen').classList.remove('hidden');
    document.getElementById('victory-screen').classList.add('hidden');
    
    // Обновить счет
    document.getElementById('red-remaining').textContent = gameState.red_remaining;
    document.getElementById('blue-remaining').textContent = gameState.blue_remaining;
    
    // Обновить индикатор хода
    const turnText = document.getElementById('current-turn-text');
    if (gameState.state === 'spymaster_turn') {
        turnText.textContent = `ХОД ${gameState.current_team === 'red' ? 'КРАСНЫХ' : 'СИНИХ'} - АГЕНТ`;
    } else {
        turnText.textContent = `ХОД ${gameState.current_team === 'red' ? 'КРАСНЫХ' : 'СИНИХ'} - ИГРОК`;
    }
    
    // Обновить подсказку
    const clueText = document.getElementById('clue-text');
    if (gameState.clue_word && gameState.state === 'operative_turn') {
        clueText.textContent = `${gameState.clue_word} - ${gameState.clue_number}`;
    } else if (gameState.state === 'spymaster_turn') {
        clueText.textContent = 'ЖДИТЕ, ПОКА АГЕНТ ДАСТ ПОДСКАЗКУ';
    }
    
    // Обновить игровое поле
    updateGameBoard(gameState);
    
    // Показать соответствующую панель управления
    const playerInfo = gameState.player_info;
    if (playerInfo) {
        const isMyTurn = playerInfo.team === gameState.current_team;
        const isSpymaster = playerInfo.role === 'spymaster';
        const isOperative = playerInfo.role === 'operative';
        
        if (isMyTurn && isSpymaster && gameState.state === 'spymaster_turn') {
            document.getElementById('spymaster-panel').classList.remove('hidden');
            document.getElementById('operative-panel').classList.add('hidden');
        } else if (isMyTurn && isOperative && gameState.state === 'operative_turn') {
            document.getElementById('spymaster-panel').classList.add('hidden');
            document.getElementById('operative-panel').classList.remove('hidden');
            document.getElementById('guesses-remaining').textContent = 
                `Попыток: ${gameState.guesses_remaining}`;
        } else {
            document.getElementById('spymaster-panel').classList.add('hidden');
            document.getElementById('operative-panel').classList.add('hidden');
        }
    }
}

function updateGameBoard(gameState) {
    const board = document.getElementById('game-board');
    board.innerHTML = '';
    
    const playerInfo = gameState.player_info;
    const isSpymaster = playerInfo && playerInfo.role === 'spymaster';
    const isOperative = playerInfo && playerInfo.role === 'operative';
    const isMyTurn = playerInfo && playerInfo.team === gameState.current_team;
    const canGuess = isMyTurn && isOperative && gameState.state === 'operative_turn';
    
    gameState.cards.forEach((card, index) => {
        const cardEl = document.createElement('div');
        cardEl.className = 'card';
        cardEl.textContent = card.word;
        cardEl.dataset.index = index;
        
        // Если карта раскрыта, показать цвет
        if (card.revealed) {
            cardEl.classList.add('revealed');
            cardEl.classList.add(card.type);
        } else {
            // Агенты видят все цвета через подсветку
            if (isSpymaster && card.type !== 'hidden') {
                cardEl.classList.add(`spymaster-${card.type}`);
            }
            
            // Игроки могут нажимать только в свой ход
            if (canGuess) {
                cardEl.addEventListener('click', () => makeGuess(index));
            } else {
                cardEl.classList.add('disabled');
            }
        }
        
        board.appendChild(cardEl);
    });
}

function showVictoryScreen(gameState) {
    document.getElementById('lobby-screen').classList.add('hidden');
    document.getElementById('game-screen').classList.add('hidden');
    document.getElementById('victory-screen').classList.remove('hidden');
    
    const victoryText = document.getElementById('victory-text');
    const winnerTeam = document.getElementById('winner-team');
    
    if (gameState.winner === 'red') {
        victoryText.textContent = '🔴 КРАСНЫЕ ПОБЕДИЛИ!';
        victoryText.style.color = '#e74c3c';
        winnerTeam.textContent = '🔴';
    } else {
        victoryText.textContent = '🔵 СИНИЕ ПОБЕДИЛИ!';
        victoryText.style.color = '#3498db';
        winnerTeam.textContent = '🔵';
    }
}

// API Calls

async function activateAdminMode() {
    try {
        const response = await fetch(`${API_URL}/api/game/${gameId}/admin`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: userId })
        });
        
        const data = await response.json();
        if (data.success) {
            loadGameState();
        } else {
            alert('У вас нет прав администратора!');
        }
    } catch (error) {
        console.error('Error activating admin mode:', error);
    }
}

async function joinGame(team, role) {
    try {
        const response = await fetch(`${API_URL}/api/game/${gameId}/join`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: userId,
                username: username,
                team: team,
                role: role
            })
        });
        
        const data = await response.json();
        if (data.success) {
            playerTeam = team;
            playerRole = role;
            loadGameState();
        } else {
            alert('Это место уже занято!');
        }
    } catch (error) {
        console.error('Error joining game:', error);
    }
}

async function leaveGame() {
    try {
        const response = await fetch(`${API_URL}/api/game/${gameId}/leave`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: userId })
        });
        
        const data = await response.json();
        if (data.success) {
            playerTeam = null;
            playerRole = null;
            loadGameState();
        }
    } catch (error) {
        console.error('Error leaving game:', error);
    }
}

async function startGameAPI() {
    try {
        await fetch(`${API_URL}/api/game/${gameId}/start`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        loadGameState();
    } catch (error) {
        console.error('Error starting game:', error);
    }
}

async function submitClue() {
    const wordInput = document.getElementById('clue-input');
    const numberSelect = document.getElementById('clue-number');
    
    const word = wordInput.value.trim().toUpperCase();
    const number = parseInt(numberSelect.value);
    
    if (!word) {
        alert('Введите подсказку!');
        return;
    }
    
    // Проверка на максимум 2 слова
    const words = word.split(/\s+/);
    if (words.length > 2) {
        alert('Максимум 2 слова!');
        return;
    }
    
    try {
        const response = await fetch(`${API_URL}/api/game/${gameId}/clue`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: userId,
                word: word,
                number: number
            })
        });
        
        const data = await response.json();
        if (data.success) {
            wordInput.value = '';
            numberSelect.value = '0';
            loadGameState();
        }
    } catch (error) {
        console.error('Error submitting clue:', error);
    }
}

async function makeGuess(cardIndex) {
    try {
        const response = await fetch(`${API_URL}/api/game/${gameId}/guess`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: userId,
                card_index: cardIndex
            })
        });
        
        const data = await response.json();
        if (data.success) {
            loadGameState();
        }
    } catch (error) {
        console.error('Error making guess:', error);
    }
}

async function endTurn() {
    try {
        const response = await fetch(`${API_URL}/api/game/${gameId}/end_turn`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: userId })
        });
        
        const data = await response.json();
        if (data.success) {
            loadGameState();
        }
    } catch (error) {
        console.error('Error ending turn:', error);
    }
}
