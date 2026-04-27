**package.json**
```json
{
  "name": "snake-game",
  "version": "1.0.0",
  "description": "Grid-based Snake Game",
  "main": "index.html",
  "scripts": {
    "start": "npx serve . -p 8080",
    "dev": "npx serve . -p 8080"
  },
  "devDependencies": {
    "serve": "14.2.3"
  }
}
```

**index.html**
```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self';" />
  <title>Snake Game</title>
  <link rel="stylesheet" href="style.css" />
</head>
<body>
  <div id="app">
    <header id="header">
      <h1>Snake Game</h1>
      <div id="score-board">
        <span>Score: <strong id="score-display">0</strong></span>
        <span>High Score: <strong id="high-score-display">0</strong></span>
      </div>
    </header>

    <main id="main">
      <div id="canvas-wrapper">
        <canvas id="game-canvas"></canvas>

        <!-- Instructions Overlay -->
        <div id="overlay-instructions" class="overlay active">
          <div class="overlay-box">
            <h2>How to Play</h2>
            <ul>
              <li><span class="key">&#8593;</span><span class="key">&#8595;</span><span class="key">&#8592;</span><span class="key">&#8594;</span> Arrow keys to move</li>
              <li>Eat <span class="food-dot">&#9632;</span> food to grow and score points</li>
              <li>Avoid walls and your own body</li>
              <li>Each food eaten = <strong>10 points</strong></li>
            </ul>
            <button id="btn-start" class="btn btn-primary">Start Game</button>
          </div>
        </div>

        <!-- Game Over Overlay -->
        <div id="overlay-gameover" class="overlay">
          <div class="overlay-box">
            <h2>Game Over</h2>
            <p id="gameover-score-text">Your score: <strong id="gameover-score">0</strong></p>
            <p id="gameover-highscore-text">High score: <strong id="gameover-highscore">0</strong></p>
            <button id="btn-restart" class="btn btn-primary">Play Again</button>
          </div>
        </div>
      </div>
    </main>

    <footer id="footer">
      <p>Use arrow keys to control the snake. Don't hit the walls or yourself!</p>
    </footer>
  </div>

  <script src="game.js"></script>
</body>
</html>
```

