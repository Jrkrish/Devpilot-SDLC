"""Test pygame headless wrapper + TypeScript --transpile-only in Docker."""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from dev_pilot.execution.sandbox_runner import SandboxRunner


PYGAME_SNAKE_GAME = '''import pygame
import random

pygame.init()

WIDTH, HEIGHT = 600, 400
BLOCK = 20
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake Game")
clock = pygame.time.Clock()

GREEN = (0, 255, 0)
RED = (255, 0, 0)
BLACK = (0, 0, 0)

snake = [(100, 100), (80, 100), (60, 100)]
direction = (BLOCK, 0)
food = (random.randrange(0, WIDTH, BLOCK), random.randrange(0, HEIGHT, BLOCK))
score = 0
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                direction = (0, -BLOCK)
            elif event.key == pygame.K_DOWN:
                direction = (0, BLOCK)
            elif event.key == pygame.K_LEFT:
                direction = (-BLOCK, 0)
            elif event.key == pygame.K_RIGHT:
                direction = (BLOCK, 0)

    new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
    snake.insert(0, new_head)

    if new_head == food:
        score += 1
        food = (random.randrange(0, WIDTH, BLOCK), random.randrange(0, HEIGHT, BLOCK))
    else:
        snake.pop()

    screen.fill(BLACK)
    for segment in snake:
        pygame.draw.rect(screen, GREEN, (*segment, BLOCK, BLOCK))
    pygame.draw.rect(screen, RED, (*food, BLOCK, BLOCK))
    pygame.display.flip()
    clock.tick(10)

pygame.quit()
print(f"Game Over! Score: {score}")
'''

TS_SNAKE_GAME = '''// game.ts - Snake game logic
class Position {
  constructor(public x: number, public y: number) {}
}

class SnakeGame {
  private snake: Position[];
  private food: Position;
  private direction: Position;
  private score: number;
  private intervalId: NodeJS.Timeout;

  constructor(
    private width: number = 20,
    private height: number = 20,
  ) {
    this.snake = [new Position(10, 10)];
    this.food = this.spawnFood();
    this.direction = new Position(1, 0);
    this.score = 0;
    this.intervalId = setTimeout(() => {}, 0);
  }

  spawnFood(): Position {
    return new Position(
      Math.floor(Math.random() * this.width),
      Math.floor(Math.random() * this.height),
    );
  }

  tick(): boolean {
    const head = this.snake[0];
    const newHead = new Position(
      head.x + this.direction.x,
      head.y + this.direction.y,
    );

    if (newHead.x < 0 || newHead.x >= this.width ||
        newHead.y < 0 || newHead.y >= this.height) {
      return false;
    }

    this.snake.unshift(newHead);
    if (newHead.x === this.food.x && newHead.y === this.food.y) {
      this.score++;
      this.food = this.spawnFood();
    } else {
      this.snake.pop();
    }
    return true;
  }

  getScore(): number { return this.score; }

  render(): string {
    const grid: string[][] = Array.from({ length: this.height },
      () => Array(this.width).fill('.'));
    for (const seg of this.snake) grid[seg.y][seg.x] = '#';
    grid[this.food.y][this.food.x] = '*';
    return grid.map(row => row.join('')).join('\\n');
  }

  start(): void {
    console.log("Snake game started!");
    let ticks = 0;
    this.intervalId = setInterval(() => {
      ticks++;
      if (!this.tick() || ticks > 50) {
        clearInterval(this.intervalId);
        console.log(this.render());
        console.log(`Game over! Score: ${this.score}, Ticks: ${ticks}`);
      }
    }, 100);
  }
}

const game = new SnakeGame(15, 15);
game.start();
'''


async def main():
    SandboxRunner.reset_docker_cache()
    ready = await SandboxRunner._is_docker_ready()
    print(f"Docker ready: {ready}")
    if not ready:
        print("ERROR: Docker daemon not running!")
        return

    # --- Test 1: Pygame snake game (should NOT timeout) ---
    print("\n" + "=" * 60)
    print("TEST 1: Pygame snake game (headless wrapper — no timeout)")
    print("=" * 60)
    runner1 = SandboxRunner("test_pygame_headless")
    result1 = await runner1.execute(
        [{"filename": "main.py", "code": PYGAME_SNAKE_GAME}],
        "python", "main.py"
    )
    print(f"  Status: {result1['execution_status']}")
    print(f"  Type:   {result1['execution_type']}")
    stdout1 = result1["logs"]["stdout"]
    stderr1 = result1["logs"]["stderr"]
    # Show last few lines of stdout
    stdout_lines = stdout1.strip().splitlines()
    print(f"  Stdout ({len(stdout_lines)} lines):")
    for line in stdout_lines[-5:]:
        print(f"    {line}")
    if stderr1:
        print(f"  Stderr: {stderr1[:200]}")

    # --- Test 2: TypeScript snake game (auto-player should PLAY) ---
    print("\n" + "=" * 60)
    print("TEST 2: TypeScript snake game (auto-player, should score > 0)")
    print("=" * 60)
    runner2 = SandboxRunner("test_ts_snake")
    result2 = await runner2.execute(
        [{"filename": "game.ts", "code": TS_SNAKE_GAME}],
        "typescript", "game.ts"
    )
    print(f"  Status: {result2['execution_status']}")
    print(f"  Type:   {result2['execution_type']}")
    stdout2 = result2["logs"]["stdout"]
    stderr2 = result2["logs"]["stderr"]
    stdout2_lines = stdout2.strip().splitlines()
    print(f"  Stdout ({len(stdout2_lines)} lines):")
    for line in stdout2_lines:
        print(f"    {line}")
    if stderr2:
        print(f"  Stderr: {stderr2[:300]}")

    # Check that the game actually played (score > 0 or ticks > 5)
    ts_played = False
    for line in stdout2_lines:
        if "Score:" in line:
            import re as _re
            m = _re.search(r'Score:\s*(\d+)', line)
            if m and int(m.group(1)) > 0:
                ts_played = True
            m2 = _re.search(r'Tick[s]?:?\s*(\d+)', line)
            if m2 and int(m2.group(1)) > 10:
                ts_played = True
    if ts_played:
        print("  ✓ Game actually PLAYED (score > 0 or ticks > 10)")
    else:
        print("  ✗ Game did NOT play meaningfully")

    # Summary
    tests = [
        ("Pygame headless", result1),
        ("TypeScript snake", result2),
    ]
    print("\n" + "=" * 60)
    passed = sum(1 for _, r in tests if r["execution_status"] == "success")
    timed_out = sum(1 for _, r in tests if "timed out" in r["logs"].get("stderr", "").lower())
    print(f"RESULTS: {passed}/{len(tests)} passed, {timed_out} timed out")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.get_event_loop().run_until_complete(main())