**style.css**
```css
*, *::before, *::after {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

:root {
  --bg-color: #1a1a2e;
  --header-bg: #16213e;
  --accent: #0f3460;
  --primary: #e94560;
  --primary-hover: #c73652;
  --text-light: #eaeaea;
  --text-muted: #a0a0b0;
  --canvas-bg: #0d0d1a;
  --snake-head: #4ade80;
  --snake-body: #22c55e;
  --food-color: #f97316;
  --grid-line: #1f1f35;
  --overlay-bg: rgba(10, 10, 26, 0.92);
  --box-bg: #16213e;
  --box-border: #0f3460;
  --key-bg: #0f3460;
  --font-main: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
}

html, body {
  height: 100%;
  background-color: var(--bg-color);
  color: var(--text-light);
  font-family: var(--font-main);
  display: flex;
  flex-direction: column;
  align-items: center;
}

#app {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 100%;
  min-height: 100vh;
  padding: 16px;
  gap: 16px;
}

#header {
  width: 100%;
  max-width: 520px;
  background: var(--header-bg);
  border-radius: 10px;
  padding: 14px 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border: 1px solid var(--box-border);
}

#header h1 {
  font-size: 1.5rem;
  color: var(--primary);
  letter-spacing: 2px;
  text-transform: uppercase;
}

#score-board {
  display: flex;
  gap: 20px;
  font-size: 0.95rem;
  color: var(--text-muted);
}

#score-board strong {
  color: var(--text-light);
  font-size: 1.05rem;
}

#main {
  display: flex;
  justify-content: center;
  align-items: center;
}

#canvas-wrapper {
  position: relative;
  border-radius: 8px;
  overflow: hidden;
  border: 2px solid var(--box-border);
  box-shadow: 0 0 30px rgba(14, 52, 96, 0.6);
}

#game-canvas {
  display: block;
  background-color: var(--canvas-bg);
}

.overlay {
  position: absolute;
  inset: 0;
  background: var(--overlay-bg);
  display: none;
  justify-content: center;
  align-items: center;
  z-index: 10;
}

.overlay.active {
  display: flex;
}

.overlay-box {
  background: var(--box-bg);
  border: 1px solid var(--box-border);
  border-radius: 12px;
  padding: 36px 40px;
  text-align: center;
  max-width: 340px;
  width: 90%;
  box-shadow: 0 8px 32px rgba(0,0,0,0.5);
}

.overlay-box h2 {
  font-size: 1.8rem;
  color: var(--primary);
  margin-bottom: 20px;
  text-transform: uppercase;
  letter-spacing: 2px;
}

.overlay-box ul {
  list-style: none;
  margin-bottom: 24px;
  text-align: left;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.overlay-box ul li {
  color: var(--text-muted);
  font-size: 0.95rem;
  display: flex;
  align-items: center;
  gap: 8px;
}

.key {
  display: inline-flex;
  justify-content: center;
  align-items: center;
  background: var(--key-bg);
  border: 1px solid #2a5298;
  border-radius: 5px;
  padding: 2px 7px;
  font-size: 0.8rem;
  color: var(--text-light);
  margin-right: 2px;
}

.food-dot {
  color: var(--food-color);
  font-size: 1rem;
}

.overlay-box p {
  font-size: 1rem;
  color: var(--text-muted);
  margin-bottom: 10px;
}

.overlay-box p strong {
  color: var(--text-light);
  font-size: 1.1rem;
}

.btn {
  display: inline-block;
  padding: 12px 32px;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 1rem;
  font-weight: 600;
  letter-spacing: 1px;
  text-transform: uppercase;
  transition: background 0.2s ease, transform 0.1s ease;
}

.btn:active {
  transform: scale(0.97);
}

.btn-primary {
  background: var(--primary);
  color: #fff;
  margin-top: 10px;
}

.btn-primary:hover {
  background: var(--primary-hover);
}

#footer {
  color: var(--text-muted);
  font-size: 0.82rem;
  text-align: center;
  padding-bottom: 12px;
}

@media (max-width: 560px) {
  #header {
    flex-direction: column;
    gap: 8px;
    text-align: center;
  }
  #header h1 {
    font-size: 1.2rem;
  }
  .overlay-box {
    padding: 24px 20px;
  }
}
```

**game.js**
```javascript
(function () {
  'use strict';

  // ─── Constants ───────────────────────────────────────────────────────────────
  const GRID_COLS        = 25;
  const GRID_ROWS        = 25;
  const CELL_SIZE        = 20;
  const CANVAS_WIDTH     = GRID_COLS * CELL_SIZE;
  const CANVAS_HEIGHT    = GRID_ROWS * CELL_SIZE;
  const TICK_INTERVAL_MS = 120;
  const SCORE_PER_FOOD   = 10;
  const LS_HIGH_SCORE    = 'snake_high_score';

  const DIR = {
    UP:    { x: 0,  y: -1 },
    DOWN:  { x: 0,  y:  1 },
    LEFT:  { x: -1, y:  0 },
    RIGHT: { x: 1,  y:  0 }
  };

  const COLORS = {
    gridLine:    '#1f1f35',
    snakeHead:   '#4ade80',
    snakeBody:   '#22c55e',
    snakeBorder: '#16a34a',
    food:        '#f97316',
    foodBorder:  '#c2410c',
    canvasBg:    '#0d0d1a'
  };

  // ─── DOM References ───────────────────────────────────────────────────────────
  const canvas              = document.getElementById('game-canvas');
  const ctx                 = canvas.getContext('2d');
  const scoreDisplay        = document.getElementById('score-display');
  const highScoreDisplay    = document.getElementById('high-score-display');
  const overlayInstructions = document.getElementById('overlay-instructions');
  const overlayGameOver     = document.getElementById('overlay-gameover');
  const gameoverScore       = document.getElementById('gameover-score');
  const gameoverHighscore   = document.getElementById('gameover-highscore');
  const btnStart            = document.getElementById('btn-start');
  const btnRestart          = document.getElementById('btn-restart');

  // ─── Canvas Setup ─────────────────────────────────────────────────────────────
  canvas.width  = CANVAS_WIDTH;
  canvas.height = CANVAS_HEIGHT;

  // ─── Game State ──────────────────────────────────────────────────────────────
  let snake        = [];
  let direction    = DIR.RIGHT;
  let nextDirection = DIR.RIGHT;
  let food         = null;
  let score        = 0;
  let highScore    = 0;
  let gameRunning  = false;
  let lastTickTime = 0;
  let rafId        = null;

  // ─── LocalStorage Helpers ────────────────────────────────────────────────────
  function loadHighScore() {
    try {
      const stored = localStorage.getItem(LS_HIGH_SCORE);
      return stored !== null ? parseInt(stored, 10) : 0;
    } catch (e) {
      return 0;
    }
  }

  function saveHighScore(value) {
    try {
      localStorage.setItem(LS_HIGH_SCORE, String(value));
    } catch (e) {
      // Storage not available — silently continue
    }
  }

  function syncHighScore(currentScore) {
    if (currentScore > highScore) {
      highScore = currentScore;
      saveHighScore(highScore);
    }
    highScoreDisplay.textContent = highScore;
  }

  // ─── State Manager ───────────────────────────────────────────────────────────
  function buildInitialSnake() {
    // Start at center, length 3, moving right
    const startX = Math.floor(GRID_COLS / 2);
    const startY = Math.floor(GRID_ROWS / 2);
    return [
      { x: startX,     y: startY },
      { x: startX - 1, y: startY },
      { x: startX - 2, y: startY }
    ];
  }

  function spawnFood() {
    // Build a Set of occupied cells for O(N) lookup
    const occupied = new Set(snake.map(seg => seg.x + ',' + seg.y));

    // Collect all free cells
    const freeCells = [];
    for (let row = 0; row < GRID_ROWS; row++) {
      for (let col = 0; col < GRID_COLS; col++) {
        if (!occupied.has(col + ',' + row)) {
          freeCells.push({ x: col, y: row });
        }
      }
    }

    if (freeCells.length === 0) {
      // No free cells — player wins; treat as no food
      return null;
    }

    const idx = Math.floor(Math.random() * freeCells.length);
    return freeCells[idx];
  }

  function initState() {
    snake         = buildInitialSnake();
    direction     = DIR.RIGHT;
    nextDirection = DIR.RIGHT;
    score         = 0;
    food          = spawnFood();
    scoreDisplay.textContent = '0';
  }

  // ─── Game Engine ─────────────────────────────────────────────────────────────
  function start() {
    initState();
    gameRunning  = true;
    lastTickTime = performance.now();
    if (rafId) cancelAnimationFrame(rafId);
    rafId = requestAnimationFrame(gameLoop);
  }

  function stop() {
    gameRunning = false;
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
  }

  function gameLoop(timestamp) {
    if (!gameRunning) return;

    rafId = requestAnimationFrame(gameLoop);

    const elapsed = timestamp - lastTickTime;
    if (elapsed >= TICK_INTERVAL_MS) {
      lastTickTime = timestamp - (elapsed % TICK_INTERVAL_MS);
      stepGameLogic();
    }

    render();
  }

  function stepGameLogic() {
    // Commit buffered direction
    direction = nextDirection;

    // Calculate new head
    const head    = snake[0];
    const newHead = {
      x: head.x + direction.x,
      y: head.y + direction.y
    };

    // Boundary collision
    if (
      newHead.x < 0 || newHead.x >= GRID_COLS ||
      newHead.y < 0 || newHead.y >= GRID_ROWS
    ) {
      triggerGameOver();
      return;
    }

    // Self collision (check against all segments except the tail that will be removed)
    for (let i = 0; i < snake.length - 1; i++) {
      if (snake[i].x === newHead.x && snake[i].y === newHead.y) {
        triggerGameOver();
        return;
      }
    }

    // Add new head
    snake.unshift(newHead);

    // Food collision
    if (food && newHead.x === food.x && newHead.y === food.y) {
      // Grow — do not remove tail
      score += SCORE_PER_FOOD;
      scoreDisplay.textContent = score;
      syncHighScore(score);
      food = spawnFood();
    } else {
      // Move — remove tail
      snake.pop();
    }
  }

  function triggerGameOver() {
    stop();
    syncHighScore(score);
    gameoverScore.textContent     = score;
    gameoverHighscore.textContent = highScore;
    showOverlay(overlayGameOver);
  }

  // ─── Collision Detection (exposed via stepGameLogic) ─────────────────────────

  // ─── Renderer ────────────────────────────────────────────────────────────────
  function render() {
    clearCanvas();
    drawGrid();
    if (food) drawFood(food);
    drawSnake();
  }

  function clearCanvas() {
    ctx.fillStyle = COLORS.canvasBg;
    ctx.fillRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);
  }

  function drawGrid() {
    ctx.strokeStyle = COLORS.gridLine;
    ctx.lineWidth   = 0.5;

    for (let col = 0; col <= GRID_COLS; col++) {
      ctx.beginPath();
      ctx.moveTo(col * CELL_SIZE, 0);
      ctx.lineTo(col * CELL_SIZE, CANVAS_HEIGHT);
      ctx.stroke();
    }

    for (let row = 0; row <= GRID_ROWS; row++) {
      ctx.beginPath();
      ctx.moveTo(0, row * CELL_SIZE);
      ctx.lineTo(CANVAS_WIDTH, row * CELL_SIZE);
      ctx.stroke();
    }
  }

  function drawSnake() {
    snake.forEach(function (segment, index) {
      const x = segment.x * CELL_SIZE;
      const y = segment.y * CELL_SIZE;
      const padding = 1;

      ctx.fillStyle    = index === 0 ? COLORS.snakeHead : COLORS.snakeBody;
      ctx.strokeStyle  = COLORS.snakeBorder;
      ctx.lineWidth    = 1;

      ctx.beginPath();
      ctx.roundRect(
        x + padding,
        y + padding,
        CELL_SIZE - padding * 2,
        CELL_SIZE - padding * 2,
        3
      );
      ctx.fill();
      ctx.stroke();

      // Draw eyes on head
      if (index === 0) {
        drawEyes(segment);
      }
    });
  }

  function drawEyes(head) {
    const cx = head.x * CELL_SIZE + CELL_SIZE / 2;
    const cy = head.y * CELL_SIZE + CELL_SIZE / 2;
    const eyeRadius = 2;
    const eyeOffset = 3;

    let eye1 = { x: cx, y: cy };
    let eye2 = { x: cx, y: cy };

    if (direction === DIR.RIGHT) {
      eye1 = { x: cx + 3, y: cy - eyeOffset };
      eye2 = { x: cx + 3, y: cy + eyeOffset };
    } else if (direction === DIR.LEFT) {
      eye1 = { x: cx - 3, y: cy - eyeOffset };
      eye2 = { x: cx - 3, y: cy + eyeOffset };
    } else if (direction === DIR.UP) {
      eye1 = { x: cx - eyeOffset, y: cy - 3 };
      eye2 = { x: cx + eyeOffset, y: cy - 3 };
    } else if (direction === DIR.DOWN) {
      eye1 = { x: cx - eyeOffset, y: cy + 3 };
      eye2 = { x: cx + eyeOffset, y: cy + 3 };
    }

    ctx.fillStyle = '#0d0d1a';
    [eye1, eye2].forEach(function (eye) {
      ctx.beginPath();
      ctx.arc(eye.x, eye.y, eyeRadius, 0, Math.PI * 2);
      ctx.fill();
    });
  }

  function drawFood(f) {
    const x = f.x * CELL_SIZE;
    const y = f.y * CELL_SIZE;
    const padding = 2;

    ctx.fillStyle   = COLORS.food;
    ctx.strokeStyle = COLORS.foodBorder;
    ctx.lineWidth   = 1;

    ctx.beginPath();
    ctx.roundRect(
      x + padding,
      y + padding,
      CELL_SIZE - padding * 2,
      CELL_SIZE - padding * 2,
      4
    );
    ctx.fill();
    ctx.stroke();

    // Shine effect
    ctx.fillStyle = 'rgba(255,255,255,0.25)';
    ctx.beginPath();
    ctx.ellipse(
      x + padding + 3,
      y + padding + 3,
      2.5,
      1.5,
      -0.5,
      0,
      Math.PI * 2
    );
    ctx.fill();
  }

  // ─── UI Overlay Manager ───────────────────────────────────────────────────────
  function showOverlay(overlayEl) {
    overlayInstructions.classList.remove('active');
    overlayGameOver.classList.remove('active');
    if (overlayEl) overlayEl.classList.add('active');
  }

  function hideAllOverlays() {
    overlayInstructions.classList.remove('active');
    overlayGameOver.classList.remove('active');
  }

  // ─── Input Controller ─────────────────────────────────────────────────────────
  const KEY_MAP = {
    ArrowUp:    DIR.UP,
    ArrowDown:  DIR.DOWN,
    ArrowLeft:  DIR.LEFT,
    ArrowRight: DIR.RIGHT
  };

  const OPPOSITES = new Map([
    [DIR.UP,    DIR.DOWN],
    [DIR.DOWN,  DIR.UP],
    [DIR.LEFT,  DIR.RIGHT],
    [DIR.RIGHT, DIR.LEFT]
  ]);

  function isOpposite(dirA, dirB) {
    return OPPOSITES.get(dirA) === dirB;
  }

  function bindInput() {
    document.addEventListener('keydown', function (event) {
      const mapped = KEY_MAP[event.key];
      if (!mapped) return;

      // Prevent page scroll with arrow keys
      event.preventDefault();

      if (!gameRunning) return;

      // Prevent reversing direction
      if (!isOpposite(direction, mapped)) {
        nextDirection = mapped;
      }
    });
  }

  // ─── Button Events ────────────────────────────────────────────────────────────
  btnStart.addEventListener('click', function () {
    hideAllOverlays();
    start();
  });

  btnRestart.addEventListener('click', function () {
    hideAllOverlays();
    start();
  });

  // ─── Initialization ──────────────────────────────────────────────────────────
  function init() {
    highScore = loadHighScore();
    highScoreDisplay.textContent = highScore;
    scoreDisplay.textContent     = '0';

    // Draw a static initial canvas behind the instruction overlay
    initState();
    render();

    bindInput();

    // Show instructions on load
    showOverlay(overlayInstructions);
  }

  // Polyfill for roundRect in case older browsers lack it
  if (!CanvasRenderingContext2D.prototype.roundRect) {
    CanvasRenderingContext2D.prototype.roundRect = function (x, y, w, h, r) {
      const radius = Math.min(r, w / 2, h / 2);
      this.moveTo(x + radius, y);
      this.lineTo(x + w - radius, y);
      this.quadraticCurveTo(x + w, y, x + w, y + radius);
      this.lineTo(x + w, y + h - radius);
      this.quadraticCurveTo(x + w, y + h, x + w - radius, y + h);
      this.lineTo(x + radius, y + h);
      this.quadraticCurveTo(x, y + h, x, y + h - radius);
      this.lineTo(x, y + radius);
      this.quadraticCurveTo(x, y, x + radius, y);
      this.closePath();
      return this;
    };
  }

  init();
}());
```